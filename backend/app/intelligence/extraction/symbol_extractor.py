
from tree_sitter import Node

from app.intelligence.models.symbol import Symbol


class SymbolExtractor:

    def extract(self, root_node: Node, file_path: str = "") -> list[Symbol]:
        symbols = []

        # --------------------------------------------------
        # Helper: Get source text from a Tree-sitter node
        # --------------------------------------------------
        def get_text(node):
            return node.text.decode("utf-8")

        # --------------------------------------------------
        # Helper: Find function_declarator recursively
        # --------------------------------------------------
        def find_function_declarator(node):
            if node is None:
                return None

            if node.type == "function_declarator":
                return node

            for child in node.named_children:
                result = find_function_declarator(child)

                if result:
                    return result

            return None

        # --------------------------------------------------
        # Helper: Extract function name
        # --------------------------------------------------
        def get_function_name(node):
            if node is None:
                return None

            if node.type in {
                "identifier",
                "field_identifier",
                "qualified_identifier",
                "destructor_name",
                "operator_name",
            }:
                return get_text(node)

            declarator = node.child_by_field_name("declarator")

            if declarator:
                result = get_function_name(declarator)

                if result:
                    return result

            for child in node.named_children:
                result = get_function_name(child)

                if result:
                    return result

            return None

        # --------------------------------------------------
        # Helper: Extract function parameters
        # --------------------------------------------------
        def get_parameters(function_declarator):
            parameters = []

            parameter_list = function_declarator.child_by_field_name(
                "parameters"
            )

            if parameter_list is None:
                return parameters

            for child in parameter_list.named_children:
                if child.type == "parameter_declaration":
                    parameters.append(get_text(child))

            return parameters

        # --------------------------------------------------
        # Helper: Extract function return type
        # --------------------------------------------------
        def get_return_type(node):
            type_node = node.child_by_field_name("type")

            if type_node:
                return get_text(type_node)

            return None

        # --------------------------------------------------
        # Main recursive traversal
        # --------------------------------------------------
        def traverse(node, namespace=None, parent_class=None):

            current_namespace = namespace
            current_class = parent_class

            # ----------------------------------------------
            # Namespace extraction
            # ----------------------------------------------
            if node.type == "namespace_definition":

                name_node = node.child_by_field_name("name")

                if name_node:
                    name = get_text(name_node)

                    current_namespace = (
                        f"{namespace}::{name}"
                        if namespace
                        else name
                    )

            # ----------------------------------------------
            # Class and struct extraction
            # ----------------------------------------------
            if node.type in {
                "class_specifier",
                "struct_specifier",
            }:

                name_node = node.child_by_field_name("name")

                if name_node:

                    class_name = get_text(name_node)
                    base_classes = []

                    base_clause = next(
                        (
                            child
                            for child in node.named_children
                            if child.type == "base_class_clause"
                        ),
                        None,
                    )

                    if base_clause:

                        for child in base_clause.named_children:

                            if child.type in {
                                "type_identifier",
                                "qualified_identifier",
                            }:
                                base_classes.append(get_text(child))

                    symbols.append(
                        Symbol(
                            name=class_name,
                            kind=(
                                "class"
                                if node.type == "class_specifier"
                                else "struct"
                            ),
                            language="cpp",
                            file_path=file_path,
                            namespace=current_namespace,
                            base_classes=base_classes,
                            start_line=node.start_point.row + 1,
                            end_line=node.end_point.row + 1,
                            is_definition=True,
                        )
                    )

                    current_class = class_name

            # ----------------------------------------------
            # Function declarations and definitions
            # ----------------------------------------------
            if node.type in {
                "function_definition",
                "declaration",
                "field_declaration",
            }:

                declarator = node.child_by_field_name("declarator")

                function_declarator = find_function_declarator(
                    declarator
                )

                if function_declarator:

                    name_node = function_declarator.child_by_field_name(
                        "declarator"
                    )

                    name = get_function_name(name_node)

                    parameters = get_parameters(function_declarator)
                    return_type = get_return_type(node)

                    if name:

                        parts = name.split("::")

                        function_name = parts[-1]

                        owner_class = (
                            parts[-2]
                            if len(parts) > 1
                            else current_class
                        )

                        if function_name.startswith("~"):
                            kind = "destructor"

                        elif (
                            owner_class
                            and function_name == owner_class
                        ):
                            kind = "constructor"

                        elif owner_class:
                            kind = "method"

                        else:
                            kind = "function"

                        symbols.append(
                            Symbol(
                                name=function_name,
                                kind=kind,
                                language="cpp",
                                file_path=file_path,
                                namespace=current_namespace,
                                parent_class=owner_class,
                                return_type=return_type,
                                parameters=parameters,
                                access=None,
                                start_line=node.start_point.row + 1,
                                end_line=node.end_point.row + 1,
                                is_definition=(
                                    node.type == "function_definition"
                                ),
                            )
                        )

            # ----------------------------------------------
            # Traverse child nodes
            # ----------------------------------------------
            for child in node.named_children:
                traverse(
                    child,
                    current_namespace,
                    current_class,
                )

        # Start traversal
        traverse(root_node)

        return symbols
