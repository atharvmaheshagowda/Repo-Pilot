
import pytest
from pydantic import ValidationError

from app.coding.models import CodePatch


def test_valid_code_patch():
    patch = CodePatch(
        unified_diff="--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-old\n+new",
        explanation="Updated the application logic.",
        changed_files=["app.py"],
    )

    assert patch.explanation == "Updated the application logic."
    assert patch.changed_files == ["app.py"]


def test_empty_unified_diff():
    with pytest.raises(ValidationError):
        CodePatch(
            unified_diff="   ",
            explanation="Updated application logic.",
            changed_files=["app.py"],
        )


def test_empty_explanation():
    with pytest.raises(ValidationError):
        CodePatch(
            unified_diff="--- a/app.py\n+++ b/app.py",
            explanation="   ",
            changed_files=["app.py"],
        )


def test_invalid_changed_files_type():
    with pytest.raises(ValidationError):
        CodePatch(
            unified_diff="--- a/app.py\n+++ b/app.py",
            explanation="Updated application logic.",
            changed_files="app.py",
        )


def test_empty_changed_files():
    with pytest.raises(ValidationError):
        CodePatch(
            unified_diff="--- a/app.py\n+++ b/app.py",
            explanation="Updated application logic.",
            changed_files=[],
        )


@pytest.mark.parametrize(
    "file_path",
    [
        "../outside.py",
        "/etc/passwd",
        "C:/Windows/system.ini",
        "folder\\file.py",
        ".",
    ],
)
def test_unsafe_file_paths(file_path):
    with pytest.raises(ValidationError):
        CodePatch(
            unified_diff="--- a/app.py\n+++ b/app.py",
            explanation="Updated application logic.",
            changed_files=[file_path],
        )


def test_duplicate_changed_files():
    with pytest.raises(ValidationError):
        CodePatch(
            unified_diff="--- a/app.py\n+++ b/app.py",
            explanation="Updated application logic.",
            changed_files=["app.py", "app.py"],
        )
