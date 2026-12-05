import logging
import sys


def setup_logging(level: str = "INFO", fmt: str | None = None) -> logging.Logger:
    """Configure the root logger once. Returns the logger instance."""
    logger = logging.getLogger("oam")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(fmt or "%(asctime)s | %(name)s | %(levelname)s | %(message)s")
        formatter.datefmt = "%Y-%m-%d %H:%M:%S"
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the given name."""
    return logging.getLogger(name)