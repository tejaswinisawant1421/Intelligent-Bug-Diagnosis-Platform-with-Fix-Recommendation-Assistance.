
import pandas as pd
import numpy as np
import chromadb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data" / "processed"
DB_DIR = BASE_DIR / "data" / "chroma_db"

EMBEDDINGS_FILE = DATA_DIR / "bug_embeddings.npy"
METADATA_FILE = DATA_DIR / "embedding_metadata.csv"

COLLECTION_NAME = "historical_bug_reports"
BATCH_SIZE = 500


def store_embeddings():

    print("Loading embeddings and metadata...")

    embeddings = np.load(EMBEDDINGS_FILE)
    df = pd.read_csv(METADATA_FILE).fillna("")

    if len(embeddings) != len(df):
        raise ValueError("Embedding and metadata counts do not match.")

    print("Total embeddings:", len(embeddings))

    client = chromadb.PersistentClient(path=str(DB_DIR))

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    print("Existing vectors:", collection.count())
    print("Storing vectors in batches...")

    total = len(df)

    for start in range(0, total, BATCH_SIZE):

        end = min(start + BATCH_SIZE, total)

        batch_df = df.iloc[start:end]

        ids = [f"chunk_{i}" for i in range(start, end)]

        documents = batch_df["chunk_text"].astype(str).tolist()

        metadatas = []

        for _, row in batch_df.iterrows():
            metadatas.append({
                "bug_id": str(row["bug_id"]),
                "severity": str(row["severity"]),
                "status": str(row["status"]),
                "source": str(row["source"]),
                "section": str(row["section"])
            })

        collection.upsert(
            ids=ids,
            embeddings=embeddings[start:end].tolist(),
            documents=documents,
            metadatas=metadatas
        )

        print(f"Processed {end}/{total} vectors")

    print("\nVECTOR STORAGE COMPLETED")
    print("----------------------------")
    print("Total stored vectors:", collection.count())
    print("Collection:", COLLECTION_NAME)
    print("Database:", DB_DIR)


if __name__ == "__main__":
    store_embeddings()
