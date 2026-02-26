from app.config.settings import settings


def get_database_url() -> str:
    """Return the async database URL from settings."""
    return settings.database.async_url


def is_debug() -> bool:
    """Return whether the app is in debug mode."""
    return settings.app.DEBUG
