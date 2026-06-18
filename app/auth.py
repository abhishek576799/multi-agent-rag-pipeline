from azure.identity import DefaultAzureCredential, AzureCliCredential
from azure.ai.projects import AIProjectClient
from app import config


def get_credential():
    """
    Prefer Azure CLI for local development if available.
    Fallback to DefaultAzureCredential for managed/production environments.
    """
    try:
        return AzureCliCredential()
    except Exception:
        return DefaultAzureCredential()


def get_project_client() -> AIProjectClient:
    return AIProjectClient(
        endpoint=config.FOUNDRY_PROJECT_ENDPOINT,
        credential=get_credential()
    )


def get_openai_client():
    """
    Returns an authenticated OpenAI-compatible client from Azure Foundry project.
    """
    project_client = get_project_client()
    return project_client.get_openai_client()