# BugSense AI – System Architecture and Technical Design

## 1. Project Overview

BugSense AI is an intelligent software bug diagnosis platform designed to help developers analyze software defects, identify potential root causes, detect duplicate bug reports, and receive relevant fix recommendations.

The system combines a multi-agent architecture with Retrieval-Augmented Generation (RAG) to analyze submitted bug reports using historical software defect information.

The platform uses specialized Python agents to perform individual diagnosis tasks. A central orchestrator coordinates these agents and combines their results into a unified diagnosis.

The application provides an interactive Streamlit interface, a SQLite database for bug report management, and ChromaDB for historical bug retrieval.

## 2. Architecture Objectives

The architecture is designed to:

- Automate important stages of software bug analysis.
- Separate diagnosis responsibilities across specialized agents.
- Retrieve relevant historical bug reports using semantic similarity.
- Provide evidence-supported root cause and fix recommendations.
- Detect duplicate and related bug reports.
- Maintain a reusable knowledge base.
- Provide analytics for understanding defect patterns.
- Support testing, maintenance, and future deployment.

## 3. High-Level System Architecture

BugSense AI follows a modular, agent-based architecture.

The major layers are:

1. Presentation Layer
2. Application and Orchestration Layer
3. Intelligent Agent Layer
4. Retrieval-Augmented Generation Layer
5. Data Storage Layer
6. Testing and Deployment Layer

### 3.1 Architecture Diagram

```mermaid
flowchart TB
    U[Developer / User]

    subgraph UI["Presentation Layer"]
        S[Streamlit Application]
        SF[Bug Submission Form]
        DB[Dashboard]
        AN[Analytics]
        KB[Knowledge Base Interface]
    end

    subgraph APP["Application Layer"]
        MAIN[Application Main Controller]
        ORCH[Agent Orchestrator]
    end

    subgraph AGENTS["Intelligent Agent Layer"]
        T[Bug Triage Agent]
        L[Log Analysis Agent]
        R[Root Cause Analysis Agent]
        D[Duplicate Detection Agent]
        F[Remediation Agent]
    end

    subgraph RAG["RAG and Retrieval Layer"]
        RET[Historical Bug Retrieval]
        EMB[Sentence Transformer Embeddings]
        CH[Text Chunking]
        VDB[ChromaDB Vector Store]
    end

    subgraph DATA["Data Storage Layer"]
        SQL[(SQLite Database)]
        HIST[(Historical Bug Dataset)]
        KNOW[(Knowledge Base)]
    end

    U --> S
    S --> SF
    S --> DB
    S --> AN
    S --> KB

    SF --> MAIN
    MAIN --> ORCH

    ORCH --> T
    ORCH --> L
    ORCH --> R
    ORCH --> D
    ORCH --> F

    T --> ORCH
    L --> ORCH
    R --> RET
    D --> RET
    F --> RET

    HIST --> CH
    CH --> EMB
    EMB --> VDB
    RET --> VDB

    ORCH --> SQL
    MAIN --> SQL
    KB --> KNOW
    KNOW --> VDB

    ORCH --> MAIN
    MAIN --> S
```

## 4. System Components

### 4.1 Presentation Layer

The presentation layer is implemented using Streamlit.

It provides the user interface through which developers interact with the platform.

Main modules:

- `app/main.py` – Main application entry point and navigation.
- `app/submission.py` – Bug submission and diagnosis interface.
- `app/dashboard.py` – Bug report dashboard.
- `app/analytics.py` – Defect pattern analytics.
- `app/knowledge_base_ui.py` – Knowledge base interface.

Responsibilities:

- Accept bug descriptions and relevant log information.
- Display diagnosis results.
- Present duplicate detection results.
- Display recommended fixes.
- Provide access to bug reports, analytics, and knowledge base information.

### 4.2 Application and Orchestration Layer

The application layer coordinates user requests and manages communication between the interface, agents, and storage components.

Main module:

- `agents/orchestrator.py`

The orchestrator coordinates the specialized agents and collects their outputs.

It also uses safe agent execution to handle individual agent failures and avoid unnecessarily interrupting the complete diagnosis workflow.

### 4.3 Intelligent Agent Layer

BugSense AI uses five specialized agents.

#### A. Bug Triage Agent

File: `agents/triage_agent.py`

Responsibilities:

- Classify submitted bug reports.
- Identify the affected software component.
- Estimate bug severity.
- Determine issue priority.
- Generate structured triage information.

#### B. Log Analysis Agent

File: `agents/log_analysis_agent.py`

Responsibilities:

- Analyze submitted error logs.
- Identify exceptions and error patterns.
- Extract relevant status codes and error information.
- Classify the type of log error.
- Provide useful evidence for further diagnosis.

#### C. Root Cause Analysis Agent

File: `agents/root_cause_agent.py`

Responsibilities:

- Analyze the bug description.
- Use triage and log analysis results.
- Examine relevant historical bug information.
- Identify potential root causes.
- Provide supporting diagnostic evidence.

