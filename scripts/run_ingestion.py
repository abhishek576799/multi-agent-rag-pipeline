from app.ingestion import ingest_folder

if __name__ == "__main__":
    result = ingest_folder("data")
    print(result)