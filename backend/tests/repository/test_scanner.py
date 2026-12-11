
from pathlib import Path

import pytest

from backend.app.repository.scanner import scan_repository


def test_scan_repository_finds_files(tmp_path):
    # Create sample files
    (tmp_path / "main.py").write_text(
        "print('Hello')",
        encoding="utf-8",
    )

    (tmp_path / "README.md").write_text(
        "Project documentation",
        encoding="utf-8",
    )

    # Run scanner
    result = scan_repository(str(tmp_path))

    # Verify results
    assert "main.py" in result
    assert "README.md" in result
    assert len(result) == 2


def test_scan_repository_ignores_git_folder(tmp_path):
    # Create a Git directory
    git_folder = tmp_path / ".git"
    git_folder.mkdir()

    (git_folder / "config").write_text(
        "test",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "print('Hello')",
        encoding="utf-8",
    )

    result = scan_repository(str(tmp_path))

    assert result == ["main.py"]


def test_scan_repository_invalid_path():
    with pytest.raises(FileNotFoundError):
        scan_repository("non_existing_repository")
