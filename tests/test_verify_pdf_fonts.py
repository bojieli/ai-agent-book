"""Regression checks for the outlined CJK figure font gate (no TeX needed)."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import zlib

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/verify_pdf_fonts.py"
spec = importlib.util.spec_from_file_location("verify_pdf_fonts", SCRIPT)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


def pdf_with_font_names(path, names):
    # The gate scans zlib-compressed PDF streams, not the page tree, so this
    # minimal fixture exercises the same font detection without a PDF renderer.
    streams = [b"stream\n" + zlib.compress(name.encode()) + b"\nendstream\n"
               for name in names]
    path.write_bytes(b"%PDF-1.5\n" + b"".join(streams))
    return path


def test_outlined_figures_do_not_need_an_embedded_pingfang(tmp_path, capsys):
    pdf = pdf_with_font_names(tmp_path / "book.pdf", ["Songti", "Heiti"])
    directory = tmp_path / "outlined"
    directory.mkdir()
    (directory / "figure.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg">'
        '<g aria-label="Context"><path d="M0 0 L1 1"/></g></svg>'
    )
    assert verifier.main([str(pdf), "--outlined-dir", str(directory)]) == 0
    assert "all text outlined" in capsys.readouterr().out


@pytest.mark.parametrize("markup", [
    '<svg xmlns="http://www.w3.org/2000/svg"><text>Context</text></svg>',
    '<s:svg xmlns:s="http://www.w3.org/2000/svg"><s:text>Context</s:text></s:svg>',
    '<svg><g><tspan>Context</tspan></g></svg>',
])
def test_live_text_is_rejected_regardless_of_namespace(tmp_path, markup):
    (tmp_path / "figure.svg").write_text(markup)
    errors = verifier.check_outlined(tmp_path)
    assert len(errors) == 1
    assert "still contain live text" in errors[0]


def test_empty_directory_is_not_evidence_of_outlining(tmp_path):
    assert "no outlined figures" in verifier.check_outlined(tmp_path)[0]


def test_malformed_svg_fails_closed(tmp_path):
    (tmp_path / "broken.svg").write_text("<svg><g>")
    assert "cannot check outlined figure" in verifier.check_outlined(tmp_path)[0]


@pytest.mark.parametrize("count, expected", [(verifier.HIRAGINO_LIMIT, 0),
                                           (verifier.HIRAGINO_LIMIT + 1, 1)])
def test_hiragino_fallback_limit_is_preserved(tmp_path, count, expected):
    pdf = pdf_with_font_names(tmp_path / "book.pdf", ["Hiragino"] * count)
    assert verifier.main([str(pdf)]) == expected


def test_cli_requires_a_pdf():
    result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
    assert result.returncode == 2
    assert "required" in result.stderr


def test_cli_reports_missing_outlined_directory_argument(tmp_path):
    pdf = pdf_with_font_names(tmp_path / "book.pdf", [])
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(pdf), "--outlined-dir"],
        capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert "expected one argument" in result.stderr
