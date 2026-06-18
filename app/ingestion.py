import hashlib
from pathlib import Path
from typing import Iterable, List, Tuple
from pypdf import PdfReader
from docx import Document
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient

from app import config
from app.chunking import chunk_document
from app.auth import get_openai_client


SUPPORTED_EXTENSIONS = {".txt", ".pdf", ".docx"}


def get_search_client() -> SearchClient:
    return SearchClient(
        endpoint=config.SEARCH_ENDPOINT,
        index_name=config.SEARCH_INDEX_NAME,
        credential=AzureKeyCredential(config.SEARCH_KEY),
    )


#This computes a SHA-256 hash of the file’s raw bytes. It reads the file in chunks
# of 8192 bytes and incrementally updates the hash. Finally, it returns the final hash string.
# This creates a fingerprint of the file.If the file content changes even slightly, the fingerprint changes.
# If the file stays exactly the same, the fingerprint stays the same
def compute_file_hash(file_path: Path) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(8192):
            hasher.update(chunk)
    return hasher.hexdigest()


# converts the input to a Path
# checks that the folder exists
# loops/scans through every file in that folder
# yields only files with supported extensions: .txt, .pdf, .docx
# yield makes this a generator, which means it gives one file at a time instead of loading everything at once into memory.
def iter_supported_files(folder_path: str | Path) -> Iterable[Path]:
    folder = Path(folder_path)
    if not folder.exists():
        raise FileNotFoundError(f"Folder not found: {folder}")
    for file_path in folder.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            yield file_path

#because text file dont have pages like pdf, it will treat the entire file as one block 
def read_txt_file(file_path: Path) -> List[Tuple[str, int]]:
    text = file_path.read_text(encoding="utf-8", errors="ignore").strip()
    if not text:
        return []
    return [(text, -1)] 
    # return [(text, -1)] if text else []


# opens the DOCX file
# collects all non-empty paragraphs (it flattens the word document into one long text block)
# joins them into one single text block
# returns one tuple (full_text, -1)
def read_docx_file(file_path: Path) -> List[Tuple[str, int]]:
    doc = Document(str(file_path))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    if not paragraphs:
        return []
    return [("\n".join(paragraphs), -1)]

# opens the PDF
# loops through each page
# extracts text from each page
# if the page has text, appends (page_text, page_number) to the list
def read_pdf_file(file_path: Path) -> List[Tuple[str, int]]:
    reader = PdfReader(str(file_path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append((text, i))
    return pages


def extract_text_blocks(file_path: Path) -> List[Tuple[str, int]]:
    suffix = file_path.suffix.lower()
    if suffix == ".txt":
        return read_txt_file(file_path)
    if suffix == ".docx":
        return read_docx_file(file_path)
    if suffix == ".pdf":
        return read_pdf_file(file_path)
    return []

# This queries the search index looking for at least one document where:
# source matches the file name
# file_hash matches the exact fingerprint of the file
def file_already_ingested(client: SearchClient, source: str, file_hash: str) -> bool:
    results = client.search(
        search_text="*",
        filter=f"source eq '{source}' and file_hash eq '{file_hash}'",
        top=1,
        select=["id"],
    )
    return any(True for _ in results)

# gets the OpenAI/Foundry client
# sends a batch of chunk texts to the embedding model
# returns one embedding vector per chunk
def get_embeddings_batch(texts: List[str]) -> List[List[float]]:
    openai_client = get_openai_client()
    response = openai_client.embeddings.create(
        model=config.EMBED_DEPLOYMENT,
        input=texts
    )
    return [item.embedding for item in response.data]


def build_search_documents(file_path: Path) -> List[dict]:
    title = file_path.stem     #filename without extension
    source = file_path.name    # full filename
    file_hash = compute_file_hash(file_path) #fingerprint of exact file content

    text_blocks = extract_text_blocks(file_path)   #reads the file and make it available for chunking
    raw_rows = []

    global_chunk_id = 0
    for text, page_number in text_blocks:
        chunk_entries = chunk_document(text)
        for entry in chunk_entries:
            raw_rows.append({
                "title": title,
                "source": source,
                "page_number": page_number,
                "file_hash": file_hash,
                "chunk_id": global_chunk_id,
                "content": entry["content"],
                "section_title": entry["section_title"],
                "category": "general",
            })
            global_chunk_id += 1

    if not raw_rows:
        return []

    vectors = get_embeddings_batch([r["content"] for r in raw_rows]) #Collects all chunk texts and generates embeddings for all of them in one batch

    docs = []
    for row, vector in zip(raw_rows, vectors):    #joining each chunk with respective vector in a dictionary form
        doc_id = hashlib.md5(
            f"{row['file_hash']}-{row['page_number']}-{row['chunk_id']}".encode("utf-8")
        ).hexdigest()

        docs.append({
            "id": doc_id,
            "title": row["title"],
            "content": row["content"],
            "source": row["source"],
            "chunk_id": row["chunk_id"],
            "category": row["category"],
            "page_number": row["page_number"],
            "file_hash": row["file_hash"],
            "section_title": row["section_title"],
            "content_vector": vector,
        })

    return docs


def upload_documents_in_batches(client: SearchClient, documents: List[dict], batch_size: int = 50):
    for i in range(0, len(documents), batch_size):
        batch = documents[i:i + batch_size]
        client.merge_or_upload_documents(documents=batch)


def ingest_folder(folder_path: str | Path):
    client = get_search_client()
    summary = {
        "ingested_files": [],
        "skipped_files": [],
        "uploaded_documents": 0,
    }

    for file_path in iter_supported_files(folder_path):
        source = file_path.name
        file_hash = compute_file_hash(file_path)

        if file_already_ingested(client, source, file_hash):
            summary["skipped_files"].append(source)
            continue

        docs = build_search_documents(file_path)
        if not docs:
            summary["skipped_files"].append(source)
            continue

        upload_documents_in_batches(client, docs)
        summary["ingested_files"].append(source)
        summary["uploaded_documents"] += len(docs)

    return summary