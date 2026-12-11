
from pydantic import BaseModel, Field


class IssueData(BaseModel):
    repository_url: str
    issue_number: int
    title: str
    description: str
    labels: list[str] = Field(default_factory=list)
    issue_url: str


class RelevantFile(BaseModel):
    path: str
    relevant_symbols: list[str] = Field(default_factory=list)
    code_snippet: str
    relevance_reason: str


class RepositoryContext(BaseModel):
    relevant_files: list[RelevantFile] = Field(default_factory=list)
    summary: str


class CodePatch(BaseModel):
    unified_diff: str
    explanation: str
    changed_files: list[str] = Field(default_factory=list)


class TestResult(BaseModel):
    passed: bool
    exit_code: int
    stdout: str = ""
    stderr: str = ""
