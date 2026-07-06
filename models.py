"""
Data models for X.com scraping.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Tweet:
    """Represents a single tweet."""
    text: str
    created_at: Optional[str] = None
    like_count: str = "0"
    reply_count: str = "0"
    retweet_count: str = "0"
    url: Optional[str] = None


@dataclass
class TweetDetails(Tweet):
    """Represents a main tweet with its replies."""
    replies: List[Tweet] = field(default_factory=list)


@dataclass
class Profile:
    """Represents a user profile."""
    url: str
    display_name: str
    bio: str = ""
    tweets: List[Tweet] = field(default_factory=list)


@dataclass
class ScrapeResult:
    """Container for scraping results."""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None
    url: str = ""
    scraped_at: Optional[str] = None


@dataclass
class SearchResult:
    """Represents a search result."""
    keyword: str
    scraped_at: str
    total_tweets_found: int
    tweets_collected: int
    tweet_data: List[dict]  # List of tweet data with replies


@dataclass
class ReplyThread:
    """Represents a reply with its context."""
    reply_text: str
    reply_author: str
    reply_timestamp: Optional[str]
    reply_likes: str
    reply_url: Optional[str]
    parent_author: Optional[str]  # Who this reply is responding to
    level: int  # 0 = main tweet, 1 = direct reply, 2 = reply to reply