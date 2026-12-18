
import pandas as pd
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = BASE_DIR / "data" / "processed" / "bug_chunks.csv"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

MODEL_NAME = "all-MiniLM-L6-v2"


def generate_embeddings():

    print("Loading processed bug chunks...")

    df = pd.read_csv(INPUT_FILE)

    if df.empty:
        print("No bug chunks found.")
        return

    print("Loading Sentence Transformer model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Generating embeddings...")

    embeddings = model.encode(
        df["chunk_text"].tolist(),
        show_progress_bar=True,
        convert_to_numpy=True
    )

    np.save(OUTPUT_DIR / "bug_embeddings.npy", embeddings)

    df.to_csv(
        OUTPUT_DIR / "embedding_metadata.csv",
        index=False
    )

    print("\nEmbedding generation completed!")
    print("Total chunks:", len(df))
    print("Embedding shape:", embeddings.shape)
    print("Embedding dimension:", embeddings.shape[1])


if __name__ == "__main__":
    generate_embeddings()
