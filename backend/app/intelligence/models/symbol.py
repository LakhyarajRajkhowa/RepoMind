from pydantic import BaseModel, Field


class Symbol(BaseModel):
    name: str
    kind: str
    language: str
    file_path: str

    namespace: str | None = None
    parent_class: str | None = None
    base_classes: list[str] = Field(default_factory=list)

    return_type: str | None = None
    parameters: list[str] = Field(default_factory=list)
    access: str | None = None

    start_line: int
    end_line: int
    is_definition: bool = False