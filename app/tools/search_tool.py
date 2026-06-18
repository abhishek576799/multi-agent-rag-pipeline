from app.retrieval import hybrid_search
from app.reranking import rerank_results


def search_tool(query: str):
    initial_results = hybrid_search(query)
    reranked = rerank_results(query, initial_results)
    return reranked