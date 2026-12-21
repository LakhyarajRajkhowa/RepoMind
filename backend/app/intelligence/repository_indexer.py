import json
from pathlib import Path

from app.intelligence.extraction.relationship_extractor import CppRelationshipExtractor
from app.intelligence.models.relationship import Relationship
from app.intelligence.models.symbol import Symbol
from app.intelligence.parsers.cpp_parser import CppParser


class RepositoryIndexer:
    """Index source files, then build a repository-wide relationship graph."""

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
        self.relationship_extractor = CppRelationshipExtractor()

    def index_repository(self, repository_path: str) -> list[Symbol]:
        root = Path(repository_path).resolve()
        if not root.is_dir():
            raise ValueError(f"Invalid repository path: {root}")

        repository_symbols: list[Symbol] = []
        parsed_files: list[tuple[Path, str, object]] = []

        # First pass: parse every supported file and collect all symbols.
        # Relationships are extracted only after this pass so references can
        # resolve against symbols declared in other files.
        for file_path in root.rglob("*"):
            if not file_path.is_file():
                continue

            relative_path = file_path.relative_to(root)
            if any(part.lower() in self.IGNORED_DIRS for part in relative_path.parts):
                continue

            parser = self.parsers.get(file_path.suffix.lower())
            if parser is None:
                continue

            try:
                source_bytes = file_path.read_bytes()
                source_code = source_bytes.decode("utf-8", errors="replace")
                syntax_tree = parser.parse_source(source_code)
                relative_name = relative_path.as_posix()
                symbols = parser.extract_symbols(syntax_tree, relative_name)

                repository_symbols.extend(symbols)
                parsed_files.append((relative_path, source_code, syntax_tree.root_node))

            except (OSError, UnicodeError, ValueError) as error:
                print(f"Failed to parse {relative_path}: {error}")

        # Second pass: extract relationships using the complete symbol index.
        repository_relationships: list[Relationship] = []
        for relative_path, source_code, root_node in parsed_files:
            try:
                file_symbols = [
                    symbol for symbol in repository_symbols
                    if symbol.file_path == relative_path.as_posix()
                ]
                relationships = self.relationship_extractor.extract_file(
                    root_node=root_node,
                    file_path=relative_path.as_posix(),
                    source_code=source_code,
                    repository_root=root,
                    file_symbols=file_symbols,
                    all_symbols=repository_symbols,
                )
                repository_relationships.extend(relationships)
            except (OSError, UnicodeError, ValueError) as error:
                print(f"Failed to extract relationships from {relative_path}: {error}")

        output_dir = root / ".repomind"
        output_dir.mkdir(parents=True, exist_ok=True)

        symbols_file = output_dir / "repository_symbols.json"
        with symbols_file.open("w", encoding="utf-8") as file:
            json.dump(
                [symbol.model_dump() for symbol in repository_symbols],
                file,
                indent=4,
            )

        relationships_file = output_dir / "repository_relationships.json"
        with relationships_file.open("w", encoding="utf-8") as file:
            json.dump(
                [relationship.model_dump() for relationship in repository_relationships],
                file,
                indent=4,
            )

        print(f"Indexed {len(repository_symbols)} symbols.")
        print(f"Extracted {len(repository_relationships)} relationships.")
        print(f"Symbol index saved to: {symbols_file}")
        print(f"Relationship graph saved to: {relationships_file}")

        return repository_symbols
