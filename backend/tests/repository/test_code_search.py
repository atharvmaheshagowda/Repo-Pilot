from backend.app.repository.code_search import search_relevant_code


def test_search_relevant_code(tmp_path):
    (tmp_path / "login.py").write_text(
        "def login_user():\n    print('login')\n",
        encoding="utf-8",
    )

    result = search_relevant_code(
        str(tmp_path),
        "Login issue",
        "Login function is failing",
        ["login.py"],
    )

    assert len(result) > 0
    assert result[0]["path"] == "login.py"
    assert result[0]["relevance_score"] > 0
