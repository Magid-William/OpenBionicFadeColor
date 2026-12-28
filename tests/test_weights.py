"""Tests for the per-weight builds (pipeline.build WEIGHTS/fix mapping).

Run with:  python -m unittest discover -s tests -v
The shaping/metadata tests use the Geist masters in build/fonts and skip
when the masters or uharfbuzz are unavailable, like test_proportional.
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from pipeline.build import (  # noqa: E402
    WEIGHTS,
    _add_colr,
    _add_glyphs,
    _fea,
    _rename,
    _weight_filename,
    fix_weight_for,
)

MASTERS = ROOT / "build" / "fonts"


def _have(*names):
    return all((MASTERS / f"Geist-{n}.ttf").exists() for n in names)


try:
    import uharfbuzz as hb
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    from fontTools.ttLib import TTFont

    HAVE_HB = True
except ImportError:
    HAVE_HB = False


class WeightTableTest(unittest.TestCase):
    def test_fix_mapping(self):
        # Fix master is 300 heavier than the base, capped at Black.
        # Regular -> Bold preserves the historic pairing.
        expected = {
            "Thin": "Regular",
            "ExtraLight": "Medium",
            "Light": "SemiBold",
            "Regular": "Bold",
            "Medium": "ExtraBold",
            "SemiBold": "Black",
            "Bold": "Black",
            "ExtraBold": "Black",
            "Black": "Black",
        }
        self.assertEqual(list(WEIGHTS), list(expected))
        for base, fix in expected.items():
            self.assertEqual(fix_weight_for(base), fix, base)
            self.assertGreaterEqual(WEIGHTS[fix], WEIGHTS[base])

    def test_unknown_weight(self):
        with self.assertRaises(ValueError):
            fix_weight_for("Heavier")

    def test_filenames(self):
        # Regular keeps the historic filenames; others gain -<Weight>.
        self.assertEqual(_weight_filename("OpenBionicFade.ttf", "Regular"),
                         "OpenBionicFade.ttf")
        self.assertEqual(_weight_filename("OpenBionicFade-web.ttf", "Regular"),
                         "OpenBionicFade-web.ttf")
        self.assertEqual(_weight_filename("OpenBionicFade.ttf", "Light"),
                         "OpenBionicFade-Light.ttf")
        self.assertEqual(_weight_filename("OpenBionicFade-web.ttf", "Light"),
                         "OpenBionicFade-web-Light.ttf")
        self.assertEqual(_weight_filename("OpenBionicFade-Web.woff2", "Black"),
                         "OpenBionicFade-Web-Black.woff2")


@unittest.skipUnless(_have("Regular"), "Geist-Regular master missing")
class RenameMetadataTest(unittest.TestCase):
    def test_metadata_per_weight(self):
        for weight, wc in WEIGHTS.items():
            font = TTFont(str(MASTERS / "Geist-Regular.ttf"))
            _rename(font, "OpenBionicFade", weight)
            name = font["name"]
            get = lambda nid: name.getName(nid, 3, 1, 0x0409).toUnicode()  # noqa: E731
            self.assertEqual(get(1), "OpenBionicFade", weight)
            self.assertEqual(get(2), weight, weight)
            self.assertEqual(get(4), f"OpenBionicFade {weight}", weight)
            self.assertEqual(get(6), f"OpenBionicFade-{weight}", weight)
            self.assertEqual(get(16), "OpenBionicFade", weight)
            self.assertEqual(get(17), weight, weight)
            self.assertEqual(font["OS/2"].usWeightClass, wc, weight)
            fs = font["OS/2"].fsSelection
            self.assertEqual(bool(fs & 0x20), wc >= 700, weight)  # bold bit
            self.assertEqual(bool(fs & 0x40), wc == 400, weight)  # regular bit
            # head macStyle bit 0 is bold (bit 1 is italic).
            self.assertEqual(bool(font["head"].macStyle & 1), wc >= 700, weight)

    def test_unknown_weight(self):
        font = TTFont(str(MASTERS / "Geist-Regular.ttf"))
        with self.assertRaises(ValueError):
            _rename(font, "OpenBionicFade", "Heavier")


def build_variant(base_weight, fix_weight):
    """Throwaway prop-mode font from the given masters; return (path, TTFont)."""
    font = TTFont(str(MASTERS / f"Geist-{base_weight}.ttf"))
    fix_master = TTFont(str(MASTERS / f"Geist-{fix_weight}.ttf"))
    _add_glyphs(font, fix_master)
    _add_colr(font)
    addOpenTypeFeaturesFromString(
        font, _fea(silence=False, fix_in_calt="prop", fix_features=()))
    tmp = tempfile.NamedTemporaryFile(suffix=".ttf", delete=False)
    tmp.close()
    font.save(tmp.name)
    return tmp.name, TTFont(tmp.name)


def shape(path, font, text):
    face = hb.Face(Path(path).read_bytes())
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb.Font(face), buf, {"liga": False, "calt": True})
    return [font.getGlyphName(i.codepoint) for i in buf.glyph_infos]


@unittest.skipUnless(HAVE_HB and _have("Light", "SemiBold", "Black"),
                     "Geist masters or uharfbuzz missing")
class NonRegularWeightTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.light_path, cls.light = build_variant("Light", "SemiBold")
        cls.black_path, cls.black = build_variant("Black", "Black")

    def test_advances_match_base(self):
        for font in (self.light, self.black):
            hmtx = font["hmtx"]
            for ch in "aAjJzik":
                for suffix in (".fix", ".dim"):
                    self.assertEqual(hmtx[f"{ch}{suffix}"], hmtx[ch],
                                     f"{ch}{suffix} advance")

    def test_fix_outline_heavier_than_base(self):
        glyf = self.light["glyf"]
        self.assertNotEqual(glyf["a.fix"].getCoordinates(glyf)[0],
                            glyf["a"].getCoordinates(glyf)[0])

    def test_black_fix_equals_base(self):
        # Documented limitation: no master heavier than Black exists.
        glyf = self.black["glyf"]
        self.assertEqual(glyf["a.fix"].getCoordinates(glyf)[0],
                         glyf["a"].getCoordinates(glyf)[0])

    def test_dim_glyph_is_empty_colr_base(self):
        self.assertEqual(self.light["glyf"]["a.dim"].numberOfContours, 0)
        self.assertIn("COLR", self.light)

    def test_shaping_unchanged_at_light(self):
        self.assertEqual(shape(self.light_path, self.light, "hello"),
                         ["h.fix", "e.fix", "l.fix", "l", "o"])
        self.assertEqual(shape(self.light_path, self.light, "reading"),
                         ["r.fix", "e.fix", "a.fix", "d.fix", "i", "n", "g"])


if __name__ == "__main__":
    unittest.main()
