#!/usr/bin/env python3
"""Draw the text of translated CJK figures as outlines, for the PDF build.

Translated figures keep their labels as live ``<text>`` so they stay editable
(see svg_text.py). For the PDF that costs a lot in Japanese, Korean and
Traditional Chinese: pandoc converts each figure separately, and every
conversion embeds its own subset of Noto Sans CJK. A CJK CFF subset keeps the
font's 1,200-1,600 global subroutines however few glyphs it uses, so 114
figures carried about 226 copies, 13-44 MB of fonts per book. The Chinese
original avoids this by drawing figure text as outlines; this script does the
same for a translation, at build time, without touching the committed SVGs.

CJK text needs no shaping, so placing glyphs by their advance widths is exact.
The script refuses other scripts, and it fails rather than substitute a font:
if the figure's first font family is not installed, or a character is missing
from every family in its stack, the build stops instead of printing Chinese
labels in Japanese glyph forms.

Usage (from an edition directory, as build_pdf.sh does)::

    python3 ../scripts/i18n/outline_svg.py images/revised build/outlined/images/revised
"""
from __future__ import annotations

import argparse
import copy
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svg_text import font_file  # noqa: E402

SVG_NS = 'http://www.w3.org/2000/svg'
NS = f'{{{SVG_NS}}}'
ET.register_namespace('', SVG_NS)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')

GENERIC = {'serif', 'sans-serif', 'monospace', 'system-ui'}
# Last resort for single symbols CJK fonts lack (e.g. the superscript in Kᵀ),
# the same face the Latin editions' figures use.
SYMBOL_FALLBACK = ['DejaVu Sans']


class Face:
    """One installed font file, with what outlining needs from it."""

    def __init__(self, path: Path):
        self.path = path
        self.font = TTFont(path, lazy=True)
        self.cmap = self.font.getBestCmap()
        self.glyphs = self.font.getGlyphSet()
        self.hmtx = self.font['hmtx']
        self.upm = self.font['head'].unitsPerEm


_faces: dict[tuple[str, bool], Face | None] = {}


def face(family: str, bold: bool) -> Face | None:
    key = (family, bold)
    if key not in _faces:
        path = font_file(family, bold)
        _faces[key] = Face(path) if path else None
    return _faces[key]


_numbers: dict[Path, int] = {}


def face_number(chosen: Face) -> int:
    """A stable small number per font file, for deterministic glyph ids."""
    return _numbers.setdefault(chosen.path, len(_numbers))


def families(stack: str) -> list[str]:
    names = [name.strip().strip('"\'') for name in stack.replace('&quot;', '"').split(',')]
    return [name for name in names if name and name not in GENERIC]


def outline_file(source: Path, target: Path) -> int:
    root = ET.parse(source).getroot()
    defs = root.find(f'{NS}defs')
    if defs is None:
        defs = ET.Element(f'{NS}defs')
        root.insert(0, defs)
    used: set[str] = set()
    count = 0
    for parent in list(root.iter()):
        for index, node in reversed(list(enumerate(list(parent)))):
            if node.tag != f'{NS}text':
                continue
            if len(node):
                raise SystemExit(f'{source}: text with child elements is not supported')
            text = node.text or ''
            if not text.strip():
                parent.remove(node)
                continue
            stack = families(node.get('font-family', ''))
            if not stack:
                raise SystemExit(f'{source}: label "{text}" names no font family')
            bold = node.get('font-weight') in ('700', 'bold', '600', '800', '900')
            primary = face(stack[0], bold)
            if primary is None:
                raise SystemExit(
                    f'{source}: font "{stack[0]}" ({"bold" if bold else "regular"}) is not installed; '
                    'install it (see build-latest.yml) rather than let another CJK font stand in'
                )
            if re.search('[֐-ࣿ஀-௿]', text):
                raise SystemExit(f'{source}: "{text}" needs shaping; outline only CJK editions')

            size = float(node.get('font-size', 16))
            pieces = []
            width = 0.0
            for char in text:
                chosen = None
                for family in stack + SYMBOL_FALLBACK:
                    candidate = face(family, bold)
                    if candidate is not None and ord(char) in candidate.cmap:
                        chosen = candidate
                        break
                if chosen is None:
                    raise SystemExit(f'{source}: no installed font in {stack} has "{char}" (in "{text}")')
                glyph = chosen.cmap[ord(char)]
                scale = size / chosen.upm
                pieces.append((chosen, glyph, width, scale))
                width += chosen.hmtx[glyph][0] * scale

            x = float(node.get('x', 0))
            y = float(node.get('y', 0))
            anchor = node.get('text-anchor', 'start')
            if anchor == 'middle':
                x -= width / 2
            elif anchor == 'end':
                x -= width

            group = ET.Element(f'{NS}g', {
                'aria-label': text,
                'fill': node.get('fill', '#292929'),
            })
            for key in ('transform', 'opacity', 'fill-opacity'):
                if node.get(key):
                    group.set(key, node.get(key))
            for chosen, glyph, offset, scale in pieces:
                ident = f'o{face_number(chosen)}-' + re.sub(r'[^A-Za-z0-9_.-]', '_', glyph)
                if ident not in used:
                    pen = SVGPathPen(chosen.glyphs)
                    chosen.glyphs[glyph].draw(pen)
                    commands = pen.getCommands()
                    ET.SubElement(defs, f'{NS}path', {'id': ident, 'd': commands or 'M0 0'})
                    used.add(ident)
                ET.SubElement(group, f'{NS}use', {
                    'href': f'#{ident}',
                    'transform': f'translate({x + offset:.3f} {y:g}) scale({scale:.6g} {-scale:.6g})',
                })
            parent.remove(node)
            parent.insert(index, group)
            count += 1
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                      + ET.tostring(root, encoding='unicode') + '\n', encoding='utf-8')
    return count


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('source', type=Path, help='directory of translated SVG figures')
    parser.add_argument('target', type=Path, help='directory to write outlined copies to')
    args = parser.parse_args(argv)
    sources = sorted(args.source.glob('*.svg'))
    if not sources:
        raise SystemExit(f'no SVG figures in {args.source}')
    labels = 0
    for source in sources:
        labels += outline_file(source, args.target / source.name)
    for other in args.source.iterdir():
        if other.suffix != '.svg' and other.is_file():
            (args.target / other.name).write_bytes(other.read_bytes())
    print(f'outlined {labels} labels in {len(sources)} figures -> {args.target}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
