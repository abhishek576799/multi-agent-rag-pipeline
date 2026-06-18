from app.workflow import run_multi_agent_workflow

if __name__ == "__main__":
    query = "Summarise the main idea of the indexed documents."
    result = run_multi_agent_workflow(query)
    print(result["evaluation"])