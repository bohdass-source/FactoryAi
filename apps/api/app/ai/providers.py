import ast
import hashlib
import json
import math
import re
from collections import Counter
from collections.abc import Awaitable, Callable
from typing import Protocol

import httpx

from app.core.config import get_settings

EMBEDDING_DIMENSION = 1536
_TOKEN_PATTERN = re.compile(r"[a-z0-9-]+")
_SENTENCE_PATTERN = re.compile(r"(?<=[.!?])\s+")


class AIProvider(Protocol):
    name: str

    async def complete(self, prompt: str) -> str: ...

    async def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


def _tokens(value: str) -> list[str]:
    return _TOKEN_PATTERN.findall(value.lower())


class ExternalProvider:
    name = "external"

    async def complete(self, prompt: str) -> str:
        settings = get_settings()
        if not settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY is not configured")
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={"model": settings.llm_model, "messages": [{"role": "user", "content": prompt}], "temperature": 0},
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        settings = get_settings()
        if not settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY is required for embeddings")
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{settings.llm_base_url.rstrip('/')}/embeddings",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={"model": settings.embedding_model, "input": texts},
            )
            response.raise_for_status()
            rows = sorted(response.json()["data"], key=lambda row: row["index"])
            return [row["embedding"] for row in rows]


class DemoProvider:
    name = "factoryai-demo"

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def _embed(self, text: str) -> list[float]:
        values = [0.0] * EMBEDDING_DIMENSION
        for token, count in Counter(_tokens(text)).items():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % EMBEDDING_DIMENSION
            values[index] += count
        norm = math.sqrt(sum(value * value for value in values))
        return [value / norm for value in values] if norm else values

    async def complete(self, prompt: str) -> str:
        if prompt.startswith("Generate a structured advisory maintenance recommendation"):
            return self._maintenance_agent_response(prompt)
        question = self._question(prompt)
        database = self._database_evidence(prompt)
        document = self._document_evidence(prompt, question)
        parts: list[str] = []
        if database:
            parts.append(f"Database evidence: {database}")
        if document:
            parts.append(f"Documentation guidance: {document}")
        if not parts:
            return "I could not find sufficient evidence in the available data or documents."
        return "\n\n".join(parts)

    def _question(self, prompt: str) -> str:
        marker = "Question:"
        return prompt.rsplit(marker, 1)[-1].strip() if marker in prompt else ""

    def _database_evidence(self, prompt: str) -> str:
        match = re.search(r"DATABASE EVIDENCE: (.+?)(?:\n\nQuestion:|$)", prompt, re.DOTALL)
        if not match:
            return ""
        try:
            evidence = ast.literal_eval(match.group(1).strip())
        except (SyntaxError, ValueError):
            return ""
        rows = evidence.get("data", []) if isinstance(evidence, dict) else []
        if not rows:
            return "No matching operational records were found."
        statements = []
        for row in rows[:3]:
            code = row.get("machine_code")
            occurrences = row.get("occurrences", row.get("total_failures"))
            failure_type = row.get("failure_type", "failures")
            if code and isinstance(occurrences, int):
                statements.append(f"{code} has {occurrences} recorded {failure_type} occurrences")
        return "; ".join(statements) + "." if statements else "Matching operational records were returned."

    def _document_evidence(self, prompt: str, question: str) -> str:
        matches = re.findall(r"DOCUMENT EVIDENCE: (.*?)(?=\n\n(?:DOCUMENT EVIDENCE|DATABASE EVIDENCE|Question:)|$)", prompt, re.DOTALL)
        if not matches:
            return ""
        terms = set(_tokens(question))
        candidates = []
        for text in matches:
            for sentence in _SENTENCE_PATTERN.split(text.strip()):
                score = len(terms.intersection(_tokens(sentence)))
                if score:
                    candidates.append((score, sentence.strip()))
        if not candidates:
            candidates = [(0, sentence.strip()) for text in matches for sentence in _SENTENCE_PATTERN.split(text.strip()) if sentence.strip()]
        selected = [sentence for _, sentence in sorted(candidates, key=lambda item: item[0], reverse=True)[:2] if sentence]
        return " ".join(selected)

    def _maintenance_agent_response(self, prompt: str) -> str:
        document = self._document_evidence(prompt, "maintenance inspection")
        return json.dumps({
            "summary": "Recommendation generated from the available read-only evidence.",
            "possible_causes": [document] if document else [],
            "evidence": [],
            "recommended_actions": [document] if document else ["Collect additional operating measurements before deciding on repair."],
            "priority": "medium",
            "sources": [],
        })


def get_ai_provider() -> AIProvider:
    provider = get_settings().ai_provider
    if provider == "demo":
        return DemoProvider()
    return ExternalProvider()


def provider_name() -> str:
    return get_ai_provider().name
