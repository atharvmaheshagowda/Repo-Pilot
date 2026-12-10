
import subprocess

import pytest

from app.coding.patch_manager import (
    PatchError,
    validate_patch,
    apply_patch,
)


def test_valid_patch():
    patch = """--- a/app.py
+++ b/app.py
@@ -1,2 +1,2 @@
 def greet():
-    return "hello"
+    return "hello world"
"""

    result = validate_patch(patch)

    assert result == ["app.py"]


def test_empty_patch_rejected():
    with pytest.raises(PatchError):
        validate_patch("")


def test_unsafe_path_rejected():
    patch = """--- a/../outside.py
+++ b/../outside.py
@@ -1 +1 @@
-old
+new
"""

    with pytest.raises(PatchError):
        validate_patch(patch)


def test_invalid_diff_rejected():
    patch = """--- a/app.py
invalid header
"""

    with pytest.raises(PatchError):
        validate_patch(patch)


def test_patch_applied_successfully(tmp_path):
    # Create a temporary Git repository.
    subprocess.run(
        ["git", "init", "-q"],
        cwd=tmp_path,
        check=True,
    )

    subprocess.run(
        ["git", "config", "user.name", "RepoPilot Test"],
        cwd=tmp_path,
        check=True,
    )

    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=tmp_path,
        check=True,
    )

    # Create an original Python file.
    source_file = tmp_path / "app.py"
    source_file.write_text(
        'def greet():\n    return "hello"\n',
        encoding="utf-8",
    )

    subprocess.run(
        ["git", "add", "app.py"],
        cwd=tmp_path,
        check=True,
    )

    subprocess.run(
        ["git", "commit", "-m", "Initial commit", "-q"],
        cwd=tmp_path,
        check=True,
    )

    patch = """--- a/app.py
+++ b/app.py
@@ -1,2 +1,2 @@
 def greet():
-    return "hello"
+    return "hello world"
"""

    changed_files = apply_patch(str(tmp_path), patch)

    assert changed_files == ["app.py"]
    assert 'return "hello world"' in source_file.read_text(
        encoding="utf-8"
    )

