
from abc import ABC, abstractmethod
from pathlib import Path

from app.intelligence.models.symbol import Symbol


class BaseParser(ABC):

    @abstractmethod
    def parse_file(self, file_path: str | Path):
        """Parse a source file into a syntax tree."""
        pass

    @abstractmethod
    def extract_symbols(
        self,
        syntax_tree,
        file_path: str
    ) -> list[Symbol]:
        """Convert a syntax tree into common Symbol objects."""
        pass
