import hashlib
import re
from pathlib import Path

from tree_sitter import Node

from app.intelligence.models.relationship import Relationship
from app.intelligence.models.symbol import Symbol


class CppRelationshipExtractor:
    """Extract conservative, source-backed relationships from C++ syntax trees."""

    CALLABLE_KINDS = {"function", "method", "constructor", "destructor"}
    TYPE_KINDS = {"class", "struct"}

    @staticmethod
    def _stable_id(prefix: str, value: str) -> str:
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
        return f"{prefix}_{digest[:24]}"

    @classmethod
    def file_id(cls, file_path: str) -> str:
        normalized = file_path.replace("\\", "/")
        return cls._stable_id("file", normalized)

    @staticmethod
    def _node_text(node: Node | None) -> str:
        return node.text.decode("utf-8", errors="replace") if node else ""

    @staticmethod
    def _line(node: Node) -> int:
        return node.start_point.row + 1

    @staticmethod
    def _qualified_parent(symbol: Symbol) -> str | None:
        name = symbol.qualified_name or ""
        return name.rsplit("::", 1)[0] if "::" in name else symbol.parent_class

    def extract_file(
        self,
        root_node: Node,
        file_path: str,
        source_code: str,
        repository_root: Path,
        file_symbols: list[Symbol],
        all_symbols: list[Symbol],
    ) -> list[Relationship]:
        relationships: list[Relationship] = []
        normalized_path = file_path.replace("\\", "/")
        file_entity_id = self.file_id(normalized_path)

        def add(
            source_id: str,
            target_id: str,
            kind: str,
            line: int,
            evidence: str,
            resolution: str = "resolved",
            confidence: float = 1.0,
        ) -> None:
            relationships.append(Relationship(
                source_id=source_id,
                target_id=target_id,
                kind=kind,
                language="cpp",
                file_path=normalized_path,
                start_line=max(1, line),
                end_line=max(1, line),
                evidence=evidence[:500] if evidence else None,
                resolution=resolution,
                confidence=confidence,
            ))

        by_name: dict[str, list[Symbol]] = {}
        by_qualified: dict[str, list[Symbol]] = {}
        for symbol in all_symbols:
            by_name.setdefault(symbol.name, []).append(symbol)
            if symbol.qualified_name:
                by_qualified.setdefault(symbol.qualified_name, []).append(symbol)

        def resolve_symbol(name: str, kinds: set[str] | None = None) -> Symbol | None:
            cleaned = name.strip().lstrip(":")
            candidates = by_qualified.get(cleaned, []) or by_name.get(cleaned.split("::")[-1], [])
            if kinds:
                candidates = [item for item in candidates if item.kind in kinds]
            # A declaration and definition can share a qualified name. Prefer
            # a definition, but never choose between genuinely distinct targets.
            unique = {item.symbol_id: item for item in candidates}
            candidates = list(unique.values())
            if len(candidates) == 1:
                return candidates[0]
            definitions = [item for item in candidates if item.is_definition]
            return definitions[0] if len(definitions) == 1 else None

        # 1. Class/struct containment and inheritance.
        class_symbols = [item for item in file_symbols if item.kind in self.TYPE_KINDS]
        for child in file_symbols:
            parent_name = self._qualified_parent(child)
            if parent_name:
                parent = resolve_symbol(parent_name, self.TYPE_KINDS)
                if parent and parent.symbol_id != child.symbol_id:
                    add(
                        parent.symbol_id, child.symbol_id, "contains",
                        child.start_line, f"{parent.qualified_name or parent.name} contains "
                        f"{child.qualified_name or child.name}",
                    )

        for class_symbol in class_symbols:
            for base_name in class_symbol.base_classes:
                base = resolve_symbol(base_name, self.TYPE_KINDS)
                target_id = (
                    base.symbol_id if base else
                    self._stable_id("unresolved", f"cpp:{base_name}")
                )
                add(
                    class_symbol.symbol_id, target_id, "inherits",
                    class_symbol.start_line, f"class declaration names base {base_name}",
                    "resolved" if base else "unresolved",
                    1.0 if base else 0.5,
                )

        # 2. Includes. File entities use deterministic IDs, so includes work
        # even when the included header contains no extractable declarations.
        include_pattern = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]')
        for line_number, line_text in enumerate(source_code.splitlines(), start=1):
            match = include_pattern.match(line_text)
            if not match:
                continue
            include_name = match.group(1).replace("\\", "/")
            candidates = [
                (repository_root / Path(normalized_path).parent / include_name).resolve(),
                (repository_root / include_name).resolve(),
            ]
            target_path = next((path for path in candidates if path.is_file()), None)
            if target_path is not None:
                try:
                    target_relative = target_path.relative_to(repository_root).as_posix()
                    target_id = self.file_id(target_relative)
                    resolution = "resolved"
                    confidence = 1.0
                except ValueError:
                    target_id = self._stable_id("external_file", include_name)
                    resolution = "unresolved"
                    confidence = 0.5
            else:
                target_id = self._stable_id("external_file", include_name)
                resolution = "unresolved"
                confidence = 0.5
            add(
                file_entity_id, target_id, "includes", line_number,
                line_text.strip(), resolution, confidence,
            )

        # Map a syntax node to the smallest enclosing indexed callable.
        callables = [item for item in file_symbols if item.kind in self.CALLABLE_KINDS]

        def enclosing_callable(node: Node) -> Symbol | None:
            line = self._line(node)
            candidates = [
                item for item in callables
                if item.start_line <= line <= item.end_line
            ]
            return min(candidates, key=lambda item: item.end_line - item.start_line) if candidates else None

        # 3. Calls and 4. uses. Calls are resolved by unique indexed name;
        # ambiguous or external calls are retained as unresolved edges.
        def walk(node: Node) -> None:
            if node.type == "call_expression":
                caller = enclosing_callable(node)
                function_node = node.child_by_field_name("function")
                raw_name = self._node_text(function_node).strip()
                simple_name = raw_name.split("::")[-1].split(".")[-1].split("->")[-1]
                if caller and simple_name:
                    # First try the fully qualified expression. For member
                    # expressions (obj->method / obj.method), fall back to
                    # the terminal name; resolve_symbol still rejects
                    # ambiguous matches instead of guessing.
                    target = resolve_symbol(raw_name, self.CALLABLE_KINDS)
                    if target is None and simple_name != raw_name:
                        target = resolve_symbol(simple_name, self.CALLABLE_KINDS)
                    target_id = (
                        target.symbol_id if target else
                        self._stable_id("unresolved", f"cpp-call:{raw_name}")
                    )
                    add(
                        caller.symbol_id, target_id, "calls", self._line(node),
                        self._node_text(node), "resolved" if target else "unresolved",
                        1.0 if target else 0.5,
                    )

            elif node.type == "identifier":
                caller = enclosing_callable(node)
                identifier = self._node_text(node)
                parent_type = node.parent.type if node.parent else ""
                # Do not turn function names, declaration names or type names
                # into generic uses edges.
                if caller and parent_type not in {
                    "call_expression", "function_declarator",
                    "field_identifier", "type_identifier",
                    "parameter_declaration", "declaration",
                }:
                    target = resolve_symbol(identifier, {"field"})
                    if target and target.symbol_id != caller.symbol_id:
                        add(
                            caller.symbol_id, target.symbol_id, "uses",
                            self._line(node), identifier,
                        )

            for child in node.named_children:
                walk(child)

        walk(root_node)

        # Deduplicate repeated syntax visits while preserving evidence location.
        unique: dict[tuple[str, str, str, str, int], Relationship] = {}
        for relationship in relationships:
            key = (
                relationship.source_id,
                relationship.target_id,
                relationship.kind,
                relationship.file_path,
                relationship.start_line,
            )
            unique.setdefault(key, relationship)

        return list(unique.values())
