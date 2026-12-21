import hashlib
import json

from pydantic import BaseModel, Field, model_validator


class Symbol(BaseModel):
    # Deterministic identifier used by relationships and graph storage.
    # Generated automatically when a Symbol is constructed.
    symbol_id: str | None = None

    name: str
    kind: str
    language: str
    file_path: str

    # Language-independent identity and containment.
    qualified_name: str | None = None
    namespace: str | None = None
    parent_class: str | None = None
    base_classes: list[str] = Field(default_factory=list)

    # Callable and data-member information.
    return_type: str | None = None
    data_type: str | None = None
    parameters: list[str] = Field(default_factory=list)
    access: str | None = None

    start_line: int
    end_line: int
    is_definition: bool = False

    @model_validator(mode="after")
    def assign_symbol_id(self):
        """Assign a reproducible ID when one was not supplied.

        The identity uses semantic details plus the source location. This
        distinguishes overloads and repeated declarations in one file while
        producing the same ID every time the same source is indexed.
        """
        if self.symbol_id:
            return self

        identity = {
            "language": self.language.lower(),
            "file_path": self.file_path.replace("\\", "/"),
            "qualified_name": self.qualified_name or self.name,
            "kind": self.kind,
            "parameters": self.parameters,
            "data_type": self.data_type,
            "return_type": self.return_type,
            "is_definition": self.is_definition,
            "start_line": self.start_line,
        }

        serialized = json.dumps(
            identity,
            sort_keys=True,
            separators=(",", ":"),
        )
        digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        self.symbol_id = f"sym_{digest[:24]}"
        return self
