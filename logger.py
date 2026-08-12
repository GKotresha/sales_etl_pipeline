"""
Shared logger. Logs to both console and a rotating-by-run file under logs/,
so every pipeline execution leaves an audit trail (important for debugging
production DE failures).
"""
import logging
import sys
from datetime import datetime

from src import config


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)

    if logger.handlers:
        # already configured (avoids duplicate handlers on re-import)
        return logger

    logger.setLevel(config.LOG_LEVEL)

    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = config.LOG_DIR / f"pipeline_{datetime.now():%Y%m%d}.log"

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(fmt)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
