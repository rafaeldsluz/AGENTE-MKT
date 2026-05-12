"""Serviço de notificações via Telegram."""
import structlog
import httpx
from config.settings import settings

logger = structlog.get_logger(__name__)


async def notify(message: str, parse_mode: str = "Markdown") -> bool:
    """Envia mensagem para o Telegram."""
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        logger.debug("telegram_not_configured")
        return False
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post(
                f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
                json={
                    "chat_id": settings.telegram_chat_id,
                    "text": message,
                    "parse_mode": parse_mode,
                },
            )
            r.raise_for_status()
            return True
    except Exception as e:
        logger.warning("telegram_send_error", error=str(e))
        return False
