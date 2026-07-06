"""
Data export functionality for CSV and JSON formats.
"""

import csv
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

from models import SearchResult


class DataExporter:
    """Handles exporting data to various formats."""
    
    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        self.json_dir = self.output_dir / "json"
        self.csv_dir = self.output_dir / "csv"
        self.json_dir.mkdir(exist_ok=True)
        self.csv_dir.mkdir(exist_ok=True)
    
    def export_search_result(self, result: SearchResult, 
                            formats: List[str] = ["json", "csv"]) -> Dict[str, Path]:
        """
        Export a search result to specified formats.
        
        Args:
            result: SearchResult object
            formats: List of formats to export ('json', 'csv')
        
        Returns:
            Dictionary mapping format to file path
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = f"search_{result.keyword.replace(' ', '_')}_{timestamp}"
        
        exported_files = {}
        
        if "json" in formats:
            json_path = self.export_json(result, base_name)
            exported_files["json"] = json_path
        
        if "csv" in formats:
            csv_paths = self.export_csv(result, base_name)
            exported_files.update(csv_paths)
        
        return exported_files
    
    def export_json(self, result: SearchResult, base_name: str) -> Path:
        """Export search result as JSON."""
        filepath = self.json_dir / f"{base_name}.json"
        
        # Convert to serializable dict
        data = {
            "keyword": result.keyword,
            "scraped_at": result.scraped_at,
            "total_tweets_found": result.total_tweets_found,
            "tweets_collected": result.tweets_collected,
            "tweets": result.tweet_data
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"  ✅ JSON exported: {filepath}")
        return filepath
    
    def export_csv(self, result: SearchResult, base_name: str) -> Dict[str, Path]:
        """
        Export search result as multiple CSV files.
        
        Returns:
            Dictionary with 'main_tweets' and 'replies' file paths
        """
        exported = {}
        
        # 1. Export main tweets
        main_file = self.csv_dir / f"{base_name}_main_tweets.csv"
        self._export_main_tweets_csv(result, main_file)
        exported["main_tweets_csv"] = main_file
        
        # 2. Export replies
        replies_file = self.csv_dir / f"{base_name}_replies.csv"
        self._export_replies_csv(result, replies_file)
        exported["replies_csv"] = replies_file
        
        # 3. Export flat view (all data flattened)
        flat_file = self.csv_dir / f"{base_name}_flat.csv"
        self._export_flat_csv(result, flat_file)
        exported["flat_csv"] = flat_file
        
        return exported
    
    def _export_main_tweets_csv(self, result: SearchResult, filepath: Path):
        """Export main tweets to CSV."""
        if not result.tweet_data:
            # Create empty file with headers
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'keyword', 'tweet_url', 'tweet_text', 'created_at',
                    'like_count', 'reply_count', 'retweet_count', 'author'
                ])
            return
        
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            fieldnames = [
                'keyword',
                'tweet_url',
                'tweet_text',
                'created_at',
                'like_count',
                'reply_count',
                'retweet_count',
                'author'
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for tweet in result.tweet_data:
                # Extract author from URL
                author = self._extract_author_from_url(tweet.get('url', ''))
                
                writer.writerow({
                    'keyword': result.keyword,
                    'tweet_url': tweet.get('url', ''),
                    'tweet_text': tweet.get('text', '').replace('\n', ' '),
                    'created_at': tweet.get('created_at', ''),
                    'like_count': tweet.get('like_count', '0'),
                    'reply_count': tweet.get('reply_count', '0'),
                    'retweet_count': tweet.get('retweet_count', '0'),
                    'author': author
                })
        
        print(f"  ✅ Main tweets CSV: {filepath}")
    
    def _export_replies_csv(self, result: SearchResult, filepath: Path):
        """Export all replies to CSV."""
        if not result.tweet_data:
            # Create empty file with headers
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'keyword', 'parent_tweet_url', 'parent_author', 
                    'reply_text', 'reply_author', 'reply_created_at',
                    'reply_likes', 'reply_level'
                ])
            return
        
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            fieldnames = [
                'keyword',
                'parent_tweet_url',
                'parent_author',
                'parent_tweet_text',
                'reply_text',
                'reply_author',
                'reply_created_at',
                'reply_likes',
                'reply_level'
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for tweet in result.tweet_data:
                parent_url = tweet.get('url', '')
                parent_author = self._extract_author_from_url(parent_url)
                parent_text = tweet.get('text', '').replace('\n', ' ')
                
                replies = tweet.get('replies', [])
                if not replies:
                    continue
                
                for reply in replies:
                    # Reply is a dict with Tweet fields
                    reply_author = self._extract_author_from_reply(reply)
                    
                    writer.writerow({
                        'keyword': result.keyword,
                        'parent_tweet_url': parent_url,
                        'parent_author': parent_author,
                        'parent_tweet_text': parent_text[:100] + '...' if len(parent_text) > 100 else parent_text,
                        'reply_text': reply.get('text', '').replace('\n', ' '),
                        'reply_author': reply_author,
                        'reply_created_at': reply.get('created_at', ''),
                        'reply_likes': reply.get('like_count', '0'),
                        'reply_level': 1  # First level replies
                    })
        
        print(f"  ✅ Replies CSV: {filepath}")
    
    def _export_flat_csv(self, result: SearchResult, filepath: Path):
        """
        Export flattened view where each row is a tweet+reply combination.
        Useful for analysis in tools like Excel.
        """
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            fieldnames = [
                'keyword',
                'tweet_url',
                'tweet_author',
                'tweet_text',
                'tweet_likes',
                'tweet_reply_count',
                'tweet_retweets',
                'reply_number',
                'reply_text',
                'reply_author',
                'reply_likes',
                'reply_created_at'
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for tweet in result.tweet_data:
                replies = tweet.get('replies', [])
                tweet_author = self._extract_author_from_url(tweet.get('url', ''))
                
                if not replies:
                    # Still output the main tweet with empty replies
                    writer.writerow({
                        'keyword': result.keyword,
                        'tweet_url': tweet.get('url', ''),
                        'tweet_author': tweet_author,
                        'tweet_text': tweet.get('text', '').replace('\n', ' '),
                        'tweet_likes': tweet.get('like_count', '0'),
                        'tweet_reply_count': tweet.get('reply_count', '0'),
                        'tweet_retweets': tweet.get('retweet_count', '0'),
                        'reply_number': 0,
                        'reply_text': '',
                        'reply_author': '',
                        'reply_likes': '',
                        'reply_created_at': ''
                    })
                else:
                    for idx, reply in enumerate(replies, 1):
                        reply_author = self._extract_author_from_reply(reply)
                        
                        writer.writerow({
                            'keyword': result.keyword,
                            'tweet_url': tweet.get('url', ''),
                            'tweet_author': tweet_author,
                            'tweet_text': tweet.get('text', '').replace('\n', ' '),
                            'tweet_likes': tweet.get('like_count', '0'),
                            'tweet_reply_count': tweet.get('reply_count', '0'),
                            'tweet_retweets': tweet.get('retweet_count', '0'),
                            'reply_number': idx,
                            'reply_text': reply.get('text', '').replace('\n', ' '),
                            'reply_author': reply_author,
                            'reply_likes': reply.get('like_count', '0'),
                            'reply_created_at': reply.get('created_at', '')
                        })
        
        print(f"  ✅ Flat CSV: {filepath}")
    
    def _extract_author_from_url(self, url: str) -> str:
        """Extract author username from tweet URL."""
        try:
            # URL format: https://x.com/username/status/123
            parts = url.replace('https://', '').replace('http://', '').split('/')
            if len(parts) >= 2:
                if parts[0] in ['x.com', 'twitter.com']:
                    return '@' + parts[1]
                return parts[0]
        except Exception:
            pass
        return 'unknown'
    
    def _extract_author_from_reply(self, reply: Dict) -> str:
        """Extract author from reply data."""
        # If the reply has a URL, try to extract from there
        if 'url' in reply and reply['url']:
            return self._extract_author_from_url(reply['url'])
        
        # Otherwise, look for author field
        if 'author' in reply:
            return reply['author']
        
        return 'unknown'
    
    def export_batch_results(self, results: Dict[str, SearchResult],
                           formats: List[str] = ["json", "csv"]) -> Dict[str, Dict]:
        """
        Export multiple search results.
        
        Args:
            results: Dictionary mapping keyword to SearchResult
            formats: List of formats to export
        
        Returns:
            Dictionary mapping keyword to exported file paths
        """
        exported = {}
        
        for keyword, result in results.items():
            print(f"\n📤 Exporting data for '{keyword}'...")
            exported[keyword] = self.export_search_result(result, formats)
        
        return exported