"""
Logging configuration for AI Timeline
"""
import sys
from pathlib import Path
from loguru import logger
from config.settings import LOG_LEVEL, LOG_FILE

def setup_logger():
    """Configure and return logger instance"""
    # Remove default handler
    logger.remove()
    
    # Add console handler
    logger.add(
        sys.stdout,
        level=LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
               "<level>{message}</level>",
        colorize=True
    )
    
    # Add file handler
    log_path = Path(LOG_FILE)
    log_path.parent.mkdir(exist_ok=True)
    
    logger.add(
        LOG_FILE,
        level=LOG_LEVEL,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="10 MB",
        retention="30 days",
        encoding="utf-8"
    )
    
    return logger

# Global logger instance
log = setup_logger()