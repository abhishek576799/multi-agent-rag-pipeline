from app.tools.policy_tool import policy_check_tool
from app.evaluation import evaluate_groundedness, evaluate_relevance, evaluate_coherence


def run_validator_agent(query: str, answer: str, retrieved_chunks):
    policy = policy_check_tool(answer)
    retrieved_chunks = retrieved_chunks[:5]
    return {
        "policy": policy,
        "groundedness": evaluate_groundedness(answer, retrieved_chunks),
        "relevance": evaluate_relevance(answer, query),
        "coherence": evaluate_coherence(answer),
    }