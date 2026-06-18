from app.telemetry import trace_block


def route_query(query: str) -> str:
    with trace_block("router_agent", {"query": query}):
        q = query.lower()

        if "latest" in q or "today" in q or "current" in q:
            return "tool_heavy"

        if len(query.split()) > 12:
            return "retrieval_heavy"

        return "simple_rag"