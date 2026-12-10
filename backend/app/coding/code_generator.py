
import json
import urllib.error
import urllib.request

from backend.app.coding.models import CodePatch


OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "qwen3:4b"


class CodeGenerationError(Exception):
    """Raised when code generation fails."""


def _to_dict(data):
    """Convert a Pydantic model or dictionary into a dictionary."""

    if isinstance(data, dict):
        return data

    if hasattr(data, "model_dump"):
        return data.model_dump()

    if hasattr(data, "dict"):
        return data.dict()

    raise CodeGenerationError(
        "Input must be a dictionary or Pydantic model."
    )


def build_code_prompt(issue_data, repository_context):
    """Build a focused prompt for generating a repository code patch."""

    issue = _to_dict(issue_data)
    context = _to_dict(repository_context)

    return f"""
You are an expert Python software engineer.

Your job is to FIX the GitHub issue by modifying the existing source code.

GITHUB ISSUE:
Title: {issue.get("title", "")}

Description:
{issue.get("description", "")}

REPOSITORY CONTEXT:
{json.dumps(context, indent=2)}

REQUIREMENTS:
1. Identify the exact function or class that needs modification.
2. Generate an actual code change that addresses the issue.
3. Use only files and source code provided in the repository context.
4. Preserve existing functionality wherever possible.
5. Do not invent files or dependencies.
6. Generate a valid unified Git diff.
7. Include a complete explanation of the fix.
8. Include every modified file in changed_files.
9. Do not return an empty diff when the supplied source code
   is sufficient to implement the requested fix.
10. Return an empty diff only when the necessary source code
    is genuinely missing or the issue cannot be safely addressed.

DIFF FORMAT:
Use standard unified diff headers:
--- a/path/to/file.py
+++ b/path/to/file.py
@@ ...

IMPORTANT:
- The diff must contain actual removed and added source lines.
- Use the exact file paths from the repository context.
- Do not return a hypothetical example.
- Do not include Markdown code fences.

Return only this JSON structure:

{{
    "unified_diff": "the complete unified diff",
    "explanation": "explain the actual code changes",
    "changed_files": ["path/to/file.py"]
}}
"""


def generate_code_patch(
    issue_data,
    repository_context,
    model=DEFAULT_MODEL,
):
    """Generate a structured code patch using Ollama."""

    prompt = build_code_prompt(
        issue_data,
        repository_context,
    )

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "format": "json",
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.1,
            "num_predict": 2048,
        },
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=300,
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        details = error.read().decode(
            "utf-8",
            errors="replace",
        )

        raise CodeGenerationError(
            f"Ollama returned HTTP {error.code}: {details}"
        ) from error

    except urllib.error.URLError as error:
        raise CodeGenerationError(
            "Could not connect to Ollama. "
            "Make sure Ollama is running."
        ) from error

    except TimeoutError as error:
        raise CodeGenerationError(
            "Ollama took too long to generate a response."
        ) from error

    try:
        content = result["message"]["content"]

        generated_data = json.loads(content)

        patch = CodePatch(**generated_data)

    except (KeyError, ValueError, TypeError) as error:
        raise CodeGenerationError(
            f"Invalid response received from Ollama: {error}"
        ) from error

    if not patch.unified_diff.strip():
        raise CodeGenerationError(
            "No reliable code fix was generated: "
            f"{patch.explanation}"
        )

    return patch
