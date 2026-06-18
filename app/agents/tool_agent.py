from app.tools.web_tool import web_search_tool
from app.governance import validate_tool_request


def run_tool_agent(query: str):
    if not validate_tool_request("web_search"):
        return {"blocked": True, "results": []}
    print("[Tool] Web search triggered")
    return web_search_tool(query)