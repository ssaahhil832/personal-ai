import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler

from app.config import config


def setup_logging(name: str = "aura") -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, config.log_level.upper(), logging.INFO))

    formatter = logging.Formatter(config.log_format)

    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(logging.DEBUG)
    stdout_handler.setFormatter(formatter)

    log_file = config.logs_dir / f"{name}.log"
    file_handler = RotatingFileHandler(
        log_file, maxBytes=10_485_760, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    logger.handlers.clear()
    logger.addHandler(stdout_handler)
    logger.addHandler(file_handler)

    return logger


aura_logger = setup_logging()
