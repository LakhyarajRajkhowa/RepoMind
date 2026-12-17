from pydantic import BaseModel, Field

class FileInfo(BaseModel):
    path: str
    extension: str
    language: str
    category: str
    size_bytes: int = Field(ge=0)


class RepositoryInfo(BaseModel):
    name: str
    root: str
    total_files: int = Field(ge=0)
    total_size_bytes: int = Field(ge=0)
    files: list[FileInfo]