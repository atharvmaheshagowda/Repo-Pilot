
import pytest
from pydantic import ValidationError

from app.coding.models import CodePatch


def test_valid_code_patch():
    patch = CodePatch(
        unified_diff="+++ app.py",
        explanation="Added validation",
        changed_files=["app.py"]
    )

    assert patch.explanation == "Added validation"
    assert patch.changed_files == ["app.py"]


def test_invalid_changed_files():
    with pytest.raises(ValidationError):
        CodePatch(
            unified_diff="+++ app.py",
            explanation="Added validation",
            changed_files="app.py"
        )

