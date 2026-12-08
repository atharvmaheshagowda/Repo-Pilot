
from collections import Counter
from pathlib import Path


# Maps file extensions to programming languages
LANGUAGE_EXTENSIONS = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".c": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".php": "PHP",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".dart": "Dart",
    ".sql": "SQL",
}


def detect_languages(file_paths: list[str]) -> dict[str, int]:
    """
    Detect programming languages based on file extensions.

    Args:
        file_paths: List of repository file paths.

    Returns:
        Dictionary containing language names and file counts.
    """

    language_counts = Counter()

    for file_path in file_paths:
        extension = Path(file_path).suffix.lower()

        language = LANGUAGE_EXTENSIONS.get(extension)

        if language:
            language_counts[language] += 1

    return dict(sorted(language_counts.items()))



def find_python_files(file_paths: list[str]) -> list[str]:
    """Return Python files while preserving their original order."""

    return [
        file_path
        for file_path in file_paths
        if Path(file_path).suffix.lower() == ".py"
    ]

    """
    Find all Python files in the repository.

    Args:
        file_paths: List of repository file paths.

    Returns:
        List of Python file paths.
    """

    return sorted(
        file_path
        for file_path in file_paths
        if Path(file_path).suffix.lower() == ".py"
    )
