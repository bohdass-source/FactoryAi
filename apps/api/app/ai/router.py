from typing import Literal
import re

from pydantic import BaseModel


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
    has_database = any(term in normalized for term in database_terms) or bool(re.search(r"\bm-\d+\b", normalized))
    has_documents = any(term in normalized for term in document_terms)
    has_concrete_operational_context = bool(re.search(r"\bm-\d+\b", normalized)) or any(term in normalized for term in ("history", "ticket", "how many", "which machine", "machine status"))
    if has_documents and has_concrete_operational_context:
        return RouteDecision(route="HYBRID", reasoning="The question combines operational records and technical documentation.", selected_tools=_select_tools(normalized))
    if has_documents:
        return RouteDecision(route="RAG", reasoning="The question is best answered from technical documentation.")
    if has_database:
        return RouteDecision(route="DATABASE", reasoning="The question asks about structured operational records.", selected_tools=_select_tools(normalized))
    if has_documents:
        return RouteDecision(route="RAG", reasoning="The question is best answered from technical documentation.")
    return RouteDecision(route="FALLBACK", reasoning="The question is outside the supported structured-data and documentation routes.")


def _select_tools(question: str) -> list[str]:
    if "critical" in question and "ticket" in question:
        return ["get_critical_tickets"]
    if "repeated" in question or ("motor" in question and "failure" in question):
        return ["get_repeated_failures"]
    return ["list_machine_failures"] if re.search(r"\bm-\d+\b", question) else ["get_failure_statistics"]
