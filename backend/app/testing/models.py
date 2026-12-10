from pydantic import BaseModel


class TestResult(BaseModel):
    __test__ = False

    """Structured result returned after executing repository tests."""

    passed: bool
    exit_code: int
    stdout: str = ""
    stderr: str = ""