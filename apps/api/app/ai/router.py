import re
from typing import Literal

from pydantic import BaseModel

_MACHINE_CODE = re.compile(r"\bm-\d+\b", re.IGNORECASE)


def extract_machine_code(question: str) -> str | None:
    """Return the first standalone machine code in its database form."""
    match = _MACHINE_CODE.search(question)
    return match.group().upper() if match else None


class RouteDecision(BaseModel):
    route: Literal["RAG", "DATABASE", "HYBRID", "FALLBACK"]
    reasoning: str
    selected_tools: list[str] = []


def classify_question(question: str) -> RouteDecision:
    normalized = question.lower()
    if normalized.strip() in {"hello", "hi", "hey", "thanks", "thank you"}:
        return RouteDecision(route="FALLBACK", reasoning="The message is a greeting or conversational fallback.")
    database_terms = ("machine", "machines", "failure", "failures", "ticket", "tickets", "how many", "which", "history", "repeated")
    document_terms = ("manual", "document", "documentation", "recommend", "procedure", "inspect", "maintenance guide")
    has_machine = extract_machine_code(question) is not None
    has_database = has_machine or any(term in normalized for term in database_terms)
    has_documents = any(term in normalized for term in document_terms)
    has_concrete_operational_context = has_machine or any(
        term in normalized
        for term in ("history", "ticket", "how many", "which machine", "machine status")
    )
    if has_documents and has_concrete_operational_context:
        return RouteDecision(
            route="HYBRID",
            reasoning="The question combines operational records and technical documentation.",
            selected_tools=_select_tools(normalized, has_machine=has_machine),
        )
    if has_documents:
        return RouteDecision(route="RAG", reasoning="The question is best answered from technical documentation.")
    if has_database:
        return RouteDecision(
            route="DATABASE",
            reasoning="The question asks about structured operational records.",
            selected_tools=_select_tools(normalized, has_machine=has_machine),
        )
    return RouteDecision(route="FALLBACK", reasoning="The question is outside the supported structured-data and documentation routes.")


def _select_tools(question: str, *, has_machine: bool) -> list[str]:
    if "critical" in question and "ticket" in question:
        return ["get_critical_tickets"]
    if "repeated" in question or ("motor" in question and "failure" in question):
        return ["get_repeated_failures"]
    return ["list_machine_failures"] if has_machine else ["get_failure_statistics"]