#### D. Duplicate Detection Agent

File: `agents/duplicate_detection_agent.py`

Responsibilities:

- Compare submitted bug reports with historical reports.
- Identify potential duplicate issues.
- Detect related bug reports.
- Return relevant matches and similarity information.

#### E. Remediation Agent

File: `agents/remediation_agent.py`

Responsibilities:

- Generate possible fix recommendations.
- Use diagnosis information and historical resolutions.
- Provide actionable troubleshooting suggestions.
- Support developers in selecting appropriate corrective actions.

The current agents primarily use rule-based analysis, heuristics, and retrieved historical information. Their confidence values are estimates and should not be interpreted as calibrated probabilities.

### 4.4 Retrieval-Augmented Generation Layer

The RAG component allows the platform to retrieve relevant historical bug information during diagnosis.

Main modules:

- `rag/chunking.py`
- `rag/embeddings.py`
- `rag/retrieval.py`
- `rag/vector_store.py`
- `rag/knowledge_base.py`

The retrieval pipeline consists of the following stages:

1. Historical bug reports are loaded and preprocessed.
2. Bug information is divided into manageable text chunks.
3. Sentence Transformer models convert text into numerical embeddings.
4. Embeddings are stored in ChromaDB.
5. New bug descriptions are converted into query embeddings.
6. Similar historical bug reports are retrieved.
7. Retrieved information is used by diagnosis and remediation agents.

**Embedding model:** `all-MiniLM-L6-v2`

**Embedding dimension:** 384

**Vector database:** ChromaDB

**Collection:** `historical_bug_reports`

The RAG pipeline improves access to historical defect information and supports evidence-based diagnosis.

### 4.5 Data Storage Layer

The system uses two main storage mechanisms.

**SQLite Database**

File: `database/db.py`

SQLite manages application-level bug report information, diagnosis results, and resolution-related records.

It supports:

- Bug report storage.
- Diagnosis status tracking.
- Resolution status tracking.
- Confirmed fix information.
- Knowledge base approval status.
- Dashboard and analytics data retrieval.

**ChromaDB**

ChromaDB stores vector embeddings of historical bug information and supports semantic similarity search.

It is used to retrieve relevant historical bug reports during diagnosis.

## 5. Historical Dataset Processing

The platform uses historical software defect information from four sources:

- Eclipse
- Mozilla
- NetBeans
- OpenOffice

The dataset preparation process is implemented in:

`scripts/prepare_dataset.py`

The processing workflow includes:

1. Loading the available historical datasets.
2. Standardizing relevant fields.
3. Handling missing information.
4. Combining the datasets.
5. Preparing records for chunking and embedding generation.
6. Storing processed representations for retrieval.

Raw datasets and generated vector database files are maintained locally and are not included in the public source repository.

## 6. End-to-End Diagnosis Workflow

The following workflow describes how the system processes a submitted bug report.

1. The developer submits a bug description and optional error logs through the Streamlit interface.
2. The application validates and processes the submitted information.
3. The orchestrator coordinates the specialized agents.
4. The Bug Triage Agent identifies the category, severity, priority, and affected component.
5. The Log Analysis Agent extracts relevant error information.
6. The RAG retrieval component searches for similar historical bug reports.
7. The Root Cause Analysis Agent evaluates the available diagnostic evidence.
8. The Duplicate Detection Agent identifies potential duplicate or related reports.
9. The Remediation Agent generates possible fix recommendations.
10. The application combines and displays the diagnosis results.
11. Bug report and diagnosis information are stored in SQLite.
12. Confirmed resolutions can be reviewed and approved for knowledge base growth.

## 7. Knowledge Base and Continuous Improvement

BugSense AI includes a knowledge base that supports reuse of verified bug resolutions.

The knowledge base workflow includes:

1. Recording bug resolution information.
2. Capturing confirmed fixes.
3. Reviewing resolution information.
4. Approving suitable entries.
5. Making approved information available for future retrieval.

This helps the platform build a reusable collection of software defect knowledge.

Knowledge base entries should be reviewed before being treated as reliable solutions.

## 8. Analytics and Monitoring

The analytics module provides insights into recorded bug reports.

It supports analysis of:

- Bug categories.
- Severity distribution.
- Priority distribution.
- Defect patterns.
- Bug resolution status.
- Historical trends.

These insights can help developers understand recurring software issues and identify areas requiring attention.

## 9. Project Directory Structure

## 9. Project Directory Structure

The project follows a modular structure that separates the user interface,
specialized AI agents, retrieval-augmented generation components, database
operations, dataset preparation, documentation, and automated tests.

