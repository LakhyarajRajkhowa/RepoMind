from tree_sitter import Node

from app.intelligence.models.symbol import Symbol


class SymbolExtractor:
    """Extract C++ declarations into RepoMind's language-neutral Symbol model."""

    def extract(self, root_node: Node, file_path: str = "") -> list[Symbol]:
        symbols: list[Symbol] = []

        def text(node: Node | None) -> str | None:
            return node.text.decode("utf-8") if node is not None else None

        def find_function_declarator(node: Node | None) -> Node | None:
            if node is None:
                return None
            if node.type == "function_declarator":
                return node
            for child in node.named_children:
                found = find_function_declarator(child)
                if found is not None:
                    return found
            return None

        def declarator_name(node: Node | None) -> str | None:
            """Find the declared identifier through pointer/reference/array wrappers."""
            if node is None:
                return None
            if node.type in {
                "identifier", "field_identifier", "qualified_identifier",
                "operator_name", "destructor_name",
            }:
                return text(node)

            inner = node.child_by_field_name("declarator")
            if inner is not None:
                found = declarator_name(inner)
                if found:
                    return found

            # Some grammar forms (notably qualified/operator declarators)
            # do not expose a declarator field, so inspect named children.
            for child in node.named_children:
                found = declarator_name(child)
                if found:
                    return found
            return None

        def function_parameters(function_node: Node) -> list[str]:
            parameter_list = function_node.child_by_field_name("parameters")
            if parameter_list is None:
                return []
            return [
                text(child) or ""
                for child in parameter_list.named_children
                if child.type in {"parameter_declaration", "optional_parameter_declaration"}
            ]

        def qualified_name(name: str, namespace: str | None,
                           class_path: tuple[str, ...]) -> str:
            if "::" in name:
                return name.lstrip(":")
            parts = ([namespace] if namespace else []) + list(class_path) + [name]
            return "::".join(part for part in parts if part)

        def add_class(node: Node, namespace: str | None,
                      class_path: tuple[str, ...]) -> None:
            name_node = node.child_by_field_name("name")
            class_name = text(name_node)
            if not class_name:
                return

            kind = "class" if node.type == "class_specifier" else "struct"
            bases: list[str] = []
            base_clause = next(
                (child for child in node.named_children
                 if child.type == "base_class_clause"),
                None,
            )
            if base_clause is not None:
                for child in base_clause.named_children:
                    if child.type in {
                        "type_identifier", "qualified_identifier",
                        "template_type",
                    }:
                        bases.append(text(child) or "")

            symbols.append(Symbol(
                name=class_name,
                kind=kind,
                language="cpp",
                file_path=file_path,
                qualified_name=qualified_name(class_name, namespace, class_path),
                namespace=namespace,
                parent_class=class_path[-1] if class_path else None,
                base_classes=bases,
                start_line=node.start_point.row + 1,
                end_line=node.end_point.row + 1,
                is_definition=True,
            ))

            next_path = class_path + (class_name,)
            body = node.child_by_field_name("body")
            if body is None:
                return

            # C++ defaults: class members are private; struct members are public.
            current_access = "private" if kind == "class" else "public"
            for child in body.named_children:
                if child.type == "access_specifier":
                    current_access = (text(child) or "").replace(":", "").strip()
                    continue
                visit(child, namespace, next_path, current_access)

        def add_declaration(node: Node, namespace: str | None,
                            class_path: tuple[str, ...],
                            access: str | None) -> None:
            declarator = node.child_by_field_name("declarator")
            if declarator is None:
                return

            function_node = find_function_declarator(declarator)
            if function_node is not None:
                name_node = function_node.child_by_field_name("declarator")
                raw_name = declarator_name(name_node)
                if not raw_name:
                    return

                parts = raw_name.lstrip(":").split("::")
                name = parts[-1]
                owner = parts[-2] if len(parts) > 1 else (
                    class_path[-1] if class_path else None
                )
                if name.startswith("~"):
                    kind = "destructor"
                elif owner and name == owner:
                    kind = "constructor"
                else:
                    kind = "method" if owner else "function"

                symbols.append(Symbol(
                    name=name,
                    kind=kind,
                    language="cpp",
                    file_path=file_path,
                    qualified_name=qualified_name(
                        raw_name, namespace,
                        class_path if "::" not in raw_name else (),
                    ),
                    namespace=namespace,
                    parent_class=owner,
                    return_type=text(node.child_by_field_name("type")),
                    parameters=function_parameters(function_node),
                    access=access,
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                    is_definition=node.type == "function_definition",
                ))
                return

            # A field_declaration without a function_declarator is a data member.
            if node.type != "field_declaration" or not class_path:
                return

            # Handle the common single-declarator form, including pointers,
            # references, arrays and initialized fields.
            field_name = declarator_name(declarator)
            if not field_name:
                return

            symbols.append(Symbol(
                name=field_name,
                kind="field",
                language="cpp",
                file_path=file_path,
                qualified_name=qualified_name(field_name, namespace, class_path),
                namespace=namespace,
                parent_class=class_path[-1],
                data_type=text(node.child_by_field_name("type")),
                access=access,
                start_line=node.start_point.row + 1,
                end_line=node.end_point.row + 1,
                is_definition=True,
            ))

        def visit(node: Node, namespace: str | None = None,
                  class_path: tuple[str, ...] = (),
                  access: str | None = None) -> None:
            if node.type == "namespace_definition":
                name = text(node.child_by_field_name("name"))
                current_namespace = (
                    f"{namespace}::{name}" if namespace and name
                    else name or namespace
                )
                body = node.child_by_field_name("body")
                if body is not None:
                    for child in body.named_children:
                        visit(child, current_namespace, class_path, access)
                return

            if node.type in {"class_specifier", "struct_specifier"}:
                add_class(node, namespace, class_path)
                return

            if node.type in {"function_definition", "declaration", "field_declaration"}:
                add_declaration(node, namespace, class_path, access)

            for child in node.named_children:
                visit(child, namespace, class_path, access)

        visit(root_node)
        return symbols
