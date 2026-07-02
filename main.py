"""
Main entry point for the X.com scraper.
"""

import argparse
import sys
from typing import Optional

from config import CDP_PORT
from browser_manager import BrowserManager
from scraper import XScraper
from utils import is_profile_url, save_result
from exceptions import ScraperError


def main():
    """Main entry point."""
    args = parse_arguments()
    
    print("\n" + "="*60)
    print("  X.com Scraper (via Existing Browser)")
    print("="*60)
    
    browser_manager = BrowserManager(port=CDP_PORT)
    
    try:
        # Check and setup browser
        if not browser_manager.is_chrome_running():
            print(f"\n❌ No Chrome instance found on port {CDP_PORT}")
            response = input("\nWould you like the script to launch Chrome for you? (y/n): ")
            
            if response.lower() == 'y':
                print("\n⚠️  Important: Close all Chrome windows first!")
                input("Press Enter when all Chrome windows are closed...")
                browser_manager.launch_chrome()
                print("\n✅ Chrome is ready!")
                print("📱 If you need to log in, please do so now...")
                input("Press Enter to continue with scraping...")
            else:
                print("\nPlease launch Chrome manually with:")
                print(f"  google-chrome --remote-debugging-port={CDP_PORT} "
                      f"--user-data-dir=/tmp/chrome_debug")
                print("\nThen log in to x.com and run this script again.")
                sys.exit(1)
        else:
            print(f"\n✅ Chrome found running on port {CDP_PORT}")
        
        # Connect to browser
        browser_manager.connect()
        
        # Create scraper
        scraper = XScraper(browser_manager)
        scraper.ensure_logged_in()
        
        # Execute scraping
        if is_profile_url(args.url):
            data = scraper.scrape_profile(args.url, args.replies)
        else:
            data = scraper.scrape_tweet(args.url, args.replies)
        
        # Display and save results
        display_results(data)
        filename = save_result(data)
        print(f"\n💾 Data saved to: {filename}")
        
    except ScraperError as e:
        print(f"\n❌ Error: {e}")
        print("Check the debug/ folder for screenshots if available.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
    finally:
        browser_manager.close()


def parse_arguments():
    """Parse command line arguments."""
    ap = argparse.ArgumentParser(
        description="Scrape X.com using your existing Chrome browser",
        epilog="""
Examples:
  python main.py https://x.com/elonmusk/status/123456789 --replies 20
  python main.py https://x.com/elonmusk --replies 10
        """
    )
    ap.add_argument("url", help="Tweet URL or profile URL to scrape")
    ap.add_argument("--replies", type=int, default=10, 
                   help="Number of replies/tweets to collect")
    return ap.parse_args()


def display_results(data: dict):
    """Display results in a formatted way."""
    print("\n" + "="*60)
    print("  RESULTS")
    print("="*60)
    
    import json
    print(json.dumps(data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()