
from pathlib import Path


def scan_repository(repository_path: str) -> list[str]:
    """
    Scan a repository and return all file paths.

    Args:
        repository_path: Path to the repository directory.

    Returns:
        A list of file paths relative to the repository.
    """

    root = Path(repository_path)

    if not root.exists():
        raise FileNotFoundError(
            f"Repository does not exist: {repository_path}"
        )

    if not root.is_dir():
        raise NotADirectoryError(
            f"Not a directory: {repository_path}"
        )

    ignored_directories = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".pytest_cache",
    }

    files = []

    for path in root.rglob("*"):
        if any(part in ignored_directories for part in path.parts):
            continue

        if path.is_file():
            files.append(path.relative_to(root).as_posix())

    return sorted(files)
