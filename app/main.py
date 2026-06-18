from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from app.workflow import run_multi_agent_workflow

app = FastAPI(title="RAG Multiagent Pipeline")


#  UI PAGE
@app.get("/", response_class=HTMLResponse)
async def home():
    return """
    <html>
        <head>
            <title>RAG Multiagent Pipeline</title>
        </head>
        <body style="font-family: Arial; margin: 40px;">
            
            <h1>RAG Multiagent Pipeline</h1>

            <form action="/ask-ui" method="post">
                <label><b>Enter your query:</b></label><br><br>
                
                <input type="text" name="query" style="width: 500px; padding: 10px;" required>
                
                <br><br>
                
                <button type="submit" style="padding: 10px;">Submit Query</button>
            </form>

            <br>

            <form action="/">
                <button type="submit" style="padding: 10px;"> Reset</button>
            </form>

        </body>
    </html>
    """


#  HANDLE QUERY + SHOW RESPONSE
@app.post("/ask-ui", response_class=HTMLResponse)
async def ask_ui(request: Request):
    form = await request.form()
    query = form.get("query")
    try:
        result = run_multi_agent_workflow(query)

        return f"""
        <html>
            <head>
                <title>RAG Multiagent Pipeline</title>
            </head>
            <body style="font-family: Arial; margin: 40px;">

                <h1>RAG Multiagent Pipeline</h1>

                <form action="/ask-ui" method="post">
                    <label><b>Enter your query:</b></label><br><br>
                    
                    <input type="text" name="query" style="width: 500px; padding: 10px;" value="{query}" required>
                    
                    <br><br>
                    
                    <button type="submit" style="padding: 10px;">Submit Query</button>
                </form>

                <br>

                <h3>Answer:</h3>
                <div style="border:1px solid black; padding:15px; width:700px;">
                    {result['answer']}
                </div>

                <br>

                <form action="/">
                    <button type="submit" style="padding: 10px;"> New Query</button>
                </form>

            </body>
        </html>
        """
    except Exception as e:
        return f"Error: {str(e)}"


#Optional health check
@app.get("/health")
def health():
    return {"status": "ok"}
