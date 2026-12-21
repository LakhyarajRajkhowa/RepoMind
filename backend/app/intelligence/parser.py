
from pathlib import Path

import tree_sitter_cpp as tscpp
from tree_sitter import Language, Parser


class CppParser:
    def __init__(self):
        cpp_language = Language(tscpp.language())
        self.parser = Parser(cpp_language)

    def parse_file(self, file_path: str | Path):
        file_path = Path(file_path)

        source_code = file_path.read_bytes()
        syntax_tree = self.parser.parse(source_code)

        return syntax_tree

    def parse_source(self, source_code: str):
        source_bytes = source_code.encode("utf-8")
        syntax_tree = self.parser.parse(source_bytes)

        return syntax_tree
