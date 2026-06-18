pip install -r requirements.txt
python.exe -m pip install --upgrade pip

User → UI → API (FastAPI)
        → Agent Framework Orchestrator
            → Router Agent
            → Retrieval Agent (Hybrid Search)
            → Tool Agent (Web / APIs)
            → Verification Agent
            -> Response Synthesizer
        -> Monitoring / Tracing
        -> Evaluation
        -> Governance controls
        → Azure AI Search (Hybrid)
        → Azure OpenAI (LLM + embeddings) - Using Azure Foundry
        → Re-ranking + Metadata filtering        
Parallel platform layers:
- Semantic / structure-aware ingestion
- Application Insights tracing
- Evaluation pipeline
- Governance / policy controls


Basic RAG:
Local document(s)
   -> chunking
   -> metadata enrichment
   -> embeddings via Azure OpenAI
   -> upload to Azure AI Search
   -> hybrid retrieval
   -> answer generation with gpt-41-mini


uvicorn app.main:app --reload
python -m scripts.create_index   # when get error like ModuleNotFoundError: No module named 'app'


Multi Agent Advaced Architecture:
app/
├── agents/
│   ├── router_agent.py
│   ├── retrieval_agent.py
│   ├── tool_agent.py
│   ├── validator_agent.py
│   └── synthesizer_agent.py
├── orchestration/
│   └── workflow.py
├── retrieval/
│   ├── chunking.py
│   ├── ingestion.py
│   ├── retrieval.py
│   └── reranking.py
├── governance/
│   ├── policies.py
│   └── approvals.py
├── monitoring/
│   └── tracing.py
└── evaluation/
    └── eval_runner.py




python -m scripts.create_index
python -m scripts.run_ingestion
python -m scripts.test_embedding
python -m scripts.smoke_test
uvicorn app.main:app --reload


What each major file contributes to the pipeline:

FileRole in pipeline
config.py central runtime control
auth.py ->Foundry authentication + client creation
search_index.py ->creates Azure AI Search index schema
chunking.py -> fixed or semantic/section-aware chunking
ingestion.py -> reads files, chunks, embeds, uploads 
retrieval.py-> hybrid search engine
reranking.py -> second-stage relevance improvement 
governance.py ->policy and tool guardrails
telemetry.py -> local tracing / structured logging 
evaluation.py -> quality + retrieval + agent metricstools/*callable tools for agents
maf_workflow.py ->true graph orchestration layer in MAF
main.py-> exposes the workflow as an API



Multi Agent Workflow Architecture:
scripts/create_index.py
    └── app/search_index.py
            └── Creates/updates Azure AI Search index
                    ├── text fields
                    ├── metadata fields
                    ├── vector field
                    └── semantic configuration

scripts/run_ingestion.py
    └── app/ingestion.py
            ├── iter_supported_files()
            ├── extract_text_blocks()
            │       ├── TXT reader
            │       ├── PDF reader
            │       └── DOCX reader
            ├── app/chunking.py
            │       ├── fixed chunking
            │       └── semantic + section-aware chunking
            ├── app/auth.py → Foundry/OpenAI client
            ├── embeddings batch generation
            └── upload_documents_in_batches()
                    └── Azure AI Search

FastAPI /ask endpoint
    └── app/main.py
            └── app/workflow.py
                    ├── Router Agent
                    │       └── decides: simple_rag | retrieval_heavy | tool_heavy
                    ├── Retrieval Agent
                    │       └── search_tool()
                    │               ├── app/retrieval.py → hybrid search
                    │               └── app/reranking.py → none / cross_encoder / llm
                    ├── Tool Agent (optional)
                    │       └── web_search_tool() / future enterprise tools
                    ├── Synthesizer Agent
                    │       └── generates final answer from context + tool outputs
                    ├── Validator Agent
                    │       ├── governance / policy checks
                    │       └── quality checks
                    └── app/evaluation.py
                            └── computes retrieval + answer + agent performance metrics


USER QUERY
                     ↓
        ┌─────────────────────────┐
        │ search_text (keyword)   │  🔵
        │ vector_query (embedding)│  🟢
        └─────────┬───────────────┘
                  ↓
         Azure AI Search Engine
                  ↓
        ┌─────────────────────────┐
        │ merge keyword + vector   │
        └─────────┬───────────────┘
                  ↓
        (optional semantic ranking) 🟣
                  ↓
              FINAL RESULTS


Step 1 → search_text → words / keyword search(BM25) 🔵
Step 2 → vector_query → meaning / vector similarity  search 🟢
Step 3 → merge results (RRF fusion)
Step 4 → semantic_config → understanding / semantic ranking 🟣


From Microsoft AI decision framework:
👉 If your logic is:

deterministic
repeatable
clearly defined

➡️ Don’t use an agent — use workflows / code instead



create .gitignore first
create README.md first
then  -> 
git init
git add .
git status
git commit -m "first commit"

Then go to git hub and create a public repo. copy the url and then run the below in the vs code terminal

git remote add origin https://github.com/abhishek576799/multi-agent-rag-pipeline.git
git branch -M main
git push -u origin main
