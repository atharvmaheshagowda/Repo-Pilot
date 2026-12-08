from backend.app.repository.context_builder import build_repository_context


def test_build_repository_context(tmp_path):
    (tmp_path / "login.py").write_text(
        "class User:\n"
        "    def login(self):\n"
        "        pass\n",
        encoding="utf-8",
    )

    result = build_repository_context(
        str(tmp_path),
        "Login issue",
        "Login function is failing",
    )

    assert "summary" in result
    assert "relevant_files" in result
    assert len(result["relevant_files"]) > 0
