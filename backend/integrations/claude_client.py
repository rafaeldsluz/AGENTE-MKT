"""Cliente Claude AI — backbone de inteligência de todos os agentes."""
import time
import structlog
import anthropic
from config.settings import settings

logger = structlog.get_logger(__name__)

_client: anthropic.AsyncAnthropic | None = None


def get_claude_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


async def ask_claude(
    system_prompt: str,
    user_message: str,
    max_tokens: int = 4096,
    temperature: float = 0.3,
    model: str | None = None,
) -> tuple[str, int]:
    """
    Envia uma pergunta ao Claude e retorna (resposta, tokens_usados).
    Inclui prompt caching para reduzir custos em prompts de sistema grandes.
    """
    client = get_claude_client()
    used_model = model or settings.claude_model

    start = time.monotonic()
    response = await client.messages.create(
        model=used_model,
        max_tokens=max_tokens,
        system=[
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},  # prompt caching
            }
        ],
        messages=[{"role": "user", "content": user_message}],
    )

    elapsed_ms = (time.monotonic() - start) * 1000
    tokens = response.usage.input_tokens + response.usage.output_tokens
    text = response.content[0].text

    logger.debug(
        "claude_response",
        model=used_model,
        tokens=tokens,
        elapsed_ms=round(elapsed_ms, 1),
    )
    return text, tokens


async def ask_claude_json(
    system_prompt: str,
    user_message: str,
    max_tokens: int = 4096,
) -> tuple[dict, int]:
    """Solicita resposta JSON estruturada do Claude."""
    import json, re

    full_system = system_prompt + "\n\nIMPORTANTE: Responda APENAS com JSON válido, sem texto adicional."
    text, tokens = await ask_claude(full_system, user_message, max_tokens)

    # Extrai o bloco JSON mesmo que venha dentro de markdown
    match = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    json_str = match.group(1) if match else text.strip()

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError:
        logger.error("claude_json_parse_error", raw=json_str[:200])
        data = {}

    return data, tokens
