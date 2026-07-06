"""
Search functionality for X.com.
"""

import time
from typing import List, Optional
from urllib.parse import quote_plus

from playwright.sync_api import TimeoutError as PWTimeout

from config import TIMEOUT_ELEMENT, TIMEOUT_WAIT, SCROLL_AMOUNT, SCROLL_DELAY
from exceptions import ElementNotFoundError
from models import Tweet


class SearchScraper:
    """Handles keyword search on X.com."""
    
    def __init__(self, page):
        self.page = page
    
    def search_keyword(self, keyword: str, max_tweets: int = 10) -> List[str]:
        """
        Search for a keyword and return tweet URLs.
        
        Args:
            keyword: Search term (e.g., "Global warming")
            max_tweets: Maximum number of tweet URLs to collect
        
        Returns:
            List of tweet URLs
        """
        # Encode keyword for URL
        encoded_keyword = quote_plus(keyword)
        search_url = f"https://x.com/search?q={encoded_keyword}&src=typed_query"
        
        print(f"\n🔍 Searching for: '{keyword}'")
        print(f"📄 Navigating to: {search_url}")
        
        self.page.goto(search_url, wait_until="domcontentloaded")
        
        try:
            # Wait for tweets to load
            self.page.wait_for_selector('article[data-testid="tweet"]', 
                                       timeout=TIMEOUT_ELEMENT)
        except PWTimeout:
            raise ElementNotFoundError(
                f"No tweets found for '{keyword}'. The search might have failed."
            )
        
        self.page.wait_for_timeout(TIMEOUT_WAIT)
        
        # Collect tweet URLs
        tweet_urls = []
        seen_urls = set()
        attempts = 0
        max_attempts = min(max_tweets // 2 + 5, 20)
        
        print(f"📥 Collecting up to {max_tweets} tweet URLs...")
        
        while len(tweet_urls) < max_tweets and attempts < max_attempts:
            # Find all tweet articles
            articles = self.page.locator('article[data-testid="tweet"]').all()
            
            for article in articles:
                try:
                    # Find the link within the tweet
                    link = article.locator('a[href*="/status/"]').first
                    href = link.get_attribute("href")
                    
                    if href and "/status/" in href:
                        # Extract the full URL
                        if href.startswith("/"):
                            href = f"https://x.com{href.split('?')[0]}"
                        else:
                            href = href.split('?')[0]
                        
                        # Avoid duplicates
                        if href not in seen_urls:
                            seen_urls.add(href)
                            tweet_urls.append(href)
                            
                            if len(tweet_urls) >= max_tweets:
                                break
                                
                except Exception:
                    continue
            
            # Scroll to load more
            self.page.mouse.wheel(0, SCROLL_AMOUNT)
            self.page.wait_for_timeout(SCROLL_DELAY)
            attempts += 1
            
            print(f"  [{len(tweet_urls)}/{max_tweets}] URLs collected "
                  f"(attempt {attempts}/{max_attempts})")
        
        print(f"✅ Found {len(tweet_urls)} tweet URLs for '{keyword}'")
        return tweet_urls
    
    def get_search_metadata(self) -> dict:
        """
        Extract metadata from search results.
        """
        try:
            # Try to find result count
            count_text = self.page.locator('span:has-text("posts")').first.inner_text()
            return {"result_count": count_text}
        except Exception:
            return {"result_count": "unknown"}