```text
Intelligent-Bug-Diagnosis-Platform/
│
├── agents/
│   ├── duplicate_detection_agent.py
│   ├── log_analysis_agent.py
│   ├── orchestrator.py
│   ├── remediation_agent.py
│   ├── root_cause_agent.py
│   └── triage_agent.py
│
├── app/
│   ├── analytics.py
│   ├── dashboard.py
│   ├── knowledge_base_ui.py
│   ├── main.py
│   ├── processing.py
│   └── submission.py
│
├── data/
│   ├── raw/
│   │   └── .gitkeep
│   └── processed/
│       └── .gitkeep
│
├── database/
│   └── db.py
│
├── docs/
│   ├── agent_validation_results.csv
│   ├── architecture.md
│   └── milestone_2_report.md
│
├── rag/
│   ├── chunking.py
│   ├── embeddings.py
│   ├── knowledge_base.py
│   ├── retrieval.py
│   └── vector_store.py
│
├── scripts/
│   ├── prepare_dataset.py
│   └── validate_agents.py
│
├── tests/
│   ├── test_analytics.py
│   ├── test_app_navigation.py
│   ├── test_dashboard.py
│   ├── test_database.py
│   ├── test_duplicate_detection.py
│   ├── test_end_to_end.py
│   ├── test_integration.py
│   ├── test_logs.py
│   ├── test_orchestrator.py
│   ├── test_remediation.py
│   ├── test_retrieval.py
│   ├── test_root_cause.py
│   ├── test_submission.py
│   └── test_triage.py
│
├── .gitignore
├── README.md
└── requirements.txt

## 10. Testing and Validation

The project includes automated tests to validate the behavior of its agents, application modules, and supporting components.

Testing resources:

- `tests/` – Automated test suite.
- `scripts/validate_agents.py` – Agent validation script.
- `docs/agent_validation_results.csv` – Recorded validation results.

The agent validation process evaluates:

- Bug category classification.
- Severity prediction.
- Priority prediction.
- Log error classification.

The current validation dataset contains 20 prepared test cases.

The complete automated test suite has passed **465 tests** in the current development environment.

These results demonstrate successful execution of the available test suite. They do not establish production reliability or generalized real-world accuracy.

## 11. Deployment Architecture

BugSense AI is designed to run as a Streamlit-based application.

The target deployment workflow is:

```mermaid
flowchart TB
    DEV[Developer / User]
    BROWSER[Web Browser]
    HOST[Application Hosting Environment]
    STREAMLIT[Streamlit Application]
    AGENT[Agent Orchestrator]
    RAG[RAG Retrieval Services]
    SQLITE[(Persistent SQLite Storage)]
    CHROMA[(Persistent ChromaDB Storage)]

    DEV --> BROWSER
    BROWSER --> HOST
    HOST --> STREAMLIT
    STREAMLIT --> AGENT
    AGENT --> RAG
    AGENT --> SQLITE
    RAG --> CHROMA
```

Deployment considerations:

- Install project dependencies from `requirements.txt`.
- Configure the Python runtime and application entry point.
- Provide the required historical dataset and vector database initialization process.
- Configure persistent storage for SQLite and ChromaDB.
- Keep database files and environment-specific configuration outside the public repository.
- Verify that all application modules and agents work in the deployment environment.
- Test the complete diagnosis workflow after deployment.
- Monitor application errors and resource usage.

**Application entry point:**

`app/main.py`

**Application launch command:**

```bash
python -m streamlit run app/main.py
```

The hosting provider and final deployment configuration should be documented once the deployment environment is selected and verified.

## 12. Security and Reliability Considerations

The deployment should follow these practices:

- Do not commit passwords, API keys, or environment secrets.
- Keep local databases and generated vector files outside public source control.
- Validate user-submitted bug descriptions and log content.
- Handle missing or malformed input safely.
- Use error handling around agent execution.
- Maintain backups of persistent application data.
- Review knowledge base entries before approval.
- Test database and vector store persistence after deployment.
- Restrict access to administrative or sensitive application operations where applicable.

## 13. Current Limitations and Future Enhancements

### Current Limitations

- Diagnosis depends primarily on rule-based logic and heuristics.
- Confidence values are not calibrated probabilities.
- Historical dataset quality and completeness affect retrieval results.
- Agent validation currently uses a relatively small prepared test set.
- Recommended fixes require developer verification.
- Production deployment and persistent hosting must be validated separately.

### Future Enhancements

- Integrate LLM-based reasoning where appropriate.
- Improve agent evaluation with larger real-world datasets.
- Introduce advanced RAG evaluation and retrieval optimization.
- Add authentication and role-based access control.
- Improve production monitoring and logging.
- Introduce automated deployment pipelines.
- Evaluate scalable database and vector storage options.
- Expand knowledge base management and feedback mechanisms.

## 14. Conclusion

BugSense AI combines specialized software bug diagnosis agents, historical bug retrieval, structured data storage, and an interactive Streamlit interface into a modular defect diagnosis platform.

Its architecture separates application presentation, agent execution, retrieval, and data management responsibilities. This makes the system easier to test, maintain, and extend.

The current implementation provides a working foundation for intelligent bug diagnosis and is structured to support further improvements and deployment.