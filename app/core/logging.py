import logging

from app.core.config import get_settings

SENSITIVE_KEYS = {
    "access_key",
    "secret_key",
    "authorization",
    "coupang_access_key",
    "coupang_secret_key",
    "COUPANG_ACCESS_KEY",
    "COUPANG_SECRET_KEY",
    "openai_api_key",
    "OPENAI_API_KEY",
    "database_url",
    "DATABASE_URL",
}


def redact_secrets(value):
    if isinstance(value, dict):
        return {
            key: "***REDACTED***" if key in SENSITIVE_KEYS else redact_secrets(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    return value


def configure_logging() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

