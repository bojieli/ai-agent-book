import asyncio

from multilang_executor import LanguageExecutor


def test_empty_files_are_created(tmp_path):
    sandbox = tmp_path / "run"
    sandbox.mkdir()

    LanguageExecutor(workspace_dir=str(tmp_path))._write_files(
        str(sandbox),
        {"pkg/__init__.py": "", "input.txt": "", "IGNORE_THIS_FILE.txt": ""},
    )

    assert (sandbox / "pkg" / "__init__.py").read_text(encoding="utf-8") == ""
    assert (sandbox / "input.txt").read_text(encoding="utf-8") == ""
    assert not (sandbox / "IGNORE_THIS_FILE.txt").exists()


def test_code_can_open_an_empty_input_file(tmp_path):
    result = asyncio.run(
        LanguageExecutor(workspace_dir=str(tmp_path)).execute_code(
            "print(repr(open('input.txt').read()))",
            "python",
            timeout=30,
            files={"input.txt": ""},
        )
    )

    assert "FileNotFoundError" not in str(result)
    assert "''" in result["stdout"]
