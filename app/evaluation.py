from typing import List, Dict


def evaluate_groundedness(answer: str, retrieved_chunks: List[Dict]) -> float:
    if not answer or not retrieved_chunks:
        return 0.0
    return 1.0


def evaluate_relevance(answer: str, query: str) -> float:
    if not answer or not query:
        return 0.0
    return 1.0


def evaluate_coherence(answer: str) -> float:
    if not answer:
        return 0.0
    return 1.0


def compute_retrieval_metrics(retrieved_chunks: List[Dict], expected_ids: List[str] | None = None) -> Dict[str, float]:
    metrics = {
        "retrieved_count": float(len(retrieved_chunks)),
    }

    if expected_ids:
        retrieved_ids = [r["id"] for r in retrieved_chunks]
        hits = [rid for rid in retrieved_ids if rid in expected_ids]

        precision_at_k = len(hits) / len(retrieved_ids) if retrieved_ids else 0.0
        recall_at_k = len(hits) / len(expected_ids) if expected_ids else 0.0

        metrics["precision_at_k"] = precision_at_k
        metrics["recall_at_k"] = recall_at_k

    return metrics


def compute_agent_metrics(telemetry: Dict, validation: Dict) -> Dict[str, float]:
    return {
        "latency_seconds": telemetry.get("latency_seconds", 0.0),
        "tool_calls": float(telemetry.get("tool_calls", 0)),
        "validator_pass": 1.0 if validation.get("policy", {}).get("policy_ok", False) else 0.0,
    }


def evaluate_full_run(
    query: str,
    answer: str,
    retrieved_chunks: List[Dict],
    telemetry: Dict,
    validation: Dict,
    expected_ids: List[str] | None = None
) -> Dict:
    return {
        "answer_metrics": {
            "groundedness": evaluate_groundedness(answer, retrieved_chunks),
            "relevance": evaluate_relevance(answer, query),
            "coherence": evaluate_coherence(answer),
        },
        "retrieval_metrics": compute_retrieval_metrics(retrieved_chunks, expected_ids=expected_ids),
        "agent_metrics": compute_agent_metrics(telemetry, validation),
    }