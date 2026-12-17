
from pathlib import Path
from collections import Counter, defaultdict
from pydantic import BaseModel
import json
import argparse

from app.models.repository import FileInfo, RepositoryInfo


# Directories to skip while scanning
IGNORED_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    "node_modules",
    "build",
    "dist",
    ".idea",
    ".vs",
    ".repomind",
}


# Extension -> Language mapping
LANGUAGES = {
    ".cpp": "C++",
    ".cc": "C++",
    ".c": "C",
    ".h": "C/C++",
    ".hpp": "C++",
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".java": "Java",
    ".cs": "C#",
    ".glsl": "GLSL",
    ".vert": "GLSL",
    ".frag": "GLSL",
    ".rs": "Rust",
    ".go": "Go",
}


# File categories
FILE_CATEGORIES = {
    "source": {
        ".cpp", ".cc", ".c", ".h", ".hpp",
        ".py", ".js", ".ts", ".java", ".cs",
        ".glsl", ".vert", ".frag", ".rs", ".go",
    },

    "configuration": {
        ".json", ".yaml", ".yml", ".toml",
        ".ini", ".cmake",
    },

    "documentation": {
        ".md", ".txt", ".rst",
    },

    "binary_assets": {
        ".png", ".jpg", ".jpeg", ".bmp",
        ".fbx", ".obj", ".gltf", ".glb",
        ".wav", ".mp3", ".mp4", ".ogg",
    },
}


def classify_file(extension: str) -> str:
    """Determine the category of a file based on its extension."""

    for category, extensions in FILE_CATEGORIES.items():
        if extension in extensions:
            return category

    return "other"


def scan_repository(root: Path) -> tuple[RepositoryInfo, dict]:
    """Scan a repository and return validated repository information."""

    root = root.resolve()

    if not root.is_dir():
        raise ValueError(f"Invalid repository: {root}")

    files = []

    language_counts = Counter()
    extension_counts = Counter()
    category_counts = Counter()
    directory_counts = Counter()

    largest_files = []
    total_size = 0
    source_size = 0

    for file in root.rglob("*"):

        if not file.is_file():
            continue

        relative_path = file.relative_to(root)

        # Skip ignored directories
        if any(part in IGNORED_DIRS for part in relative_path.parts):
            continue

        extension = file.suffix.lower()
        size = file.stat().st_size

        language = LANGUAGES.get(extension, "Other")
        category = classify_file(extension)

        # Create validated Pydantic object
        file_info = FileInfo(
            path=relative_path.as_posix(),
            extension=extension,
            language=language,
            category=category,
            size_bytes=size,
        )

        files.append(file_info)

        # Update statistics
        extension_counts[extension or "[no extension]"] += 1
        language_counts[language] += 1
        category_counts[category] += 1
        directory_counts[relative_path.parent.as_posix()] += 1

        total_size += size

        if category == "source":
            source_size += size

        largest_files.append({
            "path": relative_path.as_posix(),
            "size_bytes": size,
        })

    # Find five largest files
    largest_files.sort(
        key=lambda item: item["size_bytes"],
        reverse=True
    )

    largest_files = largest_files[:5]

    # Construct validated repository model
    report = RepositoryInfo(
        name=root.name,
        root=str(root),
        total_files=len(files),
        total_size_bytes=total_size,
        files=files,
    )

    # Additional statistics
    statistics = {
        "languages": dict(language_counts.most_common()),
        "extensions": dict(extension_counts.most_common()),
        "categories": dict(category_counts.most_common()),
        "directory_counts": dict(directory_counts.most_common()),
        "largest_files": largest_files,
        "source_code_size_bytes": source_size,
    }

    return report, statistics


def main():

    parser = argparse.ArgumentParser(
        description="RepoMind Repository Scanner"
    )

    parser.add_argument(
        "repository",
        help="Path to the repository"
    )

    args = parser.parse_args()

    report, statistics = scan_repository(
        Path(args.repository)
    )

    output_dir = Path(args.repository).resolve() / ".repomind"
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "repository_report.json"

    # Convert Pydantic model into a dictionary
    output_data = {
        **report.model_dump(),
        "statistics": statistics,
    }

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(output_data, file, indent=4)

    print(f"\nRepository: {report.name}")
    print(f"Total files: {report.total_files}")
    print(f"Total size: {report.total_size_bytes:,} bytes")
    print(f"Source size: {statistics['source_code_size_bytes']:,} bytes")

    print("\nLanguages:")
    for language, count in statistics["languages"].items():
        print(f"  {language}: {count}")

    print("\nCategories:")
    for category, count in statistics["categories"].items():
        print(f"  {category}: {count}")

    print("\nFive largest files:")
    for item in statistics["largest_files"]:
        print(f"  {item['path']} - {item['size_bytes']:,} bytes")

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()
