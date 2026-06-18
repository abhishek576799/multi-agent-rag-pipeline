import os
from dotenv import load_dotenv

load_dotenv()

# =========================
# Foundry / Model backend
# =========================
FOUNDRY_PROJECT_ENDPOINT = os.getenv("AZURE_FOUNDRY_PROJECT_ENDPOINT", "")
CHAT_DEPLOYMENT = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "")
EMBED_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBED_DEPLOYMENT", "")

# =========================
# Azure AI Search
# =========================
SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT", "")
SEARCH_KEY = os.getenv("AZURE_SEARCH_ADMIN_KEY", "")
SEARCH_INDEX_NAME = os.getenv("AZURE_SEARCH_INDEX_NAME", "rag-index")

# =========================
# Monitoring
# =========================
APPLICATIONINSIGHTS_CONNECTION_STRING = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "")

# =========================
# Chunking
# =========================
CHUNK_MODE = os.getenv("CHUNK_MODE", "fixed")  # fixed | semantic_section_aware
FIXED_CHUNK_SIZE = int(os.getenv("FIXED_CHUNK_SIZE", "400"))
FIXED_CHUNK_OVERLAP = int(os.getenv("FIXED_CHUNK_OVERLAP", "50"))

# =========================
# Retrieval
# =========================
TOP_K = int(os.getenv("TOP_K", "5"))
USE_SEMANTIC_RANKER = os.getenv("USE_SEMANTIC_RANKER", "false").lower() == "true"

# =========================
# Reranking
# =========================
RERANKER_METHOD = os.getenv("RERANKER_METHOD", "none")  # none | cross_encoder | llm
RERANKER_TOP_N = int(os.getenv("RERANKER_TOP_N", "5"))
CROSS_ENCODER_MODEL_NAME = os.getenv(
    "CROSS_ENCODER_MODEL_NAME",
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

# =========================
# Governance
# =========================
MAX_CONTEXT_CHUNKS = int(os.getenv("MAX_CONTEXT_CHUNKS", "6"))
REQUIRE_GROUNDED_ANSWER = os.getenv("REQUIRE_GROUNDED_ANSWER", "true").lower() == "true"

# =========================
# Debug
# =========================
DEBUG = os.getenv("DEBUG", "true").lower() == "true"


# =========================
# Governance / PII
# =========================
ENABLE_PII_REDACTION = os.getenv("ENABLE_PII_REDACTION", "true").lower() == "true"
PII_MIN_SCORE = float(os.getenv("PII_MIN_SCORE", "0.50"))
PII_REDACT_RETRIEVED_CONTEXT = os.getenv("PII_REDACT_RETRIEVED_CONTEXT", "false").lower() == "true"

# Comma-separated list for Presidio entity detection
PII_ENTITY_TYPES = os.getenv(
    "PII_ENTITY_TYPES",
    "PERSON,EMAIL_ADDRESS,PHONE_NUMBER,CREDIT_CARD,IBAN_CODE,IP_ADDRESS,LOCATION,US_SSN"
).split(",")

# =========================
# Evaluation
# =========================
EVAL_MODE = os.getenv("EVAL_MODE", "hybrid")  # heuristic | llm | hybrid
EVAL_THRESHOLD_GROUNDEDNESS = float(os.getenv("EVAL_THRESHOLD_GROUNDEDNESS", "0.70"))
EVAL_THRESHOLD_RELEVANCE = float(os.getenv("EVAL_THRESHOLD_RELEVANCE", "0.70"))
EVAL_THRESHOLD_COHERENCE = float(os.getenv("EVAL_THRESHOLD_COHERENCE", "0.70"))
EVAL_THRESHOLD_COMPLETENESS = float(os.getenv("EVAL_THRESHOLD_COMPLETENESS", "0.70"))