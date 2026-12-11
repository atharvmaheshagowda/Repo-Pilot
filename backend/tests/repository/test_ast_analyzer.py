from backend.app.repository.ast_analyzer import analyze_python_file


def test_analyze_python_file(tmp_path):
    file = tmp_path / "sample.py"
    file.write_text(
        "class User:\n"
        "    def login(self, username):\n"
        "        pass\n"
        "\ndef register(name):\n"
        "    pass\n",
        encoding="utf-8",
    )

    result = analyze_python_file(str(file))

    assert result["classes"][0]["name"] == "User"
    assert result["classes"][0]["methods"][0]["name"] == "login"
    assert result["functions"][0]["name"] == "register"
