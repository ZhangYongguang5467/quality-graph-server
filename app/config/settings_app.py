from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    """Application-level settings."""

    APP_NAME: str = "quality-graph"
    APP_ENV: str = "development"
    DEBUG: bool = True
    APP_PORT: int = 8000
    UVICORN_WORKERS: int = 1
    LOG_LEVEL: str = "INFO"

    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    GITLAB_URL: str = ""
    GITLAB_TOKEN: str = ""
    SONARQUBE_URL: str = ""
    SONARQUBE_TOKEN: str = ""
    ZENTAO_URL: str = ""
    ZENTAO_TOKEN: str = ""
    CONFLUENCE_URL: str = ""
    CONFLUENCE_TOKEN: str = ""
    DINGTALK_WEBHOOK_URL: str = ""
    DINGTALK_SECRET: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}
