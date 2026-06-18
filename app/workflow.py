import time
from app.agents.router_agent import route_query
from app.agents.retrieval_agent import run_retrieval_agent
from app.agents.tool_agent import run_tool_agent
from app.agents.validator_agent import run_validator_agent
from app.agents.synthesizer_agent import run_synthesizer_agent
from app.evaluation import evaluate_full_run
from app.governance import  redact_context, redact_pii


def run_multi_agent_workflow(query: str):
    start = time.perf_counter()

    route = route_query(query)
    retrieved_chunks = []
    tool_outputs = {}
    used_tools = []

    if route in {"simple_rag", "retrieval_heavy", "tool_heavy"}:
        retrieved_chunks = run_retrieval_agent(query)
        used_tools.append("search")

    if route == "tool_heavy":
        tool_outputs = run_tool_agent(query)
        used_tools.append("web_search")

    if not retrieved_chunks:
        answer = "No relevant data found in documents."
    else:
        retrieved_chunks_for_context = redact_context(retrieved_chunks)
        answer = run_synthesizer_agent(query, retrieved_chunks_for_context, tool_outputs)
   
    # answer = run_synthesizer_agent(query, retrieved_chunks, tool_outputs)
    redacted = redact_pii(answer)
    answer = redacted["text"]
    validation = run_validator_agent(query, answer, retrieved_chunks)

    telemetry = {
        "route": route,
        "tool_calls": len(used_tools),
        "retrieved_count": len(retrieved_chunks),
        "latency_seconds": round(time.perf_counter() - start, 4),
        "redaction_applied": redacted["redaction_applied"]
    }

    evaluation = evaluate_full_run(
        query=query,
        answer=answer,
        retrieved_chunks=retrieved_chunks,
        telemetry=telemetry,
        validation=validation,
    )

    citations = [
        {
            "source": c.get("source"),
            "page_number": c.get("page_number"),
            "chunk_id": c.get("chunk_id"),
            "section_title": c.get("section_title"),
        }
        for c in retrieved_chunks
    ]

    return {
        "answer": answer,
        "citations": citations,
        "used_tools": used_tools,
        "validation": validation,
        "telemetry": telemetry,
        "evaluation": evaluation,
    }