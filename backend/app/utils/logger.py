"""
Structured JSON logger with PII scrubbing.
"""
import logging
import json
import re
import sys
from datetime import datetime, timezone
from typing import Any


# Fields that should never appear in logs
_SCRUB_KEYS = {
    "password", "password_confirm", "token", "access_token", "refresh_token",
    "secret", "credit_card", "card_number", "cvv", "totp_secret",
    "authorization", "cookie", "set-cookie",
}

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(r"\+?\d[\d\s\-\(\)]{7,}\d")


def _scrub(obj: Any, depth: int = 0) -> Any:
    """Recursively scrub sensitive values from log payloads."""
    if depth > 10:
        return obj
    if isinstance(obj, dict):
        return {
            k: "***REDACTED***" if k.lower() in _SCRUB_KEYS else _scrub(v, depth + 1)
            for k, v in obj.items()
        }
    if isinstance(obj, (list, tuple)):
        return [_scrub(i, depth + 1) for i in obj]
    if isinstance(obj, str):
        # Mask email addresses
        obj = _EMAIL_RE.sub(lambda m: m.group(0)[:3] + "***@***", obj)
        return obj
    return obj


class JSONFormatter(logging.Formatter):
    """Emit log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        # Attach any extra fields the caller passed
        for key, value in record.__dict__.items():
            if key not in {
                "args", "created", "exc_info", "exc_text", "filename",
                "funcName", "id", "levelname", "levelno", "lineno",
                "message", "module", "msecs", "msg", "name", "pathname",
                "process", "processName", "relativeCreated", "stack_info",
                "taskName", "thread", "threadName",
            }:
                payload[key] = value

        return json.dumps(_scrub(payload), default=str)


def configure_logging(level: str = "INFO") -> None:
    """Call once at app startup to wire up JSON logging."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    if not root.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())
        root.addHandler(handler)

    # Silence noisy third-party loggers
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
