from app.tools.search_tool import search_tool
from app.governance import enforce_context_limits


def run_retrieval_agent(query: str):
    results = search_tool(query)
    print(f"[Retrieval] Retrieved {len(results)} chunks")
    return enforce_context_limits(results)