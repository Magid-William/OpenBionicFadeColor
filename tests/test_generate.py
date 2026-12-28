"""Tests for the markdown/SVG generator (pipeline.generate).

Run with:  python -m unittest discover -s tests -v
The shaping tests use the built web font in build/fonts and skip when
uharfbuzz or the built font is unavailable.
"""

import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from pipeline.generate import (  # noqa: E402
    DEFAULT_FONT,
    ShapedGlyph,
    glyphs_to_markdown,
    shape_line,
    text_to_markdown,
    text_to_svg,
)

HAVE_FONT = DEFAULT_FONT.exists()
try:
    import uharfbuzz  # noqa: F401

    HAVE_HB = True
except ImportError:
    HAVE_HB = False

SAMPLE = (
    "the quick brown fox jumps over the lazy dog\n"
    "internationalization is a virtue knight walk sign psychology"
)
SAMPLE_MARKDOWN = (
    "**t**h*e* **qui**ck **bro**wn **f**ox **jum**ps **ov**er "
    "**t**h*e* **la**zy **d**og\n"
    "**internatio**nalization **i**s **a** **vir**tu*e* *k***ni***gh*t "
    "**wa***l*k **si***g*n *p***sych**ology"
)


def glyph(char, kind):
    return ShapedGlyph(char=char, glyph_name=char, kind=kind)


class MarkdownRunsTest(unittest.TestCase):
    def test_runs_group_by_kind(self):
        line = [glyph("k", "dim"), glyph("n", "bold"), glyph("i", "bold"),
                glyph("g", "dim"), glyph("h", "dim"), glyph("t", "plain")]
        self.assertEqual(glyphs_to_markdown(line), "*k***ni***gh*t")

    def test_markdown_significant_chars_escaped(self):
        line = [glyph("*", "plain"), glyph("a", "bold")]
        self.assertEqual(glyphs_to_markdown(line), "\\***a**")


@unittest.skipUnless(HAVE_FONT and HAVE_HB, "built web font or uharfbuzz missing")
class GenerateTest(unittest.TestCase):
    def test_sample_markdown(self):
        self.assertEqual(text_to_markdown(SAMPLE), SAMPLE_MARKDOWN)

    def test_shape_line_char_mapping(self):
        glyphs = shape_line("knight walk")
        self.assertEqual("".join(g.char for g in glyphs), "knight walk")
        self.assertEqual(glyphs[0].kind, "dim")    # silent k
        self.assertEqual(glyphs[1].kind, "bold")   # n

    def test_sample_svg(self):
        root = ET.fromstring(text_to_svg(SAMPLE))
        self.assertTrue(root.tag.endswith("svg"))
        self.assertTrue(root.get("viewBox"))
        paths = root.findall(".//{*}path")
        kinds = {p.get("class") for p in paths}
        self.assertEqual(kinds, {"bold", "dim", "plain"})
        # Every non-space character gets an outline; spaces have none.
        self.assertEqual(len(paths),
                         sum(c != " " for c in SAMPLE.replace("\n", " ")))
        dim = next(p for p in paths if p.get("class") == "dim")
        self.assertEqual(dim.get("fill-opacity"), "0.45")


if __name__ == "__main__":
    unittest.main()
