"""Webhook callback API endpoints."""

from fastapi import APIRouter

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


# TODO: implement webhook receivers (GitLab, etc.)
