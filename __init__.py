"""
X.com Scraper - A professional scraping tool for X (Twitter)
"""

from .browser_manager import BrowserManager
from .scraper import XScraper
from .exceptions import (
    ScraperError, BrowserConnectionError, LoginError,
    TweetNotFoundError, ProfileNotFoundError
)
from .models import Tweet, TweetDetails, Profile, ScrapeResult
from .utils import is_profile_url, extract_username_from_url

__version__ = "1.0.0"
__all__ = [
    "BrowserManager",
    "XScraper",
    "ScraperError",
    "BrowserConnectionError",
    "LoginError",
    "TweetNotFoundError",
    "ProfileNotFoundError",
    "Tweet",
    "TweetDetails",
    "Profile",
    "ScrapeResult",
    "is_profile_url",
    "extract_username_from_url",
]