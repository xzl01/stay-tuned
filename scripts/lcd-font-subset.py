#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""
Build the two unicode-range subsets of the Fusion Pixel LCD font.

The full face is ~690 KB because it carries ~38 000 glyphs. The LCD only ever
shows short Chinese titles, so it is served as two frequency-ranked subsets
(the 3000 most common characters) with the complete font kept as a final
fallback face for rare glyphs.

Requires fonttools + brotli:

    python3 -m venv .venv-font && .venv-font/bin/pip install fonttools brotli
    .venv-font/bin/python scripts/lcd-font-subset.py

The script rewrites the two .woff2 files and prints the unicode-range strings
to paste into src/styles/base.css.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "public", "fonts", "fusion-pixel")
SOURCE = os.path.join(FONT_DIR, "fusion-pixel-12px-monospaced-zh_hans.otf.woff2")

# Always keep ASCII, CJK punctuation, full-width forms and the few symbols the
# LCD can print (middle dot, dashes, quotes, ellipsis, multiply, minus).
BASE = (
    list(range(0x20, 0x7F))
    + list(range(0x3000, 0x3040))
    + list(range(0xFF00, 0xFFF0))
    + [0xB7, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2013, 0xD7, 0x2212]
)


def read_chars(name):
    with open(os.path.join(ROOT, "scripts", name), encoding="utf-8") as handle:
        return [ch for ch in handle.read() if ch.strip()]


def to_ranges(codepoints):
    codepoints = sorted(set(codepoints))
    runs = []
    start = prev = codepoints[0]
    for point in codepoints[1:]:
        if point == prev + 1:
            prev = point
        else:
            runs.append((start, prev))
            start = point
        prev = point
    runs.append((start, prev))
    return ", ".join(
        f"U+{a:04X}" if a == b else f"U+{a:04X}-{b:04X}" for a, b in runs
    )


def main():
    common_1 = read_chars("lcd-font-common-1.txt")
    common_2 = read_chars("lcd-font-common-2.txt")
    plan = [
        ("fusion-pixel-12px-common.woff2", common_1),
        ("fusion-pixel-12px-extended.woff2", common_2),
    ]
    for filename, chars in plan:
        codepoints = sorted(set(BASE) | {ord(ch) for ch in chars})
        unicodes = ",".join(f"U+{point:04X}" for point in codepoints)
        out = os.path.join(FONT_DIR, filename)
        subprocess.run(
            [
                sys.executable, "-m", "fontTools.subset", SOURCE,
                f"--unicodes={unicodes}",
                "--flavor=woff2",
                f"--output-file={out}",
                "--layout-features=",
                "--no-hinting",
                "--desubroutinize",
            ],
            check=True,
        )
        print(f"{filename}: {len(codepoints)} codepoints, {os.path.getsize(out) // 1024} KB")
        # Publish the ranges exactly as the subset's cmap covers them, so the
        # unicode-range in base.css never claims a glyph the file lacks.
        from fontTools.ttLib import TTFont
        actual = sorted(TTFont(out).getBestCmap())
        ranges_file = os.path.join(ROOT, ".debug", f"lcd-range-{filename.replace('.woff2', '.txt')}")
        os.makedirs(os.path.dirname(ranges_file), exist_ok=True)
        with open(ranges_file, "w", encoding="utf-8") as handle:
            handle.write(to_ranges(actual))
        print("ranges written to", os.path.relpath(ranges_file, ROOT))


if __name__ == "__main__":
    main()
