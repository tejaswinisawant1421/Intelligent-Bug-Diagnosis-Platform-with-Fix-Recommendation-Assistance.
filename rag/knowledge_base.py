
from pathlib import Path
import chromadb

from rag.retrieval import load_model

BASE_DIR = Path(__file__).resolve().parents[1]
DB_DIR = BASE_DIR / "data" / "chroma_db"

COLLECTION_NAME = "historical_bug_reports"


def add_resolved_bug_to_knowledge_base(
    bug,
    db_dir=DB_DIR,
    collection_name=COLLECTION_NAME
):
    """
    Add a resolved and approved bug to ChromaDB.
    """

    if bug.get("resolution_status") != "Resolved":
        return False, "Bug is not resolved."

    if bug.get("kb_approved") != 1:
        return False, "Bug is not approved for the knowledge base."

    confirmed_fix = (bug.get("confirmed_fix") or "").strip()

    if not confirmed_fix:
        return False, "Confirmed fix is missing."

    bug_id = bug.get("id")

    if bug_id is None:
        return False, "Bug ID is missing."

    document = f"""
    Bug Title: {bug.get('title', '')}
    Description: {bug.get('description', '')}
    Steps to Reproduce: {bug.get('steps_to_reproduce', '')}
    Actual Result: {bug.get('actual_result', '')}
    Log Details: {bug.get('log_text', '')}
    Confirmed Root Cause: {bug.get('root_cause', '')}
    Verified Resolution: {confirmed_fix}
    """

    model = load_model()
    embedding = model.encode(
        document,
        convert_to_numpy=True
    )

    client = chromadb.PersistentClient(
    path=str(db_dir)
)

    collection = client.get_or_create_collection(
    name=collection_name,
    metadata={"hnsw:space": "cosine"}
)

    vector_id = f"user_bug_{bug_id}"

    # Prevent duplicate insertion
    existing = collection.get(
        ids=[vector_id]
    )

    if existing["ids"]:
        return False, "Bug already exists in the knowledge base."

    collection.add(
        ids=[vector_id],
        embeddings=[embedding.tolist()],
        documents=[document],
        metadatas=[{
            "bug_id": str(bug_id),
            "severity": str(bug.get("severity", "Unknown")),
            "status": "Resolved",
            "source": "User Resolved Bugs",
            "section": "Verified Resolution"
        }]
    )

    return True, "Resolved bug added to the knowledge base."
