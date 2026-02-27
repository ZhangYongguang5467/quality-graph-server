from contextlib import asynccontextmanager
from logging import config as logging_config
from logging import getLogger
import os
import platform

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Load logging configuration
logging_conf_path = os.path.join(os.path.dirname(__file__), "logging.conf")
logging_config.fileConfig(logging_conf_path)
logger = getLogger(__name__)

from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.projects import router as projects_router
from app.config.settings import settings
from app.database.database_setup import engine
from app.database.redis_setup import redis_pool
from app.exceptions import register_exception_handlers
from app.middleware.log_requests import log_requests


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Application startup and shutdown lifecycle."""
    logger.info("Starting up the application")
    logger.info(f"OS: {platform.platform()}, Python: {platform.python_version()}")
    logger.info(f"Environment: {settings.app.APP_ENV}")
    yield
    logger.info("Shutting down the application")
    await redis_pool.aclose()
    logger.info("Redis connection pool closed")
    await engine.dispose()
    logger.info("Database engine disposed")


app = FastAPI(
    title="Quality Graph API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging middleware
app.middleware("http")(log_requests("quality-graph"))

# Exception handlers
register_exception_handlers(app)

# Routers
app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
