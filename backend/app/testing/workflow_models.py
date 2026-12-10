from pydantic import BaseModel, Field

from backend.app.coding.models import CodePatch
from backend.app.testing.models import TestResult


class CorrectionWorkflowResult(BaseModel):
    """Final result returned by the code generation and testing workflow."""

    success: bool

    attempts: int = Field(ge=0)

    final_patch: CodePatch | None = None

    test_result: TestResult | None = None

    explanation: str

    changed_files: list[str] = Field(default_factory=list)