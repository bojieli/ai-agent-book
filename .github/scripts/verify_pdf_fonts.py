#!/usr/bin/env python3
"""Verify that a Chinese PDF did not draw figure text in a Japanese font.

Guards against the macOS-runner regression where the intended Chinese font is
missing and the figure renderer silently falls back to Hiragino Sans, setting
Chinese figure text with Japanese glyph variants.

Figures in the CJK editions are now drawn as outlines at build time
(scripts/i18n/outline_svg.py), so the PDF embeds no figure font at all; the
outliner itself refuses to substitute a font when the figure's regional face
is missing. This check therefore verifies two things:

* the outlined figure copies the build used contain no live text, and
* the PDF carries no wholesale Hiragino fallback anywhere.

Usage: verify_pdf_fonts.py <pdf> [--outlined-dir DIR]
"""

import re
import sys
import zlib
from collections import Counter
from pathlib import Path

# A handful of Hiragino streams appear even in correct builds (rare glyphs the
# body fonts lack). A wholesale fallback produces 50+.
HIRAGINO_LIMIT = 20


def scan(path):
    data = open(path, "rb").read()
    hits = Counter()
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        try:
            decoded = zlib.decompress(data[start:end])
        except zlib.error:
            continue
        for name in (b"PingFang", b"Hiragino", b"Songti", b"Heiti", b"Noto"):
            if name in decoded:
                hits[name.decode()] += 1
    return hits


def check_outlined(directory):
    figures = sorted(Path(directory).glob("*.svg"))
    if not figures:
        return [f"no outlined figures in {directory}; did the build skip outline_svg.py?"]
    live = [f.name for f in figures if "<text" in f.read_text(encoding="utf-8")]
    if live:
        return [f"{len(live)} outlined figure(s) still contain live text: {', '.join(live[:5])}"]
    print(f"{directory}: {len(figures)} figures, all text outlined")
    return []


def main(argv):
    outlined = None
    if "--outlined-dir" in argv:
        index = argv.index("--outlined-dir")
        outlined = argv[index + 1]
        del argv[index:index + 2]
    errors = []
    for path in argv:
        hits = scan(path)
        print(f"{path}: {dict(hits)}")
        if hits["Hiragino"] > HIRAGINO_LIMIT:
            errors.append(f"{hits['Hiragino']} Hiragino streams (limit {HIRAGINO_LIMIT})"
                          " -- Japanese fallback font used for Chinese text")
    if outlined:
        errors += check_outlined(outlined)
    for error in errors:
        print(f"  ERROR: {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
