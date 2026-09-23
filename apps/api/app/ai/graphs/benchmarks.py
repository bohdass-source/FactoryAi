from app.ai.router import classify_question

BENCHMARKS = [
    ("Which machines have repeated motor failures?", "DATABASE"),
    ("How many critical maintenance tickets are currently open?", "DATABASE"),
    ("What failures has M-102 had in the last 90 days?", "DATABASE"),
    ("What does the manual recommend for bearing replacement?", "RAG"),
    ("What safety procedure is described for hydraulic maintenance?", "RAG"),
    ("What does the documentation say about overheating inspection?", "RAG"),
    ("M-102 has repeated overheating failures. What should we inspect first?", "HYBRID"),
    ("Based on M-102 history and its manual, what is the likely inspection priority?", "HYBRID"),
    ("This compressor has repeated pressure failures. What does its history show and what does the documentation recommend?", "HYBRID"),
    ("Hello, what can you help me with?", "FALLBACK"),
]


def benchmark_results() -> list[dict[str, str | bool]]:
    return [{"question": question, "expected": expected, "actual": classify_question(question).route, "passed": classify_question(question).route == expected} for question, expected in BENCHMARKS]


if __name__ == "__main__":
    for result in benchmark_results():
        print(f"{result['passed']} | {result['expected']} | {result['actual']} | {result['question']}")
