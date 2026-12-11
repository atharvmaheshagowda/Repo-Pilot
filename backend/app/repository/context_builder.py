
from pathlib import Path

from .scanner import scan_repository
from .language_detector import detect_languages
from .ast_analyzer import analyze_python_file
from .code_search import search_relevant_code


def build_repository_context(
    repository_path: str,
    issue_title: str,
    issue_description: str,
) -> dict:
    """
    Build structured repository context for a GitHub issue.
    """

    root = Path(repository_path)

    if not root.exists() or not root.is_dir():
        raise NotADirectoryError(
            f"Invalid repository directory: {repository_path}"
        )

    # 1. Scan repository files
    files = scan_repository(str(root))

    # 2. Detect programming languages
    languages = detect_languages(files)

    # 3. Search for relevant code
    search_results = search_relevant_code(
        str(root),
        issue_title,
        issue_description,
        files,
    )

    relevant_files = []

    # 4. Analyze relevant Python files
    for result in search_results[:10]:

        relative_path = result["path"]
        full_path = root / relative_path

        relevant_symbols = []

        if full_path.suffix.lower() == ".py":
            try:
                analysis = analyze_python_file(str(full_path))

                for class_info in analysis["classes"]:
                    relevant_symbols.append(
                        f"class {class_info['name']}"
                    )

                    for method in class_info["methods"]:
                        relevant_symbols.append(
                            f"{class_info['name']}.{method['name']}"
                        )

                for function in analysis["functions"]:
                    relevant_symbols.append(
                        function["name"]
                    )

            except (ValueError, OSError):
                pass

        relevant_files.append({
            "path": relative_path,
            "relevant_symbols": relevant_symbols,
            "code_snippet": result["code_snippet"],
            "relevance_reason": (
                "Matched issue keywords: "
                + ", ".join(result["relevant_keywords"])
            ),
        })

    # 5. Build repository summary
    language_summary = ", ".join(
        f"{name}: {count} files"
        for name, count in languages.items()
    )

    summary = (
        f"Repository contains {len(files)} files. "
        f"Detected languages: {language_summary or 'None detected'}. "
        f"Found {len(relevant_files)} relevant files."
    )

    # 6. Return structured repository context
    return {
        "summary": summary,
        "relevant_files": relevant_files,
    }
