from typing_extensions import Never
from agent_framework import WorkflowBuilder, Executor, WorkflowContext, handler
from agent_framework.foundry import FoundryChatClient

from app import config
from app.auth import get_credential
from app.tools.search_tool import search_tool
from app.tools.web_tool import web_search_tool
from app.tools.policy_tool import policy_check_tool
from app.evaluation import evaluate_full_run


# ============================================================
# Foundry-backed chat client for MAF agents
# ============================================================
def build_foundry_chat_client():
    return FoundryChatClient(
        project_endpoint=config.FOUNDRY_PROJECT_ENDPOINT,
        model=config.CHAT_DEPLOYMENT,
        credential=get_credential(),
    )


# ============================================================
# LLM-backed agents
# ============================================================
foundry_client = build_foundry_chat_client()

router_agent = foundry_client.as_agent(
    name="RouterAgent",
    instructions=(
        "Classify the incoming user query into exactly one of these labels: "
        "simple_rag, retrieval_heavy, tool_heavy. "
        "Return only the label."
    ),
)

synthesizer_agent = foundry_client.as_agent(
    name="SynthesizerAgent",
    instructions=(
        "You are an enterprise multi-agent RAG answer synthesizer. "
        "Use only provided retrieval context and tool outputs. "
        "If information is missing, say so explicitly. "
        "Cite source/page when available."
    ),
)

validator_agent = foundry_client.as_agent(
    name="ValidatorAgent",
    instructions=(
        "Validate whether the answer is grounded, relevant, coherent, "
        "and compliant with policy. Summarise validation."
    ),
)


# ============================================================
# Workflow executors
# ============================================================
class RouterExecutor(Executor):
    @handler
    async def process(self, query: str, ctx: WorkflowContext[str]) -> None:
        result = await router_agent.run(query)
        route = str(result).strip()
        await ctx.send_message(f"{query}|||{route}")


class RetrievalExecutor(Executor):
    @handler
    async def process(self, payload: str, ctx: WorkflowContext[str]) -> None:
        query, route = payload.split("|||", 1)

        # Only do retrieval for supported routes
        if route in {"simple_rag", "retrieval_heavy", "tool_heavy"}:
            results = search_tool(query)
        else:
            results = []

        await ctx.send_message(f"{query}|||{route}|||{results}")


class ToolExecutor(Executor):
    @handler
    async def process(self, payload: str, ctx: WorkflowContext[str]) -> None:
        query, route, results = payload.split("|||", 2)

        tool_output = {}
        if route == "tool_heavy":
            tool_output = web_search_tool(query)

        await ctx.send_message(f"{query}|||{route}|||{results}|||{tool_output}")


class SynthesizerExecutor(Executor):
    @handler
    async def process(self, payload: str, ctx: WorkflowContext[str]) -> None:
        query, route, results, tool_output = payload.split("|||", 3)

        prompt = f"""
Question:
{query}

Retrieved context:
{results}

Tool outputs:
{tool_output}

Answer:
"""
        answer = await synthesizer_agent.run(prompt)
        await ctx.send_message(f"{query}|||{results}|||{tool_output}|||{answer}")


class ValidatorExecutor(Executor):
    @handler
    async def process(self, payload: str, ctx: WorkflowContext[Never, str]) -> None:
        query, results, tool_output, answer = payload.split("|||", 3)

        policy = policy_check_tool(answer)

        validation_prompt = f"""
Question:
{query}

Answer:
{answer}

Retrieved context:
{results}

Policy result:
{policy}

Return validation summary.
"""
        validation_summary = await validator_agent.run(validation_prompt)

        telemetry = {
            "route": "maf_graph_workflow",
            "tool_calls": 1 if "web_search" in tool_output else 0,
            "latency_seconds": 0.0,  # fill outside if needed
        }

        evaluation = evaluate_full_run(
            query=query,
            answer=answer,
            retrieved_chunks=[],
            telemetry=telemetry,
            validation={"policy": policy, "summary": str(validation_summary)},
        )

        final_output = {
            "answer": str(answer),
            "validation_summary": str(validation_summary),
            "policy": policy,
            "evaluation": evaluation,
            "tool_output": tool_output,
        }

        await ctx.yield_output(str(final_output))


# ============================================================
# Build the graph workflow
# ============================================================
def build_multi_agent_workflow():
    workflow = (
        WorkflowBuilder(name="MultiAgentRAGWorkflow", description="Graph-based multi-agent RAG workflow")
        .register_executor(lambda: RouterExecutor(id="router"), name="Router")
        .register_executor(lambda: RetrievalExecutor(id="retrieval"), name="Retrieval")
        .register_executor(lambda: ToolExecutor(id="tool"), name="Tool")
        .register_executor(lambda: SynthesizerExecutor(id="synth"), name="Synthesizer")
        .register_executor(lambda: ValidatorExecutor(id="validator"), name="Validator")
        .add_edge("Router", "Retrieval")
        .add_edge("Retrieval", "Tool")
        .add_edge("Tool", "Synthesizer")
        .add_edge("Synthesizer", "Validator")
        .set_start_executor("Router")
        .build()
    )

    return workflow
