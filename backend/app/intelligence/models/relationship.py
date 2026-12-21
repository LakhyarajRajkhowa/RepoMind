from typing import Literal

from pydantic import BaseModel, Field


RelationshipKind = Literal[
    "contains",
    "includes",
    "imports",
    "calls",
    "uses",
    "inherits",
    "implements",
    "owns",
    "links_to",
]

RelationshipResolution = Literal[
    "resolved",
    "unresolved",
    "inferred",
]


class Relationship(BaseModel):
    """A language-independent directed edge between two repository entities.

    Endpoints are stable IDs rather than display names because names can be
    duplicated (for example, overloaded functions or symbols in different
    namespaces/files). The indexer is responsible for assigning those IDs.
    """

    source_id: str = Field(min_length=1)
    target_id: str = Field(min_length=1)
    kind: RelationshipKind

    # Language of the syntax/evidence that produced this edge.
    language: str

    # Location of the evidence in the repository.
    file_path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)

    # Optional human-readable context for debugging and UI display.
    evidence: str | None = None

    # 1.0 means statically confirmed; lower values can represent uncertain
    # resolution or an explicitly inferred relationship.
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    resolution: RelationshipResolution = "resolved"
