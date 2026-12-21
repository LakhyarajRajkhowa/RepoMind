"""Backward-compatible import for the C++ parser.

New code should import CppParser from app.intelligence.parsers.cpp_parser.
"""

from app.intelligence.parsers.cpp_parser import CppParser

__all__ = ["CppParser"]
