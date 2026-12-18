
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = BASE_DIR / "data" / "processed" / "combined_historical_bugs.csv"
OUTPUT_FILE = BASE_DIR / "data" / "processed" / "bug_chunks.csv"


def preprocess_bug_data():

    print("Loading combined historical bug dataset...")

    df = pd.read_csv(INPUT_FILE).fillna("")

    # Remove duplicate records within each source
    df = df.drop_duplicates(subset=["source", "bug_id"])

    # Convert relevant columns to clean text
    text_columns = [
        "title",
        "description",
        "steps_to_reproduce",
        "environment",
        "error_log",
        "resolution",
        "product",
        "component",
        "operating_system",
        "severity",
        "priority",
        "status",
        "source"
    ]

    for column in text_columns:
        if column not in df.columns:
            df[column] = ""

        df[column] = (
            df[column]
            .astype(str)
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

    return df


def create_bug_chunks(df):

    chunks = []

    for _, row in df.iterrows():

        source = row["source"] or "Unknown"
        original_id = str(row["bug_id"]).strip()

        if not original_id:
            continue

        # Include source to avoid bug ID collisions
        unique_bug_id = f"{source}::{original_id}"

        fields = [
            ("Title", row["title"]),
            ("Description", row["description"]),
            ("Steps", row["steps_to_reproduce"]),
            ("Product", row["product"]),
            ("Component", row["component"]),
            ("Environment", row["environment"]),
            ("Operating System", row["operating_system"]),
            ("Error Log", row["error_log"]),
            ("Resolution", row["resolution"]),
            ("Severity", row["severity"]),
            ("Priority", row["priority"]),
            ("Status", row["status"])
        ]

        available_fields = [
            f"{section}: {content}"
            for section, content in fields
            if content and content.lower() not in ["nan", "none"]
        ]

        if not available_fields:
            continue

        chunk_text = "\n".join(available_fields)

        chunks.append({
            "chunk_id": unique_bug_id,
            "bug_id": unique_bug_id,
            "original_bug_id": original_id,
            "chunk_text": chunk_text,
            "severity": row["severity"] or "Unknown",
            "status": row["status"] or "Unknown",
            "source": source,
            "section": "Bug Report"
        })

    return pd.DataFrame(chunks)


def main():

    df = preprocess_bug_data()

    print("Creating bug chunks...")

    chunks_df = create_bug_chunks(df)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    chunks_df.to_csv(OUTPUT_FILE, index=False)

    print("\nCHUNKING COMPLETED")
    print("----------------------------")
    print("Total historical bugs:", len(df))
    print("Total chunks generated:", len(chunks_df))
    print("Unique bug IDs:", chunks_df["bug_id"].nunique())
    print("Saved file:", OUTPUT_FILE)

    print("\nChunks by source:")
    print(chunks_df["source"].value_counts())


if __name__ == "__main__":
    main()
