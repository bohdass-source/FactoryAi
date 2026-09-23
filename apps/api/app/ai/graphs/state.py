from typing import Literal, TypedDict


class AgentState(TypedDict, total=False):
    question: str
    history: list[dict]
    route: Literal["RAG", "DATABASE", "HYBRID", "FALLBACK"]
    route_reasoning: str
    selected_tools: list[str]
    rag_chunks: list[dict]
    db_results: dict
    evidence: list[dict]
    answer: str
    sources: list[dict]
    tools_used: list[str]
    error: str
