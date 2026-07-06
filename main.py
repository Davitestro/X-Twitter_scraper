"""
Main entry point for the X.com scraper.
"""

import argparse
import sys
from typing import List

from config import CDP_PORT, DEFAULT_REPLIES, DEFAULT_MAX_TWEETS
from browser_manager import BrowserManager
from scraper import XScraper
from collector import DataCollector
from utils import is_profile_url, save_result
from exceptions import ScraperError


def main():
    """Main entry point."""
    args = parse_arguments()
    
    print("\n" + "="*60)
    print("  X.com Data Collector")
    print("="*60)
    
    browser_manager = BrowserManager(port=CDP_PORT)
    
    try:
        # Setup browser
        setup_browser(browser_manager)
        
        # Connect and login
        browser_manager.connect()
        scraper = XScraper(browser_manager)
        scraper.ensure_logged_in()
        
        # Execute based on mode
        if args.search or args.keyword_file:
            # Search mode
            collector = DataCollector(
                browser_manager, 
                export_formats=args.export_formats.split(',') if args.export_formats else ["json", "csv"]
            )
            
            if args.keyword_file:
                # Read keywords from file
                keywords = read_keywords_from_file(args.keyword_file)
                results = collector.collect_multiple_keywords(
                    keywords, 
                    max_tweets=args.max_tweets,
                    max_replies=args.replies
                )
                print(f"\n✅ Completed search for {len(keywords)} keywords")
                print(f"📁 Output files in: {collector.exporter.output_dir}/")
                
            else:
                # Single keyword
                result = collector.collect_for_keyword(
                    args.search,
                    max_tweets=args.max_tweets,
                    max_replies=args.replies,
                    auto_export=True
                )
                print(f"\n✅ Completed search for '{args.search}'")
                display_search_result(result)
                
        else:
            # Single URL mode (original functionality)
            if not args.url:
                print("❌ Please provide a URL or use --search")
                sys.exit(1)
                
            if is_profile_url(args.url):
                data = scraper.scrape_profile(args.url, args.replies)
            else:
                data = scraper.scrape_tweet(args.url, args.replies)
            
            display_results(data)
            filename = save_result(data)
            print(f"\n💾 Data saved to: {filename}")
        
    except ScraperError as e:
        print(f"\n❌ Error: {e}")
        print("Check the debug/ folder for screenshots if available.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        browser_manager.close()


def parse_arguments():
    """Parse command line arguments."""
    ap = argparse.ArgumentParser(
        description="Scrape X.com using your existing Chrome browser",
        epilog="""
Examples:
  # Single tweet
  python main.py https://x.com/elonmusk/status/123456789 --replies 20
  
  # Profile
  python main.py https://x.com/elonmusk --replies 10
  
  # Search for keyword (exports both JSON and CSV)
  python main.py --search "Global warming" --max-tweets 5 --replies 10
  
  # Search with only CSV export
  python main.py --search "Climate change" --export-formats csv --max-tweets 3
  
  # Multiple keywords from file
  python main.py --keyword-file keywords.txt --max-tweets 5 --replies 3
  
  # Batch search with both formats
  python main.py --keyword-file keywords.txt --export-formats json,csv
        """
    )
    
    # Original URL mode
    ap.add_argument("url", nargs="?", help="Tweet URL or profile URL to scrape")
    
    # Search mode
    ap.add_argument("--search", "-s", type=str, 
                   help="Search keyword (e.g., 'Global warming')")
    ap.add_argument("--keyword-file", "-f", type=str,
                   help="File containing keywords (one per line)")
    ap.add_argument("--max-tweets", "-m", type=int, default=DEFAULT_MAX_TWEETS,
                   help=f"Maximum tweets to collect per keyword (default: {DEFAULT_MAX_TWEETS})")
    
    # Export options
    ap.add_argument("--export-formats", "-e", type=str, default="json,csv",
                   help="Export formats: json,csv (default: json,csv)")
    
    # Common options
    ap.add_argument("--replies", "-r", type=int, default=DEFAULT_REPLIES,
                   help=f"Number of replies to collect per tweet (default: {DEFAULT_REPLIES})")
    
    return ap.parse_args()


def setup_browser(browser_manager: BrowserManager):
    """Set up browser connection."""
    if not browser_manager.is_chrome_running():
        print(f"\n❌ No Chrome instance found on port {CDP_PORT}")
        response = input("\nWould you like to launch Chrome? (y/n): ")
        
        if response.lower() == 'y':
            print("\n⚠️  Important: Close all Chrome windows first!")
            input("Press Enter when all Chrome windows are closed...")
            browser_manager.launch_chrome()
            print("\n✅ Chrome is ready!")
            print("📱 Please log in to X.com if needed...")
            input("Press Enter to continue...")
        else:
            print("\nPlease launch Chrome manually with:")
            print(f"  google-chrome --remote-debugging-port={CDP_PORT} "
                  f"--user-data-dir=/tmp/chrome_debug")
            print("\nThen log in to x.com and run this script again.")
            sys.exit(1)
    else:
        print(f"\n✅ Chrome found running on port {CDP_PORT}")


def read_keywords_from_file(filename: str) -> List[str]:
    """Read keywords from a text file (one per line)."""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            keywords = [line.strip() for line in f if line.strip()]
        print(f"📖 Read {len(keywords)} keywords from {filename}")
        return keywords
    except FileNotFoundError:
        print(f"❌ File not found: {filename}")
        sys.exit(1)


def display_results(data: dict):
    """Display results in a formatted way."""
    print("\n" + "="*60)
    print("  RESULTS")
    print("="*60)
    
    import json
    print(json.dumps(data, indent=2, ensure_ascii=False))


def display_search_result(result):
    """Display search result summary."""
    print("\n" + "="*60)
    print(f"  SEARCH RESULTS: '{result.keyword}'")
    print("="*60)
    print(f"  Total tweets found: {result.total_tweets_found}")
    print(f"  Tweets collected: {result.tweets_collected}")
    print(f"  Scraped at: {result.scraped_at}")
    print("="*60)


if __name__ == "__main__":
    main()