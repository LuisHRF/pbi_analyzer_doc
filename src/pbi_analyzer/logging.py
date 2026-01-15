from __future__ import annotations

import logging
import sys
from typing import Iterable, List
import structlog

from .config import Settings

def _base_processors() -> List[structlog.types.Processor]:
    return [
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

def configure_logging(settings: Settings) -> None:
    shared = _base_processors()

    if settings.log_format == "json":
        renderer = structlog.processors.JSONRenderer()
        formatter = structlog.stdlib.ProcessorFormatter(
            processor = renderer,
            foreign_pre_chain = [
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
            ],
        )
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(formatter)
        logging.basicConfig(
            level=getattr(logging, settings.log_level),
            handlers=[handler],
            force=True,
        )
        structlog.configure(
            processors = [
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                *shared,
                renderer,
            ],
            logger_factory = structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use = True,
        )

    else:
        renderer = structlog.dev.ConsoleRenderer()
        logging.basicConfig(
            level=getattr(logging, settings.log_level),
            stream=sys.stdout,
            force=True,
        )
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                *shared,
                renderer,
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )