from app.auth import get_openai_client
from app import config
import json
# tool_outputs = json.dumps(tool_outputs, indent=2)


SYSTEM_PROMPT = """
You are an enterprise multi-agent RAG assistant.
Use only the provided context and tool outputs.
If information is missing, explicitly say so.
Cite sources wherever possible.
"""


def build_context(chunks):
    blocks = []
    for r in chunks:
        blocks.append(
            f"[Source: {r.get('source')} | Page: {r.get('page_number')} | Section: {r.get('section_title')}]\n{r.get('content')}"
        )
    return "\n\n".join(blocks)


def run_synthesizer_agent(query: str, retrieved_chunks, tool_outputs=None):
    client = get_openai_client()
    tool_outputs = tool_outputs or {}
    retrieved_chunks = retrieved_chunks[:5]
    user_prompt = f"""
Context:
{build_context(retrieved_chunks)}

Tool outputs:
{tool_outputs}

Question:
{query}

Answer:
"""

    response = client.chat.completions.create(
        model=config.CHAT_DEPLOYMENT,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0
    )

    return response.choices[0].message.content