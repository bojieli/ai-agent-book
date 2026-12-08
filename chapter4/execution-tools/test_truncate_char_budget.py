"""Outputs over max_chars must shrink even when they have few lines.

A one-line minified JSON blob or ~80 long log lines exceed the 10000-char
threshold but fit within head_lines + tail_lines, so line truncation alone
kept every character in context.
"""
from execution_tools import truncate_and_persist


def test_single_huge_line_is_bounded():
    text = '{"rows": [' + ",".join(f'{{"id": {i}}}' for i in range(100_000)) + "]}"
    out, path = truncate_and_persist(text)
    assert path is not None
    with open(path, encoding="utf-8") as f:
        assert f.read() == text  # full output still persisted
    assert len(out) < 12_000
    assert out.startswith('{"rows": [{"id": 0}')


def test_few_long_lines_are_bounded():
    text = "\n".join(f"{i:03d} " + "x" * 400 for i in range(80))
    out, path = truncate_and_persist(text)
    assert path is not None
    assert len(out) < 12_000
    # Every line still appears, clipped, so head/tail structure is kept.
    for i in range(80):
        assert f"{i:03d} x" in out


def test_output_within_budget_is_unchanged():
    text = "\n".join("y" * 50 for _ in range(150))
    out, path = truncate_and_persist(text)
    assert path is None
    assert out == text
