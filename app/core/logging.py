"""Structured logging configuration."""
import logging
import sys
from app.core.config import get_settings

def setup_logging() -> logging.Logger:
    """Configure structured logging for the application."""
    settings = get_settings()
    logger = logging.getLogger("erp_intelligence")
    logger.setLevel(getattr(logging, settings.LOG_LEVEL))

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger

logger = setup_logging()
