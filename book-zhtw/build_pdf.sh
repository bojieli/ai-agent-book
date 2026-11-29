#!/bin/bash
# Build the complete book as a single PDF (ElegantBook design, teal/cyan theme).
# Requirements: pandoc, xelatex, ElegantBook class, rsvg-convert (librsvg),
#               fonts: Songti SC / Heiti SC (ctex), Menlo, Arial Unicode MS
# Usage: cd book-zhtw && bash build_pdf.sh
# Note: chapter/section numbers come from the document class; source headings
#       carry no manual numbers (see git history for the de-numbering pass).

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

OUT="深入理解-AI-Agent-李博杰-v3.0-zhtw.pdf"
CHAPTERS=(
    introduction.zhtw.md
    chapter1.zhtw.md
    chapter2.zhtw.md
    chapter3.zhtw.md
    chapter4.zhtw.md
    chapter5.zhtw.md
    chapter6.zhtw.md
    chapter7.zhtw.md
    chapter8.zhtw.md
    chapter9.zhtw.md
    chapter10.zhtw.md
    afterword.zhtw.md
    reference-answers.zhtw.md
)

# Verify all chapters exist
for ch in "${CHAPTERS[@]}"; do
    if [ ! -f "$ch" ]; then
        echo "Error: $ch not found" >&2
        exit 1
    fi
done

echo "Building PDF from ${#CHAPTERS[@]} files..."

# ── Figures: draw label text as outlines for the PDF ───────────────────────
# Each figure is converted separately, and each conversion would embed its own
# subset of Noto Sans CJK; CJK subsets keep the font's shared subroutines, so
# 114 figures added 13–44 MB of duplicate fonts. The committed SVGs keep live
# text for editing; the PDF reads outlined copies from build/outlined first.
FIGURE_PYTHON="${BOOK_PYTHON:-python3}"
if ! "$FIGURE_PYTHON" -c 'import fontTools' 2>/dev/null; then
    echo "Error: fontTools is required to outline figure text (pip install fonttools," >&2
    echo "       or point BOOK_PYTHON at a Python that has it)" >&2
    exit 1
fi
rm -rf build/outlined
"$FIGURE_PYTHON" ../scripts/i18n/outline_svg.py images/revised build/outlined/images/revised

pandoc "${CHAPTERS[@]}" \
    --resource-path="build/outlined:." \
    -o "$OUT" \
    --from markdown+lists_without_preceding_blankline \
    --pdf-engine=xelatex \
    --lua-filter=crossref.lua \
    --lua-filter=experiment_box.lua \
    --toc \
    --toc-depth=3 \
    --number-sections \
    -V documentclass=elegantbook \
    -V classoption=lang=cn \
    -V classoption=nofont \
    -V classoption=cyan \
    -V classoption=device=normal \
    -V author="李博杰" \
    --metadata title-meta="深入理解 AI Agent：設計原理與工程實踐" \
    --metadata author-meta="李博杰" \
    -H preamble.tex \
    --include-before-body=cover.tex \
    --highlight-style=kate \
    --columns=80 \
    2>&1

if [ -f "$OUT" ]; then
    SIZE=$(du -h "$OUT" | cut -f1)
    PAGES=$(python3 -c "
import subprocess, re
r = subprocess.run(['pdfinfo', '$OUT'], capture_output=True, text=True)
m = re.search(r'Pages:\s+(\d+)', r.stdout)
print(m.group(1) if m else '?')
" 2>/dev/null || echo "?")
    echo ""
    echo "Done: $OUT ($SIZE, $PAGES pages)"
else
    echo "Error: PDF generation failed" >&2
    exit 1
fi
