from app.retrieval import hybrid_search
from app.reranking import rerank_results

if __name__ == "__main__":
    query = "What is machine learning?"
    results = hybrid_search(query)
    reranked = rerank_results(query, results)
    print(f"Initial results: {len(results)}")
    print(f"Reranked results: {len(reranked)}")
    if reranked:
        print(reranked[0]["content"][:300])