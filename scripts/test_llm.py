from app.agents.synthesizer_agent import run_synthesizer_agent

if __name__ == "__main__":
    print("Testing chat pipeline...")
    response = run_synthesizer_agent(
        "Explain RAG in one sentence",
        retrieved_chunks=[],
        tool_outputs={}
    )
    print(response)