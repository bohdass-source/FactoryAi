import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


async def emit_event(event: str, payload: dict[str, Any]) -> None:
    settings = get_settings()
    url = settings.n8n_webhook_url
    if not url:
        return
    try:
        async with httpx.AsyncClient(timeout=settings.n8n_webhook_timeout_seconds) as client:
            response = await client.post(url, json={"event": event, **payload})
            if response.is_error:
                logger.warning("Optional automation webhook returned HTTP %s for %s", response.status_code, event)
    except (httpx.HTTPError, ValueError):
        logger.warning("Optional automation webhook unavailable for %s", event, exc_info=True)
