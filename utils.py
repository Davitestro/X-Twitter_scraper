"""
Utility functions for the X.com scraper.
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional


def parse_count(raw: str) -> str:
    """X shows counts like '1.2K' or '3,481' — return as-is."""
    return raw.strip() if raw else "0"


def is_profile_url(url: str) -> bool:
    """Check if URL is a profile page."""
    return "/status/" not in url and bool(
        re.search(r"(?:x|twitter)\.com/[A-Za-z0-9_]+/?$", url)
    )


def extract_username_from_url(url: str) -> Optional[str]:
    """Extract username from X.com URL."""
    match = re.search(r"(?:x|twitter)\.com/([A-Za-z0-9_]+)", url)
    return match.group(1) if match else None


def save_result(data: dict, prefix: str = "scraped") -> str:
    """Save result to a JSON file."""
    filename = f"{prefix}_{int(time.time())}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return filename


def kill_existing_chrome():
    """Kill any existing Chrome processes to avoid conflicts."""
    try:
        if sys.platform.startswith("linux") or sys.platform == "darwin":
            subprocess.run(["pkill", "-f", "chrome"], capture_output=True)
            time.sleep(2)
        elif sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/IM", "chrome.exe"], 
                         capture_output=True)
            time.sleep(2)
    except Exception as e:
        print(f"  Note: Could not kill Chrome processes: {e}")