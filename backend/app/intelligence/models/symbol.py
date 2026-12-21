from pydantic import BaseModel, Field


class Symbol(BaseModel):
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
