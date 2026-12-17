
from pathlib import Path
import json

from app.models.repository import FileInfo


# File extensions that contain readable text
TEXT_EXTENSIONS = {
    ".cpp", ".cc", ".c", ".h", ".hpp",
    ".py", ".js", ".ts", ".java", ".cs",
    ".glsl", ".vert", ".frag",
    ".json", ".yaml", ".yml", ".toml",
    ".ini", ".cmake",
    ".md", ".txt", ".rst",
}

# Generated or irrelevant directories
GENERATED_DIRS = {
    "bin", "obj", "build", "dist",
    "CMakeFiles", ".vs", ".git",
    ".venv", "__pycache__", "node_modules",
    ".repomind",
}

# Maximum file size: 1 MB
MAX_FILE_SIZE = 1024 * 1024


def should_index_file(file: FileInfo) -> bool:
    """Determine whether a file should be indexed."""

    path = Path(file.path)

    if file.extension.lower() not in TEXT_EXTENSIONS:
        return False

    if any(part in GENERATED_DIRS for part in path.parts):
        return False

    if file.size_bytes > MAX_FILE_SIZE:
        return False

    return True


def read_source_file(path: Path) -> str | None:
    """Read a text file safely."""

    try:
        return path.read_text(encoding="utf-8")

    except (UnicodeDecodeError, OSError):
        return None


def extract_repository_content(repository_root: Path) -> list[dict]:
    """Extract readable content from indexed repository files."""

    repository_root = repository_root.resolve()

    report_path = (
        repository_root
        / ".repomind"
        / "repository_report.json"
    )

    with report_path.open("r", encoding="utf-8") as f:
        report = json.load(f)

    extracted_files = []

    for file_data in report["files"]:

        file_info = FileInfo(**file_data)

        if not should_index_file(file_info):
            continue

        full_path = repository_root / file_info.path

        content = read_source_file(full_path)

        if content is None:
            continue

        if not content.strip():
            continue

        extracted_files.append({
            "path": file_info.path,
            "extension": file_info.extension,
            "language": file_info.language,
            "category": file_info.category,
            "content": content,
        })

    return extracted_files


def main():

    import argparse

    parser = argparse.ArgumentParser(
        description="RepoMind Content Extractor"
    )

    parser.add_argument(
        "repository",
        help="Path to the repository"
    )

    args = parser.parse_args()

    repository_root = Path(args.repository)

    extracted_files = extract_repository_content(repository_root)

    output_dir = repository_root / ".repomind"
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "extracted_content.json"

    with output_file.open("w", encoding="utf-8") as f:
        json.dump(extracted_files, f, indent=4)

    print(f"\nRepository: {repository_root.name}")
    print(f"Extracted files: {len(extracted_files)}")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    main()
