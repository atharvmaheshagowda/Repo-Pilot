from backend.app.repository.language_detector import (
    detect_languages,
    find_python_files,
)


def test_detect_languages():
    files = ["main.py", "app.py", "index.js", "App.ts"]

    result = detect_languages(files)

    assert result["Python"] == 2
    assert result["JavaScript"] == 1
    assert result["TypeScript"] == 1


def test_find_python_files():
    files = ["main.py", "index.js", "backend/app.py"]

    result = find_python_files(files)

    assert result == ["main.py", "backend/app.py"]
