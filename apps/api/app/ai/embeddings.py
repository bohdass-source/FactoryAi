from app.ai.providers import get_ai_provider


async def embed_texts(texts: list[str]) -> list[list[float]]:
    return await get_ai_provider().embed_texts(texts)
