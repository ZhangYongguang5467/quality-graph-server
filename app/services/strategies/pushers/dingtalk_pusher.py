"""DingTalk notification pusher."""

from typing import Any

from app.services.strategies.pushers.abstract_pusher import BasePusher


class DingTalkPusher(BasePusher):
    """Pushes notifications via DingTalk webhook."""

    async def push(self, project_id: str, data: dict[str, Any]) -> bool:
        raise NotImplementedError
