from pathlib import Path

import tree_sitter_cpp as tscpp
from tree_sitter import Language, Parser

from app.intelligence.extraction.symbol_extractor import SymbolExtractor
from app.intelligence.models.symbol import Symbol
from app.intelligence.parsers.base_parser import BaseParser


class CppParser(BaseParser):
    """Tree-sitter-backed C++ parser that emits common Symbol models."""

    def __init__(self):
        cpp_language = Language(tscpp.language())
        self.parser = Parser(cpp_language)
        self.symbol_extractor = SymbolExtractor()

    def parse_file(self, file_path: str | Path):
        path = Path(file_path)
        source_code = path.read_bytes()
        return self.parser.parse(source_code)

    def parse_source(self, source_code: str):
        """Parse an in-memory C++ source string (useful for tests)."""
        return self.parser.parse(source_code.encode("utf-8"))

    def extract_symbols(
        self,
        syntax_tree,
        file_path: str = "",
    ) -> list[Symbol]:
        return self.symbol_extractor.extract(
            syntax_tree.root_node,
            file_path,
        )
