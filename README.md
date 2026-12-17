# RepoMind

An AI-powered repository understanding and codebase analysis assistant.

RepoMind aims to help developers understand large codebases, explore software architecture, locate relevant code, and investigate bugs using AI.

## Current Progress

### Phase 1: Repository Ingestion — Completed

Implemented the initial repository ingestion pipeline.

**Features:**
- Repository directory scanning
- File metadata extraction
- Programming language and file type classification
- Repository statistics generation
- Pydantic-based data models
- Filtering of generated and irrelevant files
- Source code and documentation extraction
- Structured JSON output

## Project Structure

```text
RepoMind/
├── backend/
│   ├── app/
│   │   ├── ingestion/
│   │   │   ├── scanner.py
│   │   │   └── extractor.py
│   │   └── models/
│   │       └── repository.py
│   └── requirements.txt
├── .gitignore
└── README.md
```

## Running Phase 1

Navigate to the backend directory:

```bash
cd backend
```

Run the repository scanner:

```bash
py -m app.ingestion.scanner "PATH_TO_REPOSITORY"
```

Run the content extractor:

```bash
py -m app.ingestion.extractor "PATH_TO_REPOSITORY"
```

The generated ingestion data is stored in the target repository's `.repomind/` directory.

## Upcoming Phases

- Phase 2: LLM Integration
- Phase 3: Code Chunking and Embeddings
- Phase 4: Retrieval-Augmented Generation (RAG)
- Phase 5: Code Intelligence
- Phase 6: Agentic AI
- Phase 7: Frontend and Deployment

## Tech Stack

Python, Pydantic, Git, OpenAI API (planned).