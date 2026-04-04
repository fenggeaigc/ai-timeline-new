"""
Base Fetcher Class
Provides common functionality for all data fetchers
"""
import time
import requests
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime
from config.settings import (
    USER_AGENT, DEFAULT_DELAY_SECONDS, DEFAULT_TIMEOUT_SECONDS,
    DEFAULT_RETRY_TIMES, DEFAULT_RETRY_DELAY
)
from src.utils.logger import log


class BaseFetcher(ABC):
    """
    Base class for all data fetchers.
    Implements polite crawling practices and error handling.
    """
    
    def __init__(
        self,
        delay: float = DEFAULT_DELAY_SECONDS,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
        retry_times: int = DEFAULT_RETRY_TIMES,
        retry_delay: int = DEFAULT_RETRY_DELAY
    ):
        """
        Initialize fetcher with polite crawling settings.
        
        Args:
            delay: Delay between requests in seconds
            timeout: Request timeout in seconds
            retry_times: Number of retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.delay = delay
        self.timeout = timeout
        self.retry_times = retry_times
        self.retry_delay = retry_delay
        
        # Initialize session with proper headers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': USER_AGENT,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        log.info(f"Initialized {self.__class__.__name__} with delay={delay}s, timeout={timeout}s")
    
    def fetch(self, url: str, **kwargs) -> Optional[requests.Response]:
        """
        Fetch URL with polite delay and retry logic.
        
        Args:
            url: URL to fetch
            **kwargs: Additional arguments for requests.get()
        
        Returns:
            Response object or None if failed
        """
        # Politeness delay
        if self.delay > 0:
            log.debug(f"Waiting {self.delay}s before request to {url}")
            time.sleep(self.delay)
        
        # Merge default timeout with any provided kwargs
        request_kwargs = {
            'timeout': self.timeout,
            **kwargs
        }
        
        # Retry logic
        for attempt in range(self.retry_times):
            try:
                log.debug(f"Fetching {url} (attempt {attempt + 1}/{self.retry_times})")
                response = self.session.get(url, **request_kwargs)
                response.raise_for_status()
                log.info(f"Successfully fetched {url} (status={response.status_code})")
                return response
                
            except requests.exceptions.RequestException as e:
                log.warning(f"Request failed for {url}: {e}")
                
                if attempt < self.retry_times - 1:
                    log.info(f"Waiting {self.retry_delay}s before retry...")
                    time.sleep(self.retry_delay)
                else:
                    log.error(f"All {self.retry_times} attempts failed for {url}")
                    return None
        
        return None
    
    @abstractmethod
    def fetch_data(self, **kwargs) -> Any:
        """
        Abstract method to fetch data from source.
        Must be implemented by subclasses.
        
        Returns:
            Raw data from source
        """
        pass
    
    @abstractmethod
    def parse_data(self, raw_data: Any) -> list:
        """
        Abstract method to parse raw data into standardized format.
        Must be implemented by subclasses.
        
        Args:
            raw_data: Raw data from fetch_data()
            
        Returns:
            List of standardized event dictionaries
        """
        pass
    
    def to_standard_format(
        self,
        title: str,
        url: str,
        source: str,
        description: str,
        author: Optional[str] = None,
        publish_date: Optional[datetime] = None,
        category: str = "research",
        raw_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Convert fetched data to standard event format.
        
        Args:
            title: Event title
            url: Original URL
            source: Source name
            description: Event description
            author: Author name (optional)
            publish_date: Publication date (optional)
            category: Event category
            raw_data: Original raw data (optional)
            
        Returns:
            Standardized event dictionary
        """
        return {
            'title': title,
            'url': url,
            'source': source,
            'source_publish_date': publish_date,
            'event_date': publish_date,
            'description': description,
            'author': author,
            'category': category,
            'raw_data': raw_data,
            'crawled_at': datetime.utcnow()
        }
    
    def run(self, **kwargs) -> list:
        """
        Execute full fetch and parse workflow.
        
        Returns:
            List of standardized events
        """
        log.info(f"Starting fetch workflow for {self.__class__.__name__}")
        
        raw_data = self.fetch_data(**kwargs)
        if raw_data is None:
            log.error(f"Failed to fetch data from {self.__class__.__name__}")
            return []
        
        events = self.parse_data(raw_data)
        log.info(f"Successfully parsed {len(events)} events from {self.__class__.__name__}")
        
        return events