
import pandas as pd
from pathlib import Path

# Project paths
RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Kaggle datasets
DATASETS = {
    "Eclipse.csv": "Eclipse",
    "Mozilla.csv": "Mozilla",
    "Netbeans.csv": "NetBeans",
    "Openoffice.csv": "OpenOffice"
}


def standardize_severity(value):
    """Convert different severity labels into common categories."""

    if pd.isna(value):
        return "Unknown"

    value = str(value).strip().lower()

    mapping = {
        "blocker": "Critical",
        "critical": "Critical",
        "s1": "Critical",

        "major": "High",
        "s2": "High",

        "minor": "Medium",
        "s3": "Medium",

        "normal": "Low",
        "trivial": "Low",
        "s4": "Low",

        # Enhancement is not a defect severity.
        "enhancement": "Enhancement",
        "--": "Unknown"
    }

    return mapping.get(value, "Unknown")


def standardize_priority(value):
    """Convert priority labels into common categories."""

    if pd.isna(value):
        return "Unknown"

    value = str(value).strip().upper()

    mapping = {
        "P1": "Urgent",
        "P1 (HIGHEST)": "Urgent",
        "P2": "High",
        "P3": "Medium",
        "P4": "Low",
        "P5": "Low",
        "P5 (LOWEST)": "Low",
        "--": "Unknown"
    }

    return mapping.get(value, "Unknown")


def load_kaggle_dataset(filename, source):
    """Load and standardize one Kaggle dataset."""

    file_path = RAW_DIR / filename

    df = pd.read_csv(
        file_path,
        sep=";",
        low_memory=False
    )

    # Normalize column names
    df.columns = df.columns.str.strip()

    # Map source columns to common names
    df = df.rename(columns={
        "bugID": "bug_id",
        "sd": "title",
        "pd": "product",
        "co": "component",
        "os": "operating_system",
        "bs": "status",
        "rs": "resolution",
        "pr": "original_priority",
        "bsr": "original_severity",
        "ct": "created_at",
        "dt": "updated_at"
    })

    # Add fields that may not exist in every dataset
    required_columns = [
        "bug_id",
        "title",
        "description",
        "steps_to_reproduce",
        "product",
        "component",
        "operating_system",
        "status",
        "resolution",
        "original_priority",
        "original_severity",
        "created_at",
        "updated_at",
        "error_log"
    ]

    for column in required_columns:
        if column not in df.columns:
            df[column] = ""

    # Preserve original labels and standardize them
    df["priority"] = df["original_priority"].apply(
        standardize_priority
    )

    df["severity"] = df["original_severity"].apply(
        standardize_severity
    )

    df["source"] = source

    return df


def load_sample_dataset():
    """Load the existing five sample bug reports."""

    file_path = RAW_DIR / "historical_bugs.csv"

    df = pd.read_csv(file_path)

    df["product"] = ""
    df["component"] = ""
    df["operating_system"] = ""

    df["original_priority"] = ""
    df["original_severity"] = df["severity"]

    df["created_at"] = ""
    df["updated_at"] = ""

    df["priority"] = df["severity"].map({
        "Critical": "Urgent",
        "High": "High",
        "Medium": "Medium",
        "Low": "Low"
    }).fillna("Unknown")

    # Keep the original severity labels
    df["severity"] = df["severity"].fillna("Unknown")

    return df


def prepare_dataset():

    print("Loading Kaggle datasets...")

    datasets = []

    for filename, source in DATASETS.items():

        print(f"Loading {source}...")

        df = load_kaggle_dataset(filename, source)

        print(f"{source}: {len(df)} records")

        datasets.append(df)

    print("\nLoading existing sample bugs...")

    sample_df = load_sample_dataset()

    print("Sample bugs:", len(sample_df))

    datasets.append(sample_df)

    # Combine all datasets
    combined_df = pd.concat(
        datasets,
        ignore_index=True,
        sort=False
    )

    # Standard output columns
    final_columns = [
        "bug_id",
        "title",
        "description",
        "steps_to_reproduce",
        "product",
        "component",
        "operating_system",
        "priority",
        "severity",
        "original_priority",
        "original_severity",
        "status",
        "resolution",
        "error_log",
        "created_at",
        "updated_at",
        "source"
    ]

    combined_df = combined_df.reindex(
        columns=final_columns
    )

    # Clean text columns
    for column in final_columns:
        combined_df[column] = (
            combined_df[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    # Remove duplicates within the same source
    combined_df = combined_df.drop_duplicates(
        subset=["source", "bug_id"],
        keep="first"
    )

    # Save combined dataset
    output_path = (
        PROCESSED_DIR / "combined_historical_bugs.csv"
    )

    combined_df.to_csv(
        output_path,
        index=False
    )

    print("\nDATASET PREPARATION COMPLETED")
    print("--------------------------------")
    print("Total records:", len(combined_df))
    print("Total columns:", len(combined_df.columns))
    print("Saved to:", output_path)

    print("\nRecords by source:")
    print(combined_df["source"].value_counts())

    print("\nSeverity distribution:")
    print(combined_df["severity"].value_counts())

    print("\nPriority distribution:")
    print(combined_df["priority"].value_counts())


if __name__ == "__main__":
    prepare_dataset()
