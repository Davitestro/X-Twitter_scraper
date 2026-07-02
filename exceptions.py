"""
Custom exceptions for the X.com scraper.
"""


class ScraperError(Exception):
    """Base exception for scraper errors."""
    pass


class BrowserConnectionError(ScraperError):
    """Raised when unable to connect to browser."""
    pass


class LoginError(ScraperError):
    """Raised when user is not logged in."""
    pass


class TweetNotFoundError(ScraperError):
    """Raised when tweet cannot be found."""
    pass


class ProfileNotFoundError(ScraperError):
    """Raised when profile cannot be found."""
    pass


class ElementNotFoundError(ScraperError):
    """Raised when expected element is not found."""
    pass