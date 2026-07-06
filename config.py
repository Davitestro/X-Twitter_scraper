"""
Configuration settings for the X.com scraper.
"""

import os
from pathlib import Path

# Debug directory
DEBUG_DIR = Path(__file__).parent / "debug"
DEBUG_DIR.mkdir(exist_ok=True)

# Default debugging port
CDP_PORT = int(os.getenv("CDP_PORT", "9222"))

# Timeouts (in milliseconds)
TIMEOUT_NAVIGATION = 10000
TIMEOUT_ELEMENT = 15000
TIMEOUT_WAIT = 2000

# Scrolling settings
SCROLL_AMOUNT = 3000
SCROLL_DELAY = 1500

# Retry settings
MAX_RETRIES = 3
MAX_ATTEMPTS = 15

# User agent for Chrome
CHROME_PATHS = {
    "linux": ["google-chrome", "chromium", "chromium-browser", "google-chrome-stable"],
    "darwin": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "win32": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ]
}

SEARCH_SCROLL_AMOUNT = 800
SEARCH_SCROLL_DELAY = 1500
DEFAULT_MAX_TWEETS = 10
DEFAULT_REPLIES = 5


OUTPUT_DIR = Path("output")
DATA_DIR = Path("data")

