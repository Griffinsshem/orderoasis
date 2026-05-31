"""
logger.py — Secure Structured Logging
---------------------------------------
Provides a get_logger() factory used across the entire app.
Key security principles:
  - Sensitive fields (passwords, tokens, card numbers) are never logged
  - Log format is structured so it can be parsed by monitoring tools
  - Different log levels for dev (DEBUG) vs prod (WARNING)
"""

import logging
import os
import re


# Any log message containing these patterns gets the value replaced with ***
# This prevents accidental leaking of secrets into log files.
SENSITIVE_PATTERNS = [
    (re.compile(r'(password["\'\s:=]+)[^\s,}]+', re.IGNORECASE), r'\1***'),
    (re.compile(r'(token["\'\s:=]+)[^\s,}]+', re.IGNORECASE),    r'\1***'),
    (re.compile(r'(secret["\'\s:=]+)[^\s,}]+', re.IGNORECASE),   r'\1***'),
    (re.compile(r'(card_number["\'\s:=]+)[^\s,}]+', re.IGNORECASE), r'\1***'),
    (re.compile(r'(cvv["\'\s:=]+)[^\s,}]+', re.IGNORECASE),      r'\1***'),
]


class SensitiveDataFilter(logging.Filter):
    """
    A logging.Filter subclass that scrubs sensitive data from every
    log record before it gets written to the handler (file or console).
    Attached to the logger in get_logger() below.
    """
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = str(record.msg)
        for pattern, replacement in SENSITIVE_PATTERNS:
            record.msg = pattern.sub(replacement, record.msg)
        return True 


class OrderOasisFormatter(logging.Formatter):
    """
    Custom formatter that adds structured context to every log line.
    Format: TIMESTAMP [LEVEL] module_name: message
    Example: 2024-01-15 10:23:45 [WARNING] auth_service: Failed login for user 42
    """
    FORMAT = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
    DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

    def __init__(self):
        super().__init__(fmt=self.FORMAT, datefmt=self.DATE_FORMAT)


def get_logger(name: str) -> logging.Logger:
    """
    Factory function — call this at the top of any module that needs logging.

    Usage:
        from app.utils.logger import get_logger
        logger = get_logger(__name__)
        logger.info("User registered successfully")
        logger.warning("Failed login attempt for email: user@example.com")
        logger.error("Database connection failed")

    Args:
        name: Typically __name__ of the calling module.
              This makes log output show exactly which file logged each line.

    Returns:
        Configured logger instance with sensitive data scrubbing.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    env = os.environ.get("FLASK_ENV", "development")
    level = logging.DEBUG if env == "development" else logging.WARNING
    logger.setLevel(level)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(OrderOasisFormatter())

    console_handler.addFilter(SensitiveDataFilter())

    logger.addHandler(console_handler)

    logger.propagate = False

    return logger


audit_logger = get_logger("orderoasis.audit")


def log_audit_event(event: str, user_id: int = None, details: dict = None):
    """
    Log a security-relevant event in a consistent structured format.

    Args:
        event:   Short event name e.g. "user.login", "user.logout", "order.created"
        user_id: The user performing the action (None for unauthenticated events)
        details: Extra context dict — sensitive keys are auto-scrubbed

    Usage:
        log_audit_event("user.login", user_id=42, details={"ip": "192.168.1.1"})
        log_audit_event("user.failed_login", details={"email": "x@y.com", "ip": "..."})
    """
    message = f"AUDIT | event={event} | user_id={user_id} | details={details}"
    audit_logger.warning(message)
