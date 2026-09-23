import pytest

from app.core.config import DEFAULT_JWT_SECRET, Settings


def test_production_rejects_default_or_short_jwt_secret() -> None:
    with pytest.raises(ValueError, match="explicit JWT_SECRET"):
        Settings(environment="production", ai_provider="external", jwt_secret=DEFAULT_JWT_SECRET, cors_origins="https://factoryai.example")
    with pytest.raises(ValueError, match="explicit JWT_SECRET"):
        Settings(environment="production", ai_provider="external", jwt_secret="too-short", cors_origins="https://factoryai.example")


def test_production_requires_explicit_cors_origin() -> None:
    with pytest.raises(ValueError, match="explicit CORS_ORIGINS"):
        Settings(environment="production", ai_provider="external", jwt_secret="x" * 32, cors_origins="*")
    Settings(environment="production", ai_provider="external", jwt_secret="x" * 32, cors_origins="https://factoryai.example")