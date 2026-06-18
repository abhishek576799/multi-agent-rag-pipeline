from app.auth import get_openai_client
from app import config

if __name__ == "__main__":
    client = get_openai_client()
    response = client.embeddings.create(
        model=config.EMBED_DEPLOYMENT,
        input="Hello world"
    )
    vec = response.data[0].embedding
    print("Embedding length:", len(vec))
    print("First 5 values:", vec[:5])