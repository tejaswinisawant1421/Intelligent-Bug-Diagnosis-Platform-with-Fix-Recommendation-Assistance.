# Milestone 2 – Intelligent Bug Diagnosis Platform

## 1. Overview

Milestone 2 focuses on implementing intelligent agents for automated bug analysis and diagnosis. The platform uses multiple specialized agents to classify bug reports, analyze error logs, identify possible root causes, recommend fixes, and detect similar historical bugs.

## 2. Implemented Components

### 2.1 Triage Agent

**File:** `agents/triage_agent.py`

The Triage Agent analyzes the submitted bug title, description, and available logs.

Its responsibilities include:
- Classifying bugs into categories such as Database, Authentication, Payment Gateway, File Handling, Performance, and Application Error.
- Assigning severity levels: Critical, High, Medium, and Low.
- Assigning corresponding priority levels.
- Identifying the affected software component.
- Providing confidence scores and reasoning for its classification.

The agent uses keyword-based matching and scoring rules to generate structured results.

### 2.2 Log Analysis Agent

**File:** `agents/log_analysis_agent.py`

The Log Analysis Agent examines error logs and stack traces to identify technical errors.

Its responsibilities include:
- Identifying exception and error types.
- Extracting error messages.
- Detecting HTTP status codes.
- Identifying failure locations from supported stack-trace formats.
- Extracting affected file, class, method, and line information where available.
- Returning structured analysis with confidence scores and suggestions.

The agent handles missing logs and supports tested Python, Java, and Node.js stack-trace patterns.

### 2.3 Central Agent Orchestrator

**File:** `agents/orchestrator.py`

The Central Agent Orchestrator connects the specialized agents into a unified diagnosis workflow.

Workflow:
1. Accepts a bug report.
2. Sends the report to the Triage Agent.
3. Sends available logs to the Log Analysis Agent.
4. Combines their outputs into shared diagnosis context.
5. Passes the shared context to the Root Cause Agent.
6. Passes the shared context to the Remediation Agent.
7. Passes the shared context to the Duplicate Detection Agent.
8. Collects and returns the results.

Error handling is implemented using a safe agent-call mechanism. If one agent fails, the remaining agents can continue executing.

### 2.4 Root Cause and Remediation Integration

The Root Cause Agent uses the submitted report, triage results, log analysis, and historical bug information to identify possible causes.

The Remediation Agent uses the available diagnosis context to recommend actionable troubleshooting and resolution steps.

Both agents also use historical bug retrieval through the RAG pipeline when relevant information is available.

### 2.5 Duplicate Bug Detection

The Duplicate Detection Agent compares submitted bug reports with historical bug records to identify potentially similar issues.

It uses the existing retrieval system to find relevant historical reports.

Similar historical bugs are references for investigation and are not guaranteed to provide the correct fix.

## 3. RAG Integration

The platform uses Retrieval-Augmented Generation (RAG) components to retrieve similar historical bug reports.

Implemented modules:
- `rag/chunking.py`
- `rag/embeddings.py`
- `rag/vector_store.py`
- `rag/retrieval.py`

**Dataset and indexing details:**
- Historical datasets: Eclipse, Mozilla, NetBeans, and OpenOffice.
- Combined historical bug records: 21,505.
- Embedding model: `all-MiniLM-L6-v2`.
- Embedding dimensions: 384.
- Vector database: ChromaDB.
- Collection name: `historical_bug_reports`.
- Retrieval: Top 3 similar results.

## 4. Validation and Testing

**Validation script:** `scripts/validate_agents.py`

A labelled test set containing 20 test cases was used to evaluate the agents.

The tests cover bug categories, severity levels, priorities, and log classifications.

### Validation Results

| Evaluation Metric | Accuracy |
|---|---:|
| Category Classification | 100% |
| Severity Classification | 90% |
| Priority Classification | 90% |
| Log Classification | 100% |

**Total test cases:** 20

The validation results indicate that the current implementation performs well on the prepared test cases. Severity and priority classification still have room for improvement.

Additional manual tests were conducted for Python and Java stack traces, HTTP status-code extraction, payment errors, and missing logs.

## 5. Error Handling

The following scenarios were tested:
- Bug reports without log information.
- Multiple bug submissions.
- Invalid or missing report input.
- Individual agent failures.
- Continued execution of other agents when one agent fails.

The orchestrator uses exception handling to prevent an individual agent failure from stopping the entire diagnosis workflow.

## 6. Limitations

- Classification currently relies mainly on keyword-based rules.
- Confidence scores are heuristic values and are not calibrated probabilities.
- Validation uses a relatively small, prepared test set of 20 cases.
- Historical bug records may contain incomplete information.
- Retrieved historical resolutions require manual verification before being applied.
- Accuracy on real-world, unseen bug reports may differ from the current test results.

## 7. Conclusion

Milestone 2 successfully implements the core multi-agent diagnosis workflow. The Triage Agent, Log Analysis Agent, Root Cause Agent, Remediation Agent, and Duplicate Detection Agent are integrated through a Central Agent Orchestrator.

The platform can analyze submitted bug reports, classify issues, extract technical information from logs, retrieve similar historical bugs, and provide possible remediation suggestions.

The validation results provide an initial assessment of the implemented agents. Further testing with larger and independent datasets can improve reliability and generalization.