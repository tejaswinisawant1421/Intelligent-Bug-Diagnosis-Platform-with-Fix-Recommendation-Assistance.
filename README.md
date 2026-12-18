# BugSense AI - Intelligent Bug Diagnosis Platform

## Overview

BugSense AI is an intelligent software defect diagnosis platform that analyzes bug reports, identifies potential root causes, detects duplicate issues, and recommends possible fixes using historical bug information and Retrieval-Augmented Generation (RAG).

The platform aims to help developers understand software defects more efficiently through automated analysis and historical issue retrieval.

## Key Features

- **Bug Triage:** Classifies bug reports by category, severity, and priority.
- **Log Analysis:** Extracts and analyzes errors, exceptions, and relevant information from logs.
- **Root Cause Analysis:** Identifies potential causes using bug details and retrieved historical information.
- **Duplicate Bug Detection:** Finds similar historical bug reports using semantic similarity.
- **Fix Recommendations:** Suggests possible resolutions based on historical defect information.
- **Knowledge Base:** Supports storing and retrieving approved bug resolutions.
- **Analytics Dashboard:** Displays defect patterns and bug statistics.

## AI Agent Architecture

The platform uses five specialized agents coordinated through an orchestrator:

1. Triage Agent
2. Log Analysis Agent
3. Root Cause Agent
4. Duplicate Detection Agent
5. Remediation Agent

## Technology Stack

- Python
- Streamlit
- Pandas
- Sentence Transformers
- ChromaDB
- Retrieval-Augmented Generation (RAG)
- SQLite
- Git and GitHub

## Project Structure

```text
Intelligent-Bug-Diagnosis-Platform/
|-- agents/
|-- app/
|-- data/
|   |-- raw/
|   |-- processed/
|-- database/
|-- docs/
|-- rag/
|-- scripts/
|-- tests/
|-- .gitignore
|-- README.md
|-- requirements.txt
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone "https://github.com/tejaswinisawant1421/Intelligent-Bug-Diagnosis-Platform-with-Fix-Recommendation-Assistance..git" BugSense-AI
cd BugSense-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Prepare historical datasets

The historical bug datasets were obtained from Kaggle. The original datasets are not included in this repository because their redistribution licenses have not been verified.

Download the required datasets separately and place the following files inside `data/raw/`:

```text
data/raw/
|-- Eclipse.csv
|-- Mozilla.csv
|-- Netbeans.csv
|-- Openoffice.csv
|-- historical_bugs.csv
```

The four Kaggle datasets are read using a semicolon (`;`) separator. The sample dataset, `historical_bugs.csv`, is read as a standard CSV file.

After placing all five files in the directory, run:

```bash
python scripts/prepare_dataset.py
```

This script standardizes the dataset fields, combines the historical bug reports, and removes duplicate records within each source.

The processed dataset is generated at:

```text
data/processed/combined_historical_bugs.csv
```

### 5. Run the application

```bash
streamlit run app/main.py
```

The application will be available locally at:

```text
http://localhost:8501
```

## Testing

Run the automated test suite using:

```bash
python -m pytest -v
```

## Project Status

The platform includes the core bug diagnosis agents, RAG-based retrieval pipeline, knowledge base functionality, analytics interface, and automated tests.

The application has been tested locally. Deployment preparation is ongoing.

## Current Limitations

- Diagnosis results depend on the quality and coverage of available historical bug reports.
- Agent analysis uses implemented rules, heuristics, and retrieved historical information.
- Fix recommendations should be reviewed by developers before being applied.
- The historical datasets must be obtained separately before preparing the complete dataset.
## Developer
**Tejaswini Sawant**
B.Tech, Computer Science and Engineering (Artificial Intelligence and Machine Learning)
