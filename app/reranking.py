from typing import List, Dict
from app import config
from app.auth import get_openai_client
from sentence_transformers import CrossEncoder # for semantic reranker
import json

def no_rerank(results: List[Dict]) -> List[Dict]:
    return results[:config.RERANKER_TOP_N]


def cross_encoder_rerank(query: str, results: List[Dict]) -> List[Dict]:   #it evaluates - query + doc TOGETHER

    model = CrossEncoder(config.CROSS_ENCODER_MODEL_NAME)

    pairs = [(query, r["content"]) for r in results]   #it pairs each query with the retrieved chunk
    scores = model.predict(pairs)                      # it gives semantic similarity score to each chunk

    reranked = []
    for r, s in zip(results, scores):
        r = dict(r)
        r["reranker_score"] = float(s)
        reranked.append(r)

    reranked.sort(key=lambda x: x["reranker_score"], reverse=True)
    return reranked[:config.RERANKER_TOP_N]


def llm_rerank(query: str, results: List[Dict]) -> List[Dict]:  #Instead of ML model → ask LLM: Which chunks are most relevant?
    client = get_openai_client()

    candidates = [f"[{i}] {r['content']}" for i, r in enumerate(results, 1)]

    prompt = f"""
Rank candidates for relevance.

Query:
{query}

Candidates:
{chr(10).join(candidates)}

Return JSON:
{{"ranking":[{{"index":1,"score":0.9}}]}}
"""

    response = client.chat.completions.create(
        model=config.CHAT_DEPLOYMENT,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )

    
    data = json.loads(response.choices[0].message.content)

    score_map = {r["index"]: r["score"] for r in data["ranking"]}

    updated = []
    for idx, r in enumerate(results, 1):
        r = dict(r)
        r["reranker_score"] = score_map.get(idx, 0)
        updated.append(r)

    updated.sort(key=lambda x: x["reranker_score"], reverse=True)
    return updated[:config.RERANKER_TOP_N]


def rerank_results(query: str, results: List[Dict]):
    method = config.RERANKER_METHOD.lower()

    if method == "cross_encoder":
        return cross_encoder_rerank(query, results)

    if method == "llm":
        return llm_rerank(query, results)

    return no_rerank(results)