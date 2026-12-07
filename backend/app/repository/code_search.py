
import re
from pathlib import Path


def extract_keywords(text: str) -> set[str]:
    """Extract meaningful keywords from text."""

    stop_words = {
        "the", "is", "are", "a", "an", "and", "or",
        "to", "in", "of", "for", "with", "when",
        "on", "this", "that", "it", "be", "by",
    }

    words = re.findall(r"[a-zA-Z_]+", text.lower())

    return {
        word for word in words
        if len(word) > 2 and word not in stop_words
    }


def search_relevant_code(
    repository_path: str,
    issue_title: str,
    issue_description: str,
    file_paths: list[str],
) -> list[dict]:
    """
    Search repository files for code relevant to an issue.
    """

    root = Path(repository_path)

    issue_text = f"{issue_title} {issue_description}"
    keywords = extract_keywords(issue_text)

    results = []

    for relative_path in file_paths:

        file_path = root / relative_path

        if not file_path.is_file():
            continue

        try:
            content = file_path.read_text(
                encoding="utf-8",
                errors="ignore",
            )
        except OSError:
            continue

        content_lower = content.lower()

        matched_keywords = [
            keyword for keyword in keywords
            if keyword in content_lower
        ]

        if matched_keywords:
            results.append({
                "path": relative_path,
                "relevant_keywords": matched_keywords,
                "relevance_score": len(matched_keywords),
                "code_snippet": content[:1000],
            })

    return sorted(
        results,
        key=lambda item: item["relevance_score"],
        reverse=True,
    )
