"""
Orchestrates keyword search and data collection.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from browser_manager import BrowserManager
from scraper import XScraper
from search_scraper import SearchScraper
from models import SearchResult
from exporters import DataExporter
from config import DEFAULT_REPLIES, DEFAULT_MAX_TWEETS
from exceptions import ScraperError


class DataCollector:
    """Orchestrates the data collection process."""
    
    def __init__(self, browser_manager: BrowserManager, 
                 export_formats: List[str] = ["json", "csv"]):
        self.browser_manager = browser_manager
        self.scraper = XScraper(browser_manager)
        self.search_scraper = SearchScraper(browser_manager.page)
        self.exporter = DataExporter()
        self.export_formats = export_formats
    
    def collect_for_keyword(self, keyword: str, 
                           max_tweets: int = DEFAULT_MAX_TWEETS,
                           max_replies: int = DEFAULT_REPLIES,
                           auto_export: bool = True) -> SearchResult:
        """
        Collect data for a single keyword.
        
        Args:
            keyword: Search term
            max_tweets: Number of tweets to collect
            max_replies: Number of replies per tweet
            auto_export: Automatically export results
        
        Returns:
            SearchResult object with collected data
        """
        print(f"\n{'='*60}")
        print(f"  COLLECTING DATA FOR: '{keyword}'")
        print(f"{'='*60}")
        
        # Step 1: Search and get URLs
        tweet_urls = self.search_scraper.search_keyword(keyword, max_tweets)
        
        if not tweet_urls:
            print(f"⚠️  No tweets found for '{keyword}'")
            result = SearchResult(
                keyword=keyword,
                scraped_at=datetime.now().isoformat(),
                total_tweets_found=0,
                tweets_collected=0,
                tweet_data=[]
            )
            return result
        
        # Step 2: Scrape each tweet
        collected_data = []
        failed_urls = []
        
        for i, url in enumerate(tweet_urls, 1):
            print(f"\n📌 [{i}/{len(tweet_urls)}] Processing: {url}")
            
            try:
                tweet_data = self.scraper.scrape_tweet(url, max_replies)
                collected_data.append(tweet_data)
                print(f"  ✅ Collected: {len(tweet_data.get('replies', []))} replies")
                
            except Exception as e:
                print(f"  ❌ Error scraping {url}: {e}")
                failed_urls.append(url)
                continue
            
            # Wait between requests
            if i < len(tweet_urls):
                print(f"  ⏳ Waiting 3 seconds...")
                time.sleep(3)
        
        # Step 3: Create search result
        result = SearchResult(
            keyword=keyword,
            scraped_at=datetime.now().isoformat(),
            total_tweets_found=len(tweet_urls),
            tweets_collected=len(collected_data),
            tweet_data=collected_data
        )
        
        # Step 4: Auto-export if requested
        if auto_export and collected_data:
            print(f"\n📤 Exporting data...")
            exported_files = self.exporter.export_search_result(result, self.export_formats)
            print(f"  ✅ Exported {len(exported_files)} files")
        
        # Print summary
        print(f"\n📊 Summary for '{keyword}':")
        print(f"  • Total tweets found: {result.total_tweets_found}")
        print(f"  • Successfully scraped: {result.tweets_collected}")
        print(f"  • Failed: {len(failed_urls)}")
        if failed_urls:
            print(f"  • Failed URLs: {failed_urls[:3]}{'...' if len(failed_urls) > 3 else ''}")
        
        return result
    
    def collect_multiple_keywords(self, keywords: List[str],
                                 max_tweets: int = DEFAULT_MAX_TWEETS,
                                 max_replies: int = DEFAULT_REPLIES) -> Dict[str, SearchResult]:
        """
        Collect data for multiple keywords.
        """
        results = {}
        
        for i, keyword in enumerate(keywords, 1):
            print(f"\n{'#'*60}")
            print(f"  KEYWORD {i}/{len(keywords)}")
            print(f"{'#'*60}")
            
            result = self.collect_for_keyword(keyword, max_tweets, max_replies)
            results[keyword] = result
            
            # Save individual result (JSON only, CSV already exported)
            if result.tweet_data:
                self._save_search_result(result)
            
            # Wait between keywords
            if keyword != keywords[-1]:
                wait_time = 5
                print(f"\n⏳ Waiting {wait_time} seconds before next keyword...")
                time.sleep(wait_time)
        
        # Export batch summary
        self._export_batch_summary(results)
        
        return results
    
    def _save_search_result(self, result: SearchResult):
        """Save search result to JSON file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.exporter.json_dir / f"search_{result.keyword.replace(' ', '_')}_{timestamp}.json"
        
        output_data = {
            "keyword": result.keyword,
            "scraped_at": result.scraped_at,
            "total_tweets_found": result.total_tweets_found,
            "tweets_collected": result.tweets_collected,
            "tweets": result.tweet_data
        }
        
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"  💾 JSON saved to: {filename}")
    
    def _export_batch_summary(self, results: Dict[str, SearchResult]):
        """Export a summary CSV of all collected data."""
        summary_file = self.exporter.output_dir / "batch_summary.csv"
        
        import csv
        with open(summary_file, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow([
                'keyword',
                'total_tweets_found',
                'tweets_collected',
                'total_replies_collected',
                'scraped_at'
            ])
            
            for keyword, result in results.items():
                total_replies = sum(len(tweet.get('replies', [])) for tweet in result.tweet_data)
                writer.writerow([
                    keyword,
                    result.total_tweets_found,
                    result.tweets_collected,
                    total_replies,
                    result.scraped_at
                ])
        
        print(f"\n📊 Batch summary saved to: {summary_file}")