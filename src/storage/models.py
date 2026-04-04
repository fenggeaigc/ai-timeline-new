"""
Data Models for AI Timeline
SQLAlchemy models for source_events, processed_events, and published_events tables
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    create_engine, Column, BigInteger, String, Text, DateTime, 
    Integer, Boolean, JSON, ForeignKey, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from config.settings import DATABASE_URL
from src.utils.logger import log

Base = declarative_base()


class SourceEvent(Base):
    """Raw data fetched from sources"""
    __tablename__ = 'source_events'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    url = Column(Text, nullable=False)
    source = Column(String(200), nullable=False)
    source_publish_date = Column(DateTime, nullable=True)
    event_date = Column(DateTime, nullable=True)
    description = Column(Text, nullable=True)
    author = Column(String(200), nullable=True)
    image_url = Column(Text, nullable=True)
    raw_data = Column(JSON, nullable=True)
    crawl_status = Column(String(50), default='pending')  # pending/processing/completed/failed
    crawled_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    processed_event = relationship("ProcessedEvent", back_populates="source_event", uselist=False)
    
    __table_args__ = (
        Index('idx_crawl_status_created_date', 'created_at', 'crawl_status'),
        Index('idx_crawl_status_crawled_date', 'crawled_at', 'crawl_status'),
    )
    
    def __repr__(self):
        return f"<SourceEvent(id={self.id}, title='{self.title[:50]}...', source='{self.source}')>"


class ProcessedEvent(Base):
    """Processed and classified events"""
    __tablename__ = 'processed_events'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    source_event_id = Column(BigInteger, ForeignKey('source_events.id'), unique=True, nullable=False)
    title = Column(String(500), nullable=False)
    url = Column(Text, nullable=False)
    source = Column(String(200), nullable=False)
    category = Column(String(50), nullable=True)  # research/industry/companies/education/community
    source_publish_date = Column(DateTime, nullable=True)
    event_date = Column(DateTime, nullable=True)
    description = Column(Text, nullable=True)
    author = Column(String(200), nullable=True)
    image_url = Column(Text, nullable=True)
    quality_score = Column(Integer, nullable=True)  # 0-100
    process_status = Column(String(50), default='pending')  # pending/completed
    review_status = Column(String(50), default='pending')  # pending/approved/rejected
    score_threshold = Column(Integer, default=70)
    processed_at = Column(DateTime, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    source_event = relationship("SourceEvent", back_populates="processed_event")
    published_event = relationship("PublishedEvent", back_populates="processed_event", uselist=False)
    
    __table_args__ = (
        Index('idx_process_status_created_date', 'created_at', 'process_status'),
        Index('idx_process_status_processed_date', 'processed_at', 'process_status', 'quality_score'),
        Index('idx_review_status_reviewed_date', 'reviewed_at', 'review_status'),
    )
    
    def __repr__(self):
        return f"<ProcessedEvent(id={self.id}, title='{self.title[:50]}...', score={self.quality_score})>"


class PublishedEvent(Base):
    """Events ready for publication"""
    __tablename__ = 'published_events'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    processed_event_id = Column(BigInteger, ForeignKey('processed_events.id'), unique=True, nullable=False)
    title = Column(String(500), nullable=False)
    url = Column(Text, nullable=False)
    source = Column(String(200), nullable=False)
    category = Column(String(50), nullable=True)
    source_publish_date = Column(DateTime, nullable=True)
    event_date = Column(DateTime, nullable=True)
    description = Column(Text, nullable=True)
    author = Column(String(200), nullable=True)
    image_url = Column(Text, nullable=True)
    quality_score = Column(Integer, nullable=True)
    published_at = Column(DateTime, default=datetime.utcnow)
    is_featured = Column(Boolean, default=False)
    view_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    processed_event = relationship("ProcessedEvent", back_populates="published_event")
    
    __table_args__ = (
        Index('idx_event_date', 'event_date', 'category'),
        Index('idx_event_date_featured', 'event_date', 'is_featured', 'category'),
    )
    
    def __repr__(self):
        return f"<PublishedEvent(id={self.id}, title='{self.title[:50]}...')>"


# Database engine and session
def init_db():
    """Initialize database tables"""
    engine = create_engine(DATABASE_URL, echo=False)
    Base.metadata.create_all(engine)
    log.info(f"Database initialized at {DATABASE_URL}")
    return engine


def get_session():
    """Get a new database session"""
    engine = create_engine(DATABASE_URL, echo=False)
    Session = sessionmaker(bind=engine)
    return Session()