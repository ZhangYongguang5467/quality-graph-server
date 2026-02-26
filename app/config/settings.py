from app.config.settings_app import AppSettings
from app.config.settings_database import DatabaseSettings


class Settings:
    """Aggregated settings from all sub-configurations."""

    def __init__(self) -> None:
        self.app = AppSettings()
        self.database = DatabaseSettings()


settings = Settings()
