"""core/logger.py -- plain stdlib logging to data/logs/wifite4.log"""
import logging
import os
from core.config import LOG_DIR

_LOG_PATH = os.path.join(LOG_DIR, "wifite4.log")

logger = logging.getLogger("wifite4")
logger.setLevel(logging.DEBUG)

if not logger.handlers:
    fh = logging.FileHandler(_LOG_PATH)
    fh.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    ))
    logger.addHandler(fh)


def get_logger(section: str):
    return logging.getLogger(f"wifite4.{section}")
