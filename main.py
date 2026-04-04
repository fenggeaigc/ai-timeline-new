#!/usr/bin/env python3
"""
AI Timeline Data Fetcher
Main entry point for fetching and processing AI events
"""
import sys
import argparse
from typing import List, Dict, Any
from datetime import datetime

# Add src to path
sys.path.insert(0, 'src')

from src.utils.logger import log
from src.storage.models import init_db, get_session, SourceEvent
from src.fetcher.arxiv import ArxivFetcher, fetch_arxiv_papers
from src.fetcher.rss_fetcher import RSSFetcher, fetch_rss_feeds, list_rss_sources
from config.settings import DATABASE_URL


def setup_database():
    """Initialize database tables."""
    log.info("Setting up database...")
    init_db()
    log.info("Database ready!")


def fetch_and_save_arxiv(days_back: int = 1, max_results: int = 50) -> int:
    """
    Fetch arXiv papers and save to database.
    
    Args:
        days_back: Number of days to look back
        max_results: Maximum results to fetch
        
    Returns:
        Number of events saved
    """
    log.info(f"Fetching arXiv papers (last {days_back} days)...")
    
    # Fetch papers
    papers = fetch_arxiv_papers(days_back=days_back, max_results=max_results)
    
    if not papers:
        log.warning("No papers fetched from arXiv")
        return 0
    
    log.info(f"Fetched {len(papers)} papers from arXiv")
    
    # Save to database
    session = get_session()
    saved_count = 0
    
    try:
        for paper in papers:
            # Check if already exists
            existing = session.query(SourceEvent).filter_by(
                url=paper['url'],
                source='arXiv'
            ).first()
            
            if existing:
                log.debug(f"Skipping duplicate: {paper['title'][:50]}...")
                continue
            
            # Create new event
            event = SourceEvent(
                title=paper['title'],
                url=paper['url'],
                source='arXiv',
                source_publish_date=paper['source_publish_date'],
                event_date=paper['event_date'],
                description=paper['description'],
                author=paper['author'],
                raw_data=paper.get('raw_data'),
                crawl_status='completed'
            )
            
            session.add(event)
            saved_count += 1
            log.debug(f"Added: {paper['title'][:50]}...")
        
        session.commit()
        log.info(f"Saved {saved_count} new arXiv papers to database")
        
    except Exception as e:
        log.error(f"Error saving arXiv papers: {e}")
        session.rollback()
    finally:
        session.close()
    
    return saved_count


def fetch_and_save_rss(source_id: str = None, max_entries: int = 10) -> int:
    """
    Fetch RSS feeds and save to database.
    
    Args:
        source_id: Specific source to fetch, or None for all
        max_entries: Maximum entries per source
        
    Returns:
        Number of events saved
    """
    sources = list_rss_sources()
    
    if source_id and source_id not in sources:
        log.error(f"Unknown source: {source_id}")
        log.info(f"Available sources: {', '.join(sources.keys())}")
        return 0
    
    source_name = sources[source_id]['name'] if source_id else "all RSS sources"
    log.info(f"Fetching RSS feeds from {source_name}...")
    
    # Fetch feeds
    events = fetch_rss_feeds(source_id=source_id, max_entries=max_entries)
    
    if not events:
        log.warning(f"No events fetched from RSS feeds")
        return 0
    
    log.info(f"Fetched {len(events)} events from RSS feeds")
    
    # Save to database
    session = get_session()
    saved_count = 0
    
    try:
        for event_data in events:
            # Check if already exists
            existing = session.query(SourceEvent).filter_by(
                url=event_data['url'],
                source=event_data['source']
            ).first()
            
            if existing:
                log.debug(f"Skipping duplicate: {event_data['title'][:50]}...")
                continue
            
            # Create new event
            event = SourceEvent(
                title=event_data['title'],
                url=event_data['url'],
                source=event_data['source'],
                source_publish_date=event_data['source_publish_date'],
                event_date=event_data['event_date'],
                description=event_data['description'],
                author=event_data['author'],
                image_url=event_data.get('image_url'),
                raw_data=event_data.get('raw_data'),
                crawl_status='completed'
            )
            
            session.add(event)
            saved_count += 1
            log.debug(f"Added: {event_data['title'][:50]}...")
        
        session.commit()
        log.info(f"Saved {saved_count} new RSS events to database")
        
    except Exception as e:
        log.error(f"Error saving RSS events: {e}")
        session.rollback()
    finally:
        session.close()
    
    return saved_count


def show_stats():
    """Show database statistics."""
    session = get_session()
    
    try:
        total = session.query(SourceEvent).count()
        by_source = session.query(
            SourceEvent.source,
            SourceEvent.crawl_status
        ).group_by(SourceEvent.source).count()
        
        log.info("=== Database Statistics ===")
        log.info(f"Total source events: {total}")
        log.info(f"Unique sources: {by_source}")
        
    except Exception as e:
        log.error(f"Error getting stats: {e}")
    finally:
        session.close()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='AI Timeline Data Fetcher',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --setup                 # Initialize database
  python main.py --arxiv --days 7        # Fetch arXiv papers from last 7 days
  python main.py --rss --source openai   # Fetch OpenAI blog RSS
  python main.py --all                   # Fetch from all sources
  python main.py --stats                 # Show database statistics
        """
    )
    
    parser.add_argument('--setup', action='store_true',
                        help='Initialize database tables')
    parser.add_argument('--arxiv', action='store_true',
                        help='Fetch from arXiv')
    parser.add_argument('--rss', action='store_true',
                        help='Fetch from RSS feeds')
    parser.add_argument('--all', action='store_true',
                        help='Fetch from all sources')
    parser.add_argument('--source', type=str,
                        help='Specific RSS source ID to fetch')
    parser.add_argument('--days', type=int, default=1,
                        help='Number of days to look back (default: 1)')
    parser.add_argument('--max-results', type=int, default=50,
                        help='Maximum results per source (default: 50)')
    parser.add_argument('--stats', action='store_true',
                        help='Show database statistics')
    
    args = parser.parse_args()
    
    # Setup database
    if args.setup:
        setup_database()
        return
    
    # Show stats
    if args.stats:
        show_stats()
        return
    
    # Ensure database is initialized
    setup_database()
    
    # Fetch data
    total_saved = 0
    
    if args.all or args.arxiv:
        total_saved += fetch_and_save_arxiv(
            days_back=args.days,
            max_results=args.max_results
        )
    
    if args.all or args.rss or args.source:
        total_saved += fetch_and_save_rss(
            source_id=args.source,
            max_entries=args.max_results
        )
    
    if not any([args.all, args.arxiv, args.rss, args.source]):
        parser.print_help()
        return
    
    log.info("=" * 50)
    log.info(f"Fetch complete! Total new events saved: {total_saved}")
    log.info("=" * 50)


if __name__ == '__main__':
    main()