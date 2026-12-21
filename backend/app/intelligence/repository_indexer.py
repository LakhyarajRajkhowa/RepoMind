import json
from pathlib import Path

from app.intelligence.models.symbol import Symbol
from app.intelligence.parsers.cpp_parser import CppParser


class RepositoryIndexer:
    """Index supported source files into the common Symbol representation."""

    # C++ files only. C files need a separate C grammar/parser.
    SOURCE_EXTENSIONS = {
        ".cpp", ".cc", ".cxx",
        ".h", ".hpp", ".hh", ".hxx",
    }

    IGNORED_DIRS = {
        ".git", ".vs", "build", "bin", "obj",
        "cmakefiles", "node_modules", ".venv",
        "__pycache__", ".repomind",
    }

    def __init__(self):
        self.parsers = {
            extension: CppParser()
            for extension in self.SOURCE_EXTENSIONS
        }

    def index_repository(self, repository_path: str) -> list[Symbol]:
        root = Path(repository_path).resolve()

        if not root.is_dir():
            raise ValueError(f"Invalid repository path: {root}")

        repository_symbols: list[Symbol] = []

        for file_path in root.rglob("*"):
            if not file_path.is_file():
                continue

            relative_path = file_path.relative_to(root)

            if any(
                part.lower() in self.IGNORED_DIRS
                for part in relative_path.parts
            ):
                continue

            parser = self.parsers.get(file_path.suffix.lower())
            if parser is None:
                continue

            try:
                syntax_tree = parser.parse_file(file_path)
                symbols = parser.extract_symbols(
                    syntax_tree,
                    relative_path.as_posix(),
                )
                repository_symbols.extend(symbols)

            except (OSError, UnicodeError, ValueError) as error:
                print(f"Failed to parse {relative_path}: {error}")

        output_dir = root / ".repomind"
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / "repository_symbols.json"

        with output_file.open("w", encoding="utf-8") as file:
            json.dump(
                [symbol.model_dump() for symbol in repository_symbols],
                file,
                indent=4,
            )

        print(f"Indexed {len(repository_symbols)} symbols.")
        print(f"Symbol index saved to: {output_file}")

        return repository_symbols
