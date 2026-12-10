
from backend.app.coding.code_generator import generate_code_patch


def test_generate_code_patch_with_ollama():
    issue_data = {
        "title": "Validate username during login",
        "description": (
            "The login function accepts usernames containing "
            "only spaces. Reject empty or whitespace-only usernames."
        ),
    }

    repository_context = {
        "summary": "The repository contains a Python login module.",
        "relevant_files": [
            {
                "path": "login.py",
                "relevant_symbols": ["User.login"],
                "code_snippet": (
                    "class User:\n"
                    "    def login(self, username):\n"
                    "        return True\n"
                ),
                "relevance_reason": "Contains the login function.",
            }
        ],
    }

    patch = generate_code_patch(
        issue_data,
        repository_context,
    )

    assert patch.unified_diff.strip()
    assert patch.explanation.strip()
    assert "login.py" in patch.changed_files

    print("\nGenerated explanation:")
    print(patch.explanation)

    print("\nGenerated unified diff:")
    print(patch.unified_diff)
