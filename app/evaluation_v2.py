import math
import re
from typing import List, Dict, Optional, Any
from collections import Counter
from app import config
from app.auth import get_openai_client


def _tokenize(text: str) -> List[str]:
    return re.findall(r"\b\w+\b", (text or "").lower())


def _safe_divide(a: float, b: float) -> float:
    return a / b if b else 0.0


def token_f1(prediction: str, reference: str) -> float:
    pred_tokens = _tokenize(prediction)
    ref_tokens = _tokenize(reference)

    pred_counts = Counter(pred_tokens)
    ref_counts = Counter(ref_tokens)

    overlap = sum((pred_counts & ref_counts).values())
    if overlap == 0:
        return 0.0

    precision = overlap / max(len(pred_tokens), 1)
    recall = overlap / max(len(ref_tokens), 1)
    return 2 * precision * recall / max((precision + recall), 1e-9)


def sentence_support_ratio(answer: str, retrieved_chunks: List[Dict]) -> float:
    """
    Recommended custom groundedness heuristic:
    measures how many answer sentences have lexical overlap with retrieved context.
    """
    if not answer or not retrieved_chunks:
        return 0.0

    context = " ".join(c.get("content", "") for c in retrieved_chunks)
    context_tokens = set(_tokenize(context))

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer) if s.strip()]
    if not sentences:
        return 0.0

    supported = 0
    for s in sentences:
        s_tokens = set(_tokenize(s))
        if not s_tokens:
            continue
        overlap = len(s_tokens.intersection(context_tokens)) / max(len(s_tokens), 1)
        if overlap >= 0.30:
            supported += 1

    return supported / len(sentences)


def unsupported_claim_ratio(answer: str, retrieved_chunks: List[Dict]) -> float:
    return 1.0 - sentence_support_ratio(answer, retrieved_chunks)


def evaluate_groundedness(answer: str, retrieved_chunks: List[Dict]) -> float:
    return round(sentence_support_ratio(answer, retrieved_chunks), 4)


def evaluate_relevance(answer: str, query: str, ground_truth: Optional[str] = None) -> float:
    """
    If ground_truth is provided, use token-level F1.
    Otherwise use lexical overlap between query and answer as a lightweight proxy.
    """
    if not answer or not query:
        return 0.0

    if ground_truth:
        return round(token_f1(answer, ground_truth), 4)

    query_tokens = set(_tokenize(query))
    answer_tokens = set(_tokenize(answer))
    return round(_safe_divide(len(query_tokens.intersection(answer_tokens)), len(query_tokens)), 4)


def evaluate_coherence(answer: str) -> float:
    """
    Recommended lightweight heuristic:
    coherent answers should have non-trivial sentence structure and not be too repetitive.
    """
    if not answer:
        return 0.0

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer) if s.strip()]
    tokens = _tokenize(answer)
    unique_ratio = _safe_divide(len(set(tokens)), len(tokens))

    if len(sentences) == 0:
        return 0.0

    score = 0.0
    if len(sentences) >= 1:
        score += 0.4
    if unique_ratio >= 0.35:
        score += 0.3
    if len(tokens) >= 8:
        score += 0.3

    return round(min(score, 1.0), 4)


def evaluate_fluency(answer: str) -> float:
    """
    Lightweight fluency proxy. Use LLM-judge if EVAL_MODE is llm/hybrid.
    """
    if not answer:
        return 0.0
    tokens = _tokenize(answer)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer) if s.strip()]
    avg_len = _safe_divide(len(tokens), len(sentences))
    return round(1.0 if 5 <= avg_len <= 35 else 0.6, 4)


def evaluate_response_completeness(answer: str, ground_truth: Optional[str] = None) -> float:
    if not answer:
        return 0.0
    if not ground_truth:
        return 0.5
    return round(token_f1(answer, ground_truth), 4)


def precision_at_k(retrieved_ids: List[str], expected_ids: List[str]) -> float:
    hits = [rid for rid in retrieved_ids if rid in expected_ids]
    return _safe_divide(len(hits), len(retrieved_ids))


def recall_at_k(retrieved_ids: List[str], expected_ids: List[str]) -> float:
    hits = [rid for rid in retrieved_ids if rid in expected_ids]
    return _safe_divide(len(hits), len(expected_ids))


def mrr(retrieved_ids: List[str], expected_ids: List[str]) -> float:
    for idx, rid in enumerate(retrieved_ids, start=1):
        if rid in expected_ids:
            return round(1.0 / idx, 4)
    return 0.0


def ndcg_at_k(retrieved_ids: List[str], relevance_map: Dict[str, float]) -> float:
    dcg = 0.0
    for i, rid in enumerate(retrieved_ids, start=1):
        rel = relevance_map.get(rid, 0.0)
        dcg += (2**rel - 1) / math.log2(i + 1)

    ideal_rels = sorted(relevance_map.values(), reverse=True)
    idcg = 0.0
    for i, rel in enumerate(ideal_rels[:len(retrieved_ids)], start=1):
        idcg += (2**rel - 1) / math.log2(i + 1)

    return round(_safe_divide(dcg, idcg), 4)


def holes(retrieved_ids: List[str], expected_ids: List[str]) -> float:
    """
    Recommended retrieval-gap metric:
    proportion of ground-truth docs not retrieved.
    """
    missing = [eid for eid in expected_ids if eid not in retrieved_ids]
    return round(_safe_divide(len(missing), len(expected_ids)), 4)


