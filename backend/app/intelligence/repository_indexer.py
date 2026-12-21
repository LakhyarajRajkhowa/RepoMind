
import json
from pathlib import Path

from app.intelligence.parser import CppParser
from app.intelligence.symbol_extractor import SymbolExtractor


class RepositoryIndexer:

    SOURCE_EXTENSIONS = {
        ".cpp", ".cc", ".cxx",
        ".h", ".hpp", ".hh", ".hxx"
    }

    IGNORED_DIRS = {
        ".git", ".vs", "build", "bin", "obj",
        "cmakefiles", "node_modules", ".venv"
    }

    def __init__(self):
        self.parser = CppParser()
        self.extractor = SymbolExtractor()

    def index_repository(self, repository_path: str):

        root = Path(repository_path)
        repository_symbols = []

        for file_path in root.rglob("*"):

            if not file_path.is_file():
                continue

            if any(
                part.lower() in self.IGNORED_DIRS
                for part in file_path.relative_to(root).parts
            ):
                continue

            if file_path.suffix.lower() not in self.SOURCE_EXTENSIONS:
                continue

            try:
                tree = self.parser.parse_file(file_path)

                symbols = self.extractor.extract(tree.root_node)

                for symbol in symbols:
                    symbol["file"] = str(file_path.relative_to(root))

                repository_symbols.extend(symbols)

            except Exception as error:
                print(f"Failed to parse {file_path}: {error}")

        output_dir = root / ".repomind"
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / "repository_symbols.json"

        with output_file.open("w", encoding="utf-8") as file:
            json.dump(
                [symbol.model_dump() for symbol in repository_symbols],
                file,
                indent=4
            )
        return repository_symbols
