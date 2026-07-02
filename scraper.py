"""
Core scraping logic for X.com.
"""

import json
import time
from typing import Optional, List

from playwright.sync_api import TimeoutError as PWTimeout

from config import (
    TIMEOUT_ELEMENT, TIMEOUT_WAIT, TIMEOUT_NAVIGATION,
    SCROLL_AMOUNT, SCROLL_DELAY, MAX_ATTEMPTS, DEBUG_DIR
)
from exceptions import (
    TweetNotFoundError, ProfileNotFoundError, 
    LoginError, ElementNotFoundError
)
from models import Tweet, TweetDetails, Profile
from utils import parse_count, is_profile_url
from browser_manager import BrowserManager


class XScraper:
    """Main scraper for X.com."""
    
    def __init__(self, browser_manager: BrowserManager):
        self.browser_manager = browser_manager
        self.page = browser_manager.page
    
    def verify_logged_in(self) -> bool:
        """Check if user is logged into X."""
        try:
            self.page.goto("https://x.com/home", 
                         wait_until="domcontentloaded", 
                         timeout=TIMEOUT_NAVIGATION)
            self.page.wait_for_timeout(TIMEOUT_WAIT)
            
            checks = []
            
            # Check multiple indicators
            if "login" not in self.page.url.lower():
                checks.append(True)
            
            for selector in [
                '[data-testid="AppTabBar_Home_Link"]',
                '[data-testid="tweetTextarea_0"]',
                'article[data-testid="tweet"]'
            ]:
                try:
                    if self.page.locator(selector).count() > 0:
                        checks.append(True)
                except Exception:
                    pass
            
            is_logged_in = len(checks) >= 2
            print(f"  Login check: {'✅ Logged in' if is_logged_in else '❌ Not logged in'}")
            
            return is_logged_in
            
        except Exception as e:
            print(f"  Login verification error: {e}")
            return False
    
    def ensure_logged_in(self):
        """Ensure user is logged in, prompt if not."""
        if not self.verify_logged_in():
            print("\n⚠️  Not logged in to X.com!")
            self.page.goto("https://x.com/login")
            print("📱 Please log in manually in the Chrome window...")
            input("⏳ Press Enter when you're logged in and can see your timeline...")
            
            if not self.verify_logged_in():
                raise LoginError("Still not logged in. Please log in and try again.")
    
    def _dump_debug(self, label: str):
        """Save debug information."""
        try:
            self.page.screenshot(path=str(DEBUG_DIR / f"{label}.png"), full_page=True)
            (DEBUG_DIR / f"{label}.html").write_text(
                self.page.content(), encoding="utf-8"
            )
            print(f"  [debug] saved {DEBUG_DIR / (label + '.png')} and .html")
        except Exception as e:
            print(f"  [debug] could not save debug snapshot: {e}")
    
    def _extract_tweet_data(self, tweet_element) -> Tweet:
        """Extract data from a tweet element."""
        text = ""
        try:
            text = tweet_element.locator('div[data-testid="tweetText"]').inner_text()
        except Exception:
            pass
        
        created_at = None
        try:
            created_at = tweet_element.locator("time").get_attribute("datetime")
        except Exception:
            pass
        
        def get_metric(testid):
            try:
                el = tweet_element.locator(f'[data-testid="{testid}"]')
                return parse_count(el.inner_text()) if el.count() > 0 else "0"
            except Exception:
                return "0"
        
        return Tweet(
            text=text,
            created_at=created_at,
            like_count=get_metric("like"),
            reply_count=get_metric("reply"),
            retweet_count=get_metric("retweet")
        )
    
    def scrape_tweet(self, url: str, n_replies: int = 10) -> dict:
        """Scrape a single tweet and its replies."""
        print(f"\n📄 Navigating to tweet: {url}")
        self.page.goto(url, wait_until="domcontentloaded")
        
        try:
            self.page.wait_for_selector('article[data-testid="tweet"]', 
                                       timeout=TIMEOUT_ELEMENT)
        except PWTimeout:
            self._dump_debug("tweet_load_failed")
            raise TweetNotFoundError(
                "Tweet article never loaded — check if the tweet exists. "
                "See debug/tweet_load_failed.png"
            )
        
        self.page.wait_for_timeout(TIMEOUT_WAIT)
        main_tweet_element = self.page.locator('article[data-testid="tweet"]').first
        main_tweet = self._extract_tweet_data(main_tweet_element)
        
        print(f"  Tweet text: {main_tweet.text[:100]}...")
        print(f"  Likes: {main_tweet.like_count} | Replies: {main_tweet.reply_count} | Retweets: {main_tweet.retweet_count}")
        
        # Collect replies
        replies = self._collect_replies(n_replies)
        
        return {
            "url": url,
            **main_tweet.__dict__,
            "replies": [r.__dict__ for r in replies]
        }
    
    def _collect_replies(self, n_replies: int) -> List[Tweet]:
        """Collect replies by scrolling."""
        print(f"\n📥 Collecting up to {n_replies} replies...")
        replies = []
        seen_texts = set()
        attempts = 0
        max_attempts = min(n_replies // 2 + 5, MAX_ATTEMPTS)
        
        while len(replies) < n_replies and attempts < max_attempts:
            self.page.mouse.wheel(0, SCROLL_AMOUNT)
            self.page.wait_for_timeout(SCROLL_DELAY)
            
            articles = self.page.locator('article[data-testid="tweet"]').all()
            new_count = 0
            
            for art in articles[1:]:  # Skip first (main tweet)
                try:
                    r_text = art.locator('div[data-testid="tweetText"]').inner_text()
                except Exception:
                    continue
                
                if r_text in seen_texts:
                    continue
                seen_texts.add(r_text)
                new_count += 1
                
                reply = self._extract_tweet_data(art)
                replies.append(reply)
                
                if len(replies) >= n_replies:
                    break
            
            attempts += 1
            print(f"  [{len(replies)}/{n_replies}] replies collected "
                  f"(found {new_count} new, attempt {attempts}/{max_attempts})")
            
            if new_count == 0:
                self.page.wait_for_timeout(TIMEOUT_WAIT)
        
        return replies
    
    def scrape_profile(self, url: str, max_tweets: int = 10) -> dict:
        """Scrape a user profile."""
        print(f"\n📄 Navigating to profile: {url}")
        self.page.goto(url, wait_until="domcontentloaded")
        
        try:
            self.page.wait_for_selector('[data-testid="UserName"]', 
                                       timeout=TIMEOUT_ELEMENT)
        except PWTimeout:
            self._dump_debug("profile_load_failed")
            raise ProfileNotFoundError(
                "Profile page never loaded — see debug/profile_load_failed.png"
            )
        
        self.page.wait_for_timeout(TIMEOUT_WAIT)
        
        # Extract profile info
        bio = ""
        try:
            bio = self.page.locator('[data-testid="UserDescription"]').inner_text()
        except Exception:
            pass
        
        display_name = ""
        try:
            display_name = self.page.locator('[data-testid="UserName"]').first.inner_text()
        except Exception:
            pass
        
        print(f"  Profile: {display_name}")
        print(f"  Bio: {bio[:100]}...")
        
        # Collect tweets
        tweets = self._collect_profile_tweets(max_tweets)
        
        return {
            "url": url,
            "display_name": display_name,
            "bio": bio,
            "tweets": [t.__dict__ for t in tweets]
        }
    
    def _collect_profile_tweets(self, max_tweets: int) -> List[Tweet]:
        """Collect tweets from profile by scrolling."""
        print(f"\n📥 Collecting up to {max_tweets} tweets...")
        tweets = []
        seen_texts = set()
        attempts = 0
        max_attempts = min(max_tweets + 5, MAX_ATTEMPTS)
        
        while len(tweets) < max_tweets and attempts < max_attempts:
            articles = self.page.locator('article[data-testid="tweet"]').all()
            new_count = 0
            
            for art in articles:
                try:
                    t_text = art.locator('div[data-testid="tweetText"]').inner_text()
                except Exception:
                    continue
                
                if t_text in seen_texts:
                    continue
                seen_texts.add(t_text)
                new_count += 1
                
                tweet = self._extract_tweet_data(art)
                tweets.append(tweet)
                
                if len(tweets) >= max_tweets:
                    break
            
            self.page.mouse.wheel(0, SCROLL_AMOUNT)
            self.page.wait_for_timeout(SCROLL_DELAY)
            attempts += 1
            print(f"  [{len(tweets)}/{max_tweets}] tweets collected "
                  f"(found {new_count} new, attempt {attempts}/{max_attempts})")
        
        return tweets