def max_relevance(retrieved_ids: List[str], relevance_map: Dict[str, float]) -> float:
    vals = [relevance_map.get(rid, 0.0) for rid in retrieved_ids]
    return round(max(vals) if vals else 0.0, 4)


def compute_retrieval_metrics(
    retrieved_chunks: List[Dict],
    expected_ids: Optional[List[str]] = None,
    relevance_map: Optional[Dict[str, float]] = None,
) -> Dict[str, float]:
    retrieved_ids = [r["id"] for r in retrieved_chunks if "id" in r]

    metrics = {
        "retrieved_count": float(len(retrieved_chunks)),
    }

    if expected_ids:
        metrics["precision_at_k"] = round(precision_at_k(retrieved_ids, expected_ids), 4)
        metrics["recall_at_k"] = round(recall_at_k(retrieved_ids, expected_ids), 4)
        metrics["mrr"] = round(mrr(retrieved_ids, expected_ids), 4)
        metrics["holes"] = round(holes(retrieved_ids, expected_ids), 4)

    if relevance_map:
        metrics["ndcg"] = round(ndcg_at_k(retrieved_ids, relevance_map), 4)
        metrics["max_relevance"] = round(max_relevance(retrieved_ids, relevance_map), 4)

    return metrics


def compute_agent_metrics(telemetry: Dict, validation: Dict) -> Dict[str, float]:
    return {
        "latency_seconds": float(telemetry.get("latency_seconds", 0.0)),
        "tool_calls": float(telemetry.get("tool_calls", 0)),
        "validator_pass": 1.0 if validation.get("policy", {}).get("policy_ok", False) else 0.0,
        "retrieval_empty": 1.0 if telemetry.get("retrieved_docs", 0) == 0 else 0.0,
        "redaction_applied": 1.0 if telemetry.get("redaction_applied", False) else 0.0,
        # Recommended placeholders if you later label these
        "tool_call_accuracy": float(telemetry.get("tool_call_accuracy", 0.0)),
        "task_completion": float(telemetry.get("task_completion", 0.0)),
    }


def llm_judge_metrics(
    query: str,
    answer: str,
    retrieved_chunks: List[Dict],
    ground_truth: Optional[str] = None,
) -> Dict[str, float]:
    """
    Recommended LLM-as-judge layer.
    This is custom application logic, not a direct Foundry built-in evaluator call.
    """
    if config.EVAL_MODE not in {"llm", "hybrid"}:
        return {}

    client = get_openai_client()
    context = "\n\n".join(c.get("content", "") for c in retrieved_chunks[:6])

    prompt = f"""
You are an enterprise AI evaluator.

Score each dimension from 0.0 to 1.0 and return JSON only:
{{
  "groundedness": 0.0,
  "relevance": 0.0,
  "coherence": 0.0,
  "fluency": 0.0,
  "response_completeness": 0.0
}}

Query:
{query}

Retrieved context:
{context}

Answer:
{answer}

Ground truth (if any):
{ground_truth or ""}
"""

    response = client.chat.completions.create(
        model=config.CHAT_DEPLOYMENT,
        messages=[
            {"role": "system", "content": "You are a strict evaluator. Return JSON only."},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    import json
    try:
        return json.loads(response.choices[0].message.content)
    except Exception:
        return {}


def evaluate_full_run(
    query: str,
    answer: str,
    retrieved_chunks: List[Dict],
    telemetry: Dict,
    validation: Dict,
    expected_ids: Optional[List[str]] = None,
    relevance_map: Optional[Dict[str, float]] = None,
    ground_truth: Optional[str] = None,
) -> Dict[str, Any]:
    heuristic_answer_metrics = {
        "groundedness": evaluate_groundedness(answer, retrieved_chunks),
        "relevance": evaluate_relevance(answer, query, ground_truth=ground_truth),
        "coherence": evaluate_coherence(answer),
        "fluency": evaluate_fluency(answer),
        "response_completeness": evaluate_response_completeness(answer, ground_truth=ground_truth),
        "unsupported_claim_ratio": unsupported_claim_ratio(answer, retrieved_chunks),
    }

    llm_metrics = llm_judge_metrics(
        query=query,
        answer=answer,
        retrieved_chunks=retrieved_chunks,
        ground_truth=ground_truth,
    )

    # Hybrid mode: prefer LLM judge when available, otherwise keep heuristic
    answer_metrics = dict(heuristic_answer_metrics)
    if config.EVAL_MODE in {"llm", "hybrid"} and llm_metrics:
        answer_metrics.update({
            "groundedness_llm": llm_metrics.get("groundedness"),
            "relevance_llm": llm_metrics.get("relevance"),
            "coherence_llm": llm_metrics.get("coherence"),
            "fluency_llm": llm_metrics.get("fluency"),
            "response_completeness_llm": llm_metrics.get("response_completeness"),
        })

    return {
        "answer_metrics": answer_metrics,
        "retrieval_metrics": compute_retrieval_metrics(
            retrieved_chunks,
            expected_ids=expected_ids,
            relevance_map=relevance_map,
        ),
        "agent_metrics": compute_agent_metrics(telemetry, validation),
    }