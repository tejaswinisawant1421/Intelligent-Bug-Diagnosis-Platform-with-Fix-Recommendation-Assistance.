
import chromadb
from pathlib import Path
from functools import lru_cache
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parents[1]

DB_DIR = BASE_DIR / "data" / "chroma_db"
COLLECTION_NAME = "historical_bug_reports"
MODEL_NAME = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def load_model():
    return SentenceTransformer(MODEL_NAME)


def retrieve_similar_bugs(query, top_k=3):

    if not query or not query.strip():
        return []

    model = load_model()

    client = chromadb.PersistentClient(path=str(DB_DIR))

    collection = client.get_collection(
        name=COLLECTION_NAME
    )

    total_chunks = collection.count()

    if total_chunks == 0:
        return []

    query_embedding = model.encode(
        query,
        convert_to_numpy=True
    )

    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=min(total_chunks, top_k * 6),
        include=["documents", "metadatas", "distances"]
    )

    unique_bugs = {}

    for i in range(len(results["ids"][0])):

        metadata = results["metadatas"][0][i]
        bug_id = metadata["bug_id"]
        distance = results["distances"][0][i]

        if bug_id not in unique_bugs or distance < unique_bugs[bug_id]["distance"]:
            unique_bugs[bug_id] = {
                "bug_id": bug_id,
                "document": results["documents"][0][i],
                "severity": metadata["severity"],
                "status": metadata["status"],
                "source": metadata["source"],
                "section": metadata["section"],
                "distance": float(distance)
            }

    ranked_bugs = sorted(
        unique_bugs.values(),
        key=lambda item: item["distance"]
    )

    return ranked_bugs[:top_k]


if __name__ == "__main__":

    query = (
    "Application crashes with a NullPointerException "
    "when the user clicks the submit button."
)

    matches = retrieve_similar_bugs(query)

    for index, bug in enumerate(matches, start=1):
        print(f"\nResult {index}")
        print("Bug ID:", bug["bug_id"])
        print("Section:", bug["section"])
        print("Details:", bug["document"])
        print("Distance:", round(bug["distance"], 4))
