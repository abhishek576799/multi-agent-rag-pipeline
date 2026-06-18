from azure.core.credentials import AzureKeyCredential   # Azure SDK credential wrapper used to authenticate with Azure AI Search
from azure.search.documents import SearchClient         #Azure AI Search client used to run searches against an existing index
from azure.search.documents.models import VectorizedQuery   #object that tells Azure Search that Don’t just search by words — search by meaning using this embedding vector
from app import config
from app.auth import get_openai_client


def get_search_client():
    return SearchClient(
        endpoint=config.SEARCH_ENDPOINT,
        index_name=config.SEARCH_INDEX_NAME,
        credential=AzureKeyCredential(config.SEARCH_KEY),
    )


def get_query_embedding(query: str):
    client = get_openai_client()
    response = client.embeddings.create(
        model=config.EMBED_DEPLOYMENT,
        input=query
    )
    return response.data[0].embedding


def hybrid_search(query: str, top_k: int | None = None):
    client = get_search_client()
    top_k = config.TOP_K

    query_vector = get_query_embedding(query)

    vector_query = VectorizedQuery(
        vector=query_vector,
        k_nearest_neighbors=top_k,
        fields="content_vector",
    )                         #Tells Azure Search which query vector to compare against indexed document vectors.

    kwargs = {
        "search_text": query,        # enables classic keyword search (BM25-based lexical search).
        "vector_queries": [vector_query],  #enables vector search alongside text search
        "top": top_k,
        "select": [
            "id", "title", "content", "source",
            "chunk_id", "category", "page_number", "section_title"
        ],
    }

    if config.USE_SEMANTIC_RANKER:
        kwargs["query_type"] = "semantic"
        kwargs["semantic_configuration_name"] = "default-semantic-config"

    results = client.search(**kwargs)
    return [dict(r) for r in results]


#kwargs - is like a box of instructions or dictionary of parameters. 
# **kwargs  - it unpack dictionary into function 
#client.search(**kwargs) - it passes all retrieval settings dynamically
#this code gives you Top k “maybe relevant” chunks