from app.ai.providers import get_ai_provider


async def complete(prompt: str) -> str:
    return await get_ai_provider().complete(prompt)
