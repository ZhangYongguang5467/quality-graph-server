from app.config.settings_app import AppSettings
from app.config.settings_auth import AuthSettings
from app.config.settings_database import DatabaseSettings
from app.config.settings_redis import RedisSettings


class Settings:
    """Aggregated settings from all sub-configurations."""

    def __init__(self) -> None:
        self.app = AppSettings()
        self.auth = AuthSettings()
        self.database = DatabaseSettings()
        self.redis = RedisSettings()


settings = Settings()
