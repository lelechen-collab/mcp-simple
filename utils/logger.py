from loguru import logger as loguru_logger
import sys
import os

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_FORMAT = "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"

loguru_logger.remove()

loguru_logger.add(
    sys.stdout,
    level=LOG_LEVEL,
    format=LOG_FORMAT,
    colorize=True,
    backtrace=True,
    diagnose=True,
)

loguru_logger.add(
    "logs/app_{time:YYYY-MM-DD}.log",
    level=LOG_LEVEL,
    format=LOG_FORMAT,
    rotation="00:00",
    retention="7 days",
    compression="zip",
    backtrace=True,
    diagnose=True,
)

logger = loguru_logger

def get_logger(name: str = None):
    if name:
        return loguru_logger.bind(name=name)
    return logger

def log_exception(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.exception(f"Exception in {func.__name__}: {e}")
            raise
    return wrapper
