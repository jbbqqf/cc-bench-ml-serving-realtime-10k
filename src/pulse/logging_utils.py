"""Structured logging setup for Pulse.

Cloud Run scrapes stdout as json, so we emit json lines with a stable set of
fields (severity, time, message, plus whatever extra= we pass). Keep this dead
simple -- no handlers-of-handlers, it makes the log volume hard to reason about.
"""
from __future__ import annotations

import logging
import os
import sys
from typing import Any

_CONFIGURED = False

# Cloud Logging wants `severity`, not `levelname`. The python-json-logger rename
# map handles that for us when the lib is present.
_RENAME = {"levelname": "severity", "asctime": "time"}


def configure(level: str | None = None) -> None:
    """Idempotently configure root logging. Call once at process start."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    lvl = (level or os.environ.get("PULSE_LOG_LEVEL", "INFO")).upper()

    handler = logging.StreamHandler(sys.stdout)
    try:
        # lazy: python-json-logger is a runtime dep but keep import local so a
        # broken install degrades to plain text rather than crashing boot.
        from pythonjsonlogger import jsonlogger

        fmt = jsonlogger.JsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s",
            rename_fields=_RENAME,
        )
        handler.setFormatter(fmt)
    except Exception:  # pragma: no cover - fallback path
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )

    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(lvl)
    _CONFIGURED = True


def get_logger(name: str, **context: Any) -> logging.LoggerAdapter:
    """Return a logger bound with some static context fields."""
    if not _CONFIGURED:
        configure()
    return logging.LoggerAdapter(logging.getLogger(name), extra=context)
