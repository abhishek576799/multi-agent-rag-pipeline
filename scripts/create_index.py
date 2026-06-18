from app.search_index import create_or_update_index

if __name__ == "__main__":
    result = create_or_update_index()
    print(f"Index created or updated: {result.name}")