"""
arXiv API Fetcher
Fetches AI-related papers from arXiv using their official API
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import xml.etree.ElementTree as ET
from src.fetcher.base import BaseFetcher
from src.utils.logger import log
from config.settings import (
    ARXIV_API_URL, ARXIV_MAX_RESULTS, ARXIV_DELAY_SECONDS, ARXIV_CATEGORIES
)


class ArxivFetcher(BaseFetcher):
    """
    Fetcher for arXiv AI papers using the official API.
    
    arXiv API Documentation: https://arxiv.org/help/api
    Rate Limits: Reasonable use is free, no strict limits for typical usage
    """
    
    def __init__(self, delay: float = ARXIV_DELAY_SECONDS, **kwargs):
        """
        Initialize arXiv fetcher.
        
        Args:
            delay: Delay between requests (arXIV is generous but we still be polite)
        """
        super().__init__(delay=delay, **kwargs)
        self.api_url = ARXIV_API_URL
        self.max_results = ARXIV_MAX_RESULTS
        self.categories = ARXIV_CATEGORIES
        
    def _build_query(self, categories: List[str]) -> str:
        """
        Build arXiv search query for AI-related categories.
        
        Args:
            categories: List of arXiv category codes
            
        Returns:
            URL-encoded query string
        """
        # Build OR query for categories: cat:cs.AI OR cat:cs.CL OR ...
        cat_query = " OR ".join([f"cat:{cat}" for cat in categories])
        return f"({cat_query})"
    
    def fetch_data(
        self,
        days_back: int = 1,
        max_results: Optional[int] = None,
        categories: Optional[List[str]] = None
    ) -> Optional[str]:
        """
        Fetch recent papers from arXiv API.
        
        Args:
            days_back: Number of days to look back
            max_results: Maximum results to return (default from config)
            categories: List of arXiv categories to search
            
        Returns:
            Raw XML response string or None if failed
        """
        max_results = max_results or self.max_results
        categories = categories or self.categories
        
        # Calculate date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days_back)
        
        # Build query parameters
        query = self._build_query(categories)
        params = {
            'search_query': query,
            'start': 0,
            'max_results': max_results,
            'sortBy': 'submittedDate',
            'sortOrder': 'descending'
        }
        
        log.info(f"Fetching arXiv papers from last {days_back} days")
        log.debug(f"Query: {query}, Max results: {max_results}")
        
        response = self.fetch(self.api_url, params=params)
        
        if response:
            return response.text
        return None
    
    def parse_data(self, raw_data: str) -> List[Dict[str, Any]]:
        """
        Parse arXiv Atom feed XML into standardized events.
        
        Args:
            raw_data: Raw XML string from arXiv API
            
        Returns:
            List of standardized event dictionaries
        """
        events = []
        
        try:
            # Parse XML
            root = ET.fromstring(raw_data.encode('utf-8'))
            
            # Define namespaces
            ns = {
                'atom': 'http://www.w3.org/2005/Atom',
                'arxiv': 'http://arxiv.org/schemas/atom'
            }
            
            # Find all entry elements (papers)
            entries = root.findall('atom:entry', ns)
            
            log.info(f"Found {len(entries)} entries in arXiv feed")
            
            for entry in entries:
                try:
                    # Extract basic fields
                    title = self._get_text(entry, 'atom:title', ns)
                    summary = self._get_text(entry, 'atom:summary', ns)
                    published = self._get_text(entry, 'atom:published', ns)
                    updated = self._get_text(entry, 'atom:updated', ns)
                    
                    # Get arXiv ID and URL
                    id_elem = entry.find('atom:id', ns)
                    arxiv_url = id_elem.text if id_elem is not None else ""
                    
                    # Get PDF link
                    pdf_url = ""
                    for link in entry.findall('atom:link', ns):
                        if link.get('title') == 'pdf':
                            pdf_url = link.get('href', '')
                            break
                    
                    # Get authors
                    authors = []
                    for author in entry.findall('atom:author', ns):
                        name = author.find('atom:name', ns)
                        if name is not None:
                            authors.append(name.text)
                    
                    # Get categories
                    categories = []
                    for category in entry.findall('atom:category', ns):
                        term = category.get('term')
                        if term:
                            categories.append(term)
                    
                    # Parse dates
                    publish_date = None
                    if published:
                        try:
                            publish_date = datetime.fromisoformat(published.replace('Z', '+00:00'))
                        except ValueError:
                            pass
                    
                    # Build description
                    description = self._build_description(summary, categories, authors)
                    
                    # Create standardized event
                    event = self.to_standard_format(
                        title=title.strip() if title else "Untitled",
                        url=pdf_url or arxiv_url,
                        source="arXiv",
                        description=description,
                        author=", ".join(authors[:3]) if authors else None,  # Limit to first 3 authors
                        publish_date=publish_date,
                        category="research",
                        raw_data={
                            'arxiv_id': arxiv_url.split('/')[-1] if arxiv_url else None,
                            'categories': categories,
                            'published': published,
                            'updated': updated
                        }
                    )
                    
                    events.append(event)
                    
                except Exception as e:
                    log.error(f"Error parsing arXiv entry: {e}")
                    continue
                    
        except ET.ParseError as e:
            log.error(f"Error parsing arXiv XML: {e}")
        
        return events
    
    def _get_text(self, element, path, namespaces) -> str:
        """Safely extract text from XML element."""
        elem = element.find(path, namespaces)
        return elem.text if elem is not None else ""
    
    def _build_description(self, summary: str, categories: List[str], authors: List[str]) -> str:
        """
        Build a rich description from paper metadata.
        
        Args:
            summary: Paper abstract
            categories: arXiv categories
            authors: List of authors
            
        Returns:
            Formatted description string
        """
        parts = []
        
        # Add abstract
        if summary:
            # Clean up abstract (remove extra whitespace)
            abstract = " ".join(summary.split())
            parts.append(abstract[:500])  # Limit length
            if len(abstract) > 500:
                parts[-1] += "..."
        
        # Add categories
        if categories:
            parts.append(f"\n\nCategories: {', '.join(categories[:5])}")
        
        return "\n".join(parts)


# Convenience function for direct usage
def fetch_arxiv_papers(days_back: int = 1, max_results: int = 50) -> List[Dict[str, Any]]:
    """
    Convenience function to fetch arXiv papers.
    
    Args:
        days_back: Number of days to look back
        max_results: Maximum results to return
        
    Returns:
        List of standardized event dictionaries
    """
    fetcher = ArxivFetcher()
    return fetcher.run(days_back=days_back, max_results=max_results)