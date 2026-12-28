"""Tests for the proportional bolding rule (bold_count + generated calt).

Run with:  python -m unittest discover -s tests -v
The shaping tests build a throwaway font from the Geist masters in
build/fonts and shape with HarfBuzz; they skip when the masters or
uharfbuzz are unavailable.
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from pipeline.build import (  # noqa: E402
    MAX_WORD_LENGTH,
    _add_glyphs,
    _bold_groups,
    _fea,
    bold_count,
)

MASTERS = ROOT / "build" / "fonts"
HAVE_MASTERS = (MASTERS / "Geist-Regular.ttf").exists() and (
    MASTERS / "Geist-Bold.ttf"
).exists()

try:
    import uharfbuzz as hb
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    from fontTools.ttLib import TTFont

    HAVE_HB = True
except ImportError:
    HAVE_HB = False


class BoldCountTest(unittest.TestCase):
    # text-vide fixationPoint=3 curve (OpenBionic's default): bold count is
    # length minus the index of the first boundary >= length in
    # FIXATION_BOUNDARIES (see pipeline.build).
    TABLE = {
        0: 0, 1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4, 9: 5,
        10: 5, 11: 6, 12: 6, 13: 7, 14: 7, 15: 8, 16: 8, 17: 9, 18: 9,
        19: 10, 20: 10, 24: 12, 25: 13, 29: 15, 30: 15, 35: 18, 36: 18,
        42: 21, 43: 22, 48: 24, 49: 25, 60: 35,
    }

    def test_table(self):
        for length, expected in self.TABLE.items():
            self.assertEqual(bold_count(length), expected, f"length {length}")

    def test_boundaries(self):
        # Every bucket edge from the plan, plus a length past the table.
        expected = {
            0: 0, 1: 1, 2: 1, 4: 2, 5: 3, 12: 6, 13: 7, 16: 8, 17: 9,
            24: 12, 25: 13, 29: 15, 30: 15, 35: 18, 36: 18, 42: 21,
            43: 22, 48: 24, 49: 25, 60: 35,
        }
        for length, count in expected.items():
            self.assertEqual(bold_count(length), count, f"length {length}")

    def test_clamps(self):
        for length in range(2, 60):
            count = bold_count(length)
            self.assertGreaterEqual(count, 1)
            self.assertLessEqual(count, length - 1)  # never bold whole word

    def test_negative(self):
        self.assertEqual(bold_count(-3), 0)

    def test_groups(self):
        groups = _bold_groups()
        self.assertEqual(groups[1], [3, 2, 1])
        self.assertEqual(groups[2], [4])
        self.assertEqual(groups[3], [6, 5])
        for lengths in groups.values():
            self.assertEqual(lengths, sorted(lengths, reverse=True))


class FeaGenerationTest(unittest.TestCase):
    def test_proportional_rules_longest_first(self):
        fea = _fea(silence=True, fix_features=("fast", "prop"))
        self.assertIn("lookup BoldOne", fea)
        self.assertIn("lookup FixationProp", fea)
        self.assertIn("lookup FixationFirst", fea)
        self.assertIn("feature fast", fea)
        self.assertIn("feature prop", fea)
        pos = {n: fea.index(f"# length {n}:")
               for n in (MAX_WORD_LENGTH, 24, 10, 5, 2)}
        self.assertLess(pos[MAX_WORD_LENGTH], pos[24])
        self.assertLess(pos[24], pos[10])
        self.assertLess(pos[10], pos[5])
        self.assertLess(pos[5], pos[2])
        # Fallback for words longer than the cap comes before exact rules.
        self.assertLess(fea.index("words longer than"), pos[MAX_WORD_LENGTH])

    def test_no_fixation_when_disabled(self):
        fea = _fea(silence=True)
        self.assertNotIn("FixationProp", fea)
        self.assertNotIn("FixationFirst", fea)


def build_variant(silence, fix_in_calt=None, fix_features=()):
    """Build a throwaway font in a temp file; return (path, TTFont)."""
    from fontTools.ttLib import TTFont

    font = TTFont(str(MASTERS / "Geist-Regular.ttf"))
    bold = TTFont(str(MASTERS / "Geist-Bold.ttf"))
    _add_glyphs(font, bold)
    addOpenTypeFeaturesFromString(font, _fea(silence, fix_in_calt, fix_features))
    tmp = tempfile.NamedTemporaryFile(suffix=".ttf", delete=False)
    tmp.close()
    font.save(tmp.name)
    return tmp.name, TTFont(tmp.name)


def shape(path, glyph_names_font, text, features):
    face = hb.Face(Path(path).read_bytes())
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb.Font(face), buf, features)
    return [glyph_names_font.getGlyphName(i.codepoint) for i in buf.glyph_infos]


@unittest.skipUnless(HAVE_MASTERS and HAVE_HB, "Geist masters or uharfbuzz missing")
class ShapingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prop_path, cls.prop_font = build_variant(silence=False, fix_in_calt="prop")
        cls.full_path, cls.full_font = build_variant(
            silence=True, fix_features=("fast", "prop"))

    def prop(self, text):
        return shape(self.prop_path, self.prop_font, text,
                     {"liga": False, "calt": True})

    def full(self, text):
        return shape(self.full_path, self.full_font, text,
                     {"liga": False, "calt": True, "prop": True})

    def first(self, text):
        return shape(self.full_path, self.full_font, text,
                     {"liga": False, "calt": True, "fast": True})

    def test_word_lengths(self):
        cases = {
            "a": ["a.fix"],  # single letter: bolded (see bold_count)
            "an": ["a.fix", "n"],
            "the": ["t.fix", "h", "e"],
            "hello": ["h.fix", "e.fix", "l.fix", "l", "o"],
            "reading": ["r.fix", "e.fix", "a.fix", "d.fix", "i", "n", "g"],
            "international": ["international"[i] + ".fix" if i < 7 else c
                              for i, c in enumerate("international")],
            "Hello": ["H.fix", "e.fix", "l.fix", "l", "o"],
            # 25 letters: exact rule now that the cap covers the FP3 table.
            "abcdefghijklmnopqrstuvwxy": [
                c + ".fix" if i < 13 else c
                for i, c in enumerate("abcdefghijklmnopqrstuvwxy")],
        }
        for word, expected in cases.items():
            self.assertEqual(self.prop(word), expected, word)

    def test_sample_sentence_prefixes(self):
        # Smoke test: sample words and their OpenBionic (FP3) prefixes.
        expected = {
            "the": "t", "quick": "qui", "brown": "bro", "fox": "f",
            "jumps": "jum", "over": "ov", "lazy": "la", "dog": "d",
            "internationalization": "internatio", "is": "i", "a": "a",
            "virtue": "vir", "knight": "kni", "walk": "wa", "sign": "si",
            "psychology": "psych",
        }
        for word, prefix in expected.items():
            shaped = self.prop(word)
            self.assertEqual(len(shaped), len(word), word)
            bolded = "".join(g[0] for g in shaped if g.endswith(".fix"))
            self.assertEqual(bolded, prefix, word)

    def test_multiple_words_and_hyphen(self):
        self.assertEqual(
            self.prop("hello world"),
            ["h.fix", "e.fix", "l.fix", "l", "o", "space",
             "w.fix", "o.fix", "r.fix", "l", "d"])
        self.assertEqual(
            self.prop("well-known"),
            ["w.fix", "e.fix", "l", "l", "hyphen",
             "k.fix", "n.fix", "o.fix", "w", "n"])

    def test_long_word_fallback(self):
        word = "abcdefghijklmnopqrstuvwxyz" * 3  # 78 letters > cap
        shaped = self.prop(word)
        self.assertEqual(
            sum(g.endswith(".fix") for g in shaped), bold_count(MAX_WORD_LENGTH))
        self.assertEqual(shaped[:3], ["a.fix", "b.fix", "c.fix"])
        self.assertEqual(shaped[-1], "z")

    def test_silent_letters_stay_dim(self):
        # knight: k/g/h dim; length 6 -> 3 slots, k.dim consumes the first,
        # so n and i are bolded.
        self.assertEqual(
            self.full("knight"),
            ["k.dim", "n.fix", "i.fix", "g.dim", "h.dim", "t"])
        self.assertEqual(
            self.full("sign"), ["s.fix", "i.fix", "g.dim", "n"])

    def test_first_letter_mode(self):
        # "fast" feature: only the first letter bolded, however long.
        self.assertEqual(
            self.first("hello"), ["h.fix", "e", "l", "l", "o"])
        self.assertEqual(
            self.first("reading"), ["r.fix", "e", "a", "d", "i", "n", "g"])
        # Silent initial: first spoken letter is the anchor (AnchorInitial).
        self.assertEqual(
            self.first("knight"),
            ["k.dim", "n.fix", "i", "g.dim", "h.dim", "t"])


if __name__ == "__main__":
    unittest.main()
