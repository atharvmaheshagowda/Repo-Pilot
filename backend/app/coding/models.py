from pydantic import BaseModel


class CodePatch(BaseModel):
    unified_diff: str
    explanation: str
    changed_files: list[str]