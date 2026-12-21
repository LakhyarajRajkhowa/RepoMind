# RepoMind

An AI-powered repository understanding and codebase analysis assistant.

RepoMind aims to help developers understand codebases, explore software architecture, locate relevant code, and investigate bugs using static code analysis and AI-assisted explanations.

## Current Progress

### Phase 1: Repository Ingestion — Initial implementation complete

- Repository directory scanning
- File metadata and language classification
- Repository statistics
- Filtering of generated and irrelevant files
- Source code and documentation extraction
- Structured JSON output

### Phase 2: LLM Integration — Initial implementation complete

- Gemini API client
- Environment-based API key and model configuration

### Phase 3: Code Intelligence — In progress

- Tree-sitter C++ parsing
- Common Pydantic `Symbol` model
- Extraction of classes, structs, namespaces, functions and methods
- Function return types and parameters
- Declaration versus definition tracking
- Initial parser abstraction through `BaseParser`
- Repository symbol index saved to `.repomind/repository_symbols.json`

The current parser implementation supports C++ source/header extensions. Other language parsers and cross-language relationship analysis are planned; the common representation is intended to support them.

## Project Structure

```text
RepoMind/
├── backend/
│   ├── app/
│   │   ├── ingestion/
│   │   ├── intelligence/
│   │   │   ├── extraction/
│   │   │   ├── models/
│   │   │   ├── parsers/
│   │   │   └── repository_indexer.py
│   │   ├── llm/
│   │   └── models/
│   ├── test_parser.py
│   ├── test_indexer.py
│   └── requirements.txt
├── .gitignore
└── README.md
```

## Setup

From the repository root:

```bash
cd backend
py -m venv .venv
```

Activate the virtual environment and install dependencies:

```powershell
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

Create a `.env` file in `backend/`:

```env
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=your_supported_gemini_flash_model
```

Do not commit the `.env` file or expose your API key.

## Running the Intelligence Tests

Run from the `backend/` directory:

```powershell
py test_parser.py
py test_indexer.py
```

The repository indexer currently analyzes C++ files and writes its output to the target repository's `.repomind/repository_symbols.json`.

## Planned Work

- Complete the language-neutral intermediate representation
- Add Python and other language parser adapters
- Extract imports, calls, inheritance and other relationships
- Build a repository knowledge graph and module hierarchy
- Generate module summaries with Gemini
- Retrieve module-scoped code context for repository Q&A
- Build the interactive architecture explorer

## Initial Tech Stack

Python, Pydantic, Tree-sitter, Gemini API, and Git.
