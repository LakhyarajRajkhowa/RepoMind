
from pathlib import Path

import tree_sitter_cpp as tscpp
from tree_sitter import Language, Parser

from app.intelligence.parsers.base_parser import BaseParser
from app.intelligence.extraction.symbol_extractor import SymbolExtractor


class CppParser(BaseParser):

    def __init__(self):
        cpp_language = Language(tscpp.language())
        self.parser = Parser(cpp_language)
        self.symbol_extractor = SymbolExtractor()

    def parse_file(self, file_path: str | Path):
        file_path = Path(file_path)

        source_code = file_path.read_bytes()
        syntax_tree = self.parser.parse(source_code)

        return syntax_tree

    def extract_symbols(
        self,
        syntax_tree,
        file_path: str
    ):
        return self.symbol_extractor.extract(
            syntax_tree.root_node,
            file_path
        )
