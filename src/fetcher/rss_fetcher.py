"""
RSS Feed Fetcher
Fetches blog posts and news from RSS feeds
"""
from datetime import datetime
from typing import List, Dict, Any, Optional
import feedparser
from src.fetcher.base import BaseFetcher
from src.utils.logger import log
from config.settings import RSS_SOURCES, DEFAULT_DELAY_SECONDS


class RSSFetcher(BaseFetcher):
    """
    Fetcher for RSS feeds from AI blogs and news sources.
    
    Uses feedparser library for robust RSS/Atom feed parsing.
    """
    
    def __init__(self, delay: float = DEFAULT_DELAY_SECONDS, **kwargs):
        """
        Initialize RSS fetcher.
        
        Args:
            delay: Delay between requests to different sources
        """
        super().__init__(delay=delay, **kwargs)
        self.sources = RSS_SOURCES
        
    def fetch_data(
        self,
        source_id: Optional[str] = None,
        max_entries: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Fetch RSS feeds from specified sources.
        
        Args:
            source_id: Specific source ID to fetch, or None for all
            max_entries: Maximum entries per source
            
        Returns:
            List of feed data dictionaries
        """
        results = []
        
        # Determine which sources to fetch
        if source_id:
            if source_id not in self.sources:
                log.error(f"Unknown source: {source_id}")
                return []
            sources_to_fetch = {source_id: self.sources[source_id]}
        else:
            sources_to_fetch = self.sources
        
        # Fetch each source
        for sid, config in sources_to_fetch.items():
            log.info(f"Fetching RSS feed: {config['name']}")
            
            # Use feedparser to fetch and parse
            feed_data = self._fetch_feed(config['url'])
            
            if feed_data:
                results.append({
                    'source_id': sid,
                    'source_name': config['name'],
                    'category': config.get('category', 'industry'),
                    'feed': feed_data,
                    'max_entries': max_entries
                })
            else:
                log.error(f"Failed to fetch RSS from {config['name']}")
        
        return results
    
    def _fetch_feed(self, url: str) -> Optional[feedparser.FeedParserDict]:
        """
        Fetch and parse RSS feed using feedparser.
        
        Args:
            url: RSS feed URL
            
        Returns:
            Parsed feed data or None if failed
        """
        try:
            # feedparser handles the HTTP request internally
            # But we still want to be polite and add delay
            if self.delay > 0:
                import time
                time.sleep(self.delay)
            
            log.debug(f"Parsing RSS feed: {url}")
            feed = feedparser.parse(url)
            
            # Check for parsing errors
            if feed.bozo:
                log.warning(f"Feed may have issues: {feed.get('bozo_exception', 'Unknown')}")
            
            return feed
            
        except Exception as e:
            log.error(f"Error parsing RSS feed {url}: {e}")
            return None
    
    def parse_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Parse RSS feed data into standardized events.
        
        Args:
            raw_data: List of feed data dictionaries from fetch_data()
            
        Returns:
            List of standardized event dictionaries
        """
        events = []
        
        for feed_info in raw_data:
            source_id = feed_info['source_id']
            source_name = feed_info['source_name']
            category = feed_info['category']
            feed = feed_info['feed']
            max_entries = feed_info['max_entries']
            
            entries = feed.get('entries', [])[:max_entries]
            log.info(f"Parsing {len(entries)} entries from {source_name}")
            
            for entry in entries:
                try:
                    event = self._parse_entry(entry, source_name, category)
                    if event:
                        events.append(event)
                except Exception as e:
                    log.error(f"Error parsing RSS entry from {source_name}: {e}")
                    continue
        
        return events
    
    def _parse_entry(
        self,
        entry: Dict,
        source_name: str,
        category: str
    ) -> Optional[Dict[str, Any]]:
        """
        Parse a single RSS entry into standardized format.
        
        Args:
            entry: RSS entry dictionary
            source_name: Name of the source
            category: Category for this source
            
        Returns:
            Standardized event dictionary or None
        """
        # Extract title
        title = entry.get('title', 'Untitled')
        
        # Extract URL (prefer link, fallback to id)
        url = entry.get('link', entry.get('id', ''))
        
        # Extract description (prefer summary, fallback to description)
        description = entry.get('summary', entry.get('description', ''))
        # Clean HTML if present
        description = self._clean_html(description)
        
        # Extract author
        author = None
        if 'author' in entry:
            author = entry['author']
        elif 'authors' in entry and entry['authors']:
            author = entry['authors'][0].get('name', '')
        
        # Extract publish date
        publish_date = None
        if 'published_parsed' in entry:
            parsed = entry['published_parsed']
            if parsed:
                publish_date = datetime(*parsed[:6])
        elif 'updated_parsed' in entry:
            parsed = entry['updated_parsed']
            if parsed:
                publish_date = datetime(*parsed[:6])
        
        # Extract image URL
        image_url = None
        if 'media_content' in entry:
            media = entry['media_content']
            if isinstance(media, list) and media:
                image_url = media[0].get('url')
        
        # Build raw data
        raw_data = {
            'feed_source': source_name,
            'entry_id': entry.get('id', ''),
            'tags': [tag.get('term') for tag in entry.get('tags', [])]
        }
        
        return self.to_standard_format(
            title=title,
            url=url,
            source=source_name,
            description=description[:500] if description else '',
            author=author,
            publish_date=publish_date,
            category=category,
            raw_data=raw_data
        )
    
    def _clean_html(self, text: str) -> str:
        """
        Basic HTML cleaning from text.
        
        Args:
            text: HTML text
            
        Returns:
            Cleaned text
        """
        import re
        # Remove HTML tags
        clean = re.sub(r'<[^>]+>', '', text)
        # Decode common HTML entities
        clean = clean.replace('&lt;', '<').replace('&gt;', '>')
        clean = clean.replace('&amp;', '&').replace('&quot;', '"')
        clean = clean.replace('&#39;', "'").replace('&nbsp;', ' ')
        return clean.strip()


# Convenience functions
def fetch_rss_feeds(source_id: Optional[str] = None, max_entries: int = 10) -> List[Dict[str, Any]]:
    """
    Convenience function to fetch RSS feeds.
    
    Args:
        source_id: Specific source to fetch, or None for all
        max_entries: Maximum entries per source
        
    Returns:
        List of standardized event dictionaries
    """
    fetcher = RSSFetcher()
    return fetcher.run(source_id=source_id, max_entries=max_entries)


def list_rss_sources() -> Dict[str, Dict[str, str]]:
    """
    List available RSS sources.
    
    Returns:
        Dictionary of source configurations
    """
    return RSS_SOURCES