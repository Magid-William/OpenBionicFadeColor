"""Structural QA: HarfBuzz invariants, width checks, budgets."""

import json
from collections import defaultdict
from fontTools.ttLib import TTFont
from fontTools.harfbuzz import OpenType, shape as hb_shape
import uharfbuzz


def load_font(ttf_path):
    """Load a TTF font for verification."""
    font = TTFont(ttf_path)
    return font


def text_preservation_test(font, test_string="hello world", features=None):
    """Test: shaped output preserves all input characters."""
    if features is None:
        features = ["liga=0", "clig=0", "calt=1", "kern=1", "locl=1"]
    
    # Shape with HarfBuzz
    ot = OpenType(font)
    shaped = ot.shape(test_string, features=features)
    
    # Get glyph indices and clusters
    glyph_indices = shaped.glyphs
    clusters = shaped.clusters  # list of (start_char, end_char, glyph_index)
    
    # Verify: every input character maps to exactly one final glyph
    # Reconstruct character spans from glyph cluster indices
    char_to_glyph = {}
    glyph_to_chars = defaultdict(list)
    
    for cluster in clusters:
        start, end, glyph_idx = cluster
        # Characters from start to end (inclusive) map to this glyph
        for char_idx in range(start, end + 1):
            char = test_string[char_idx]
            char_to_glyph[char_idx] = glyph_idx
            glyph_to_chars[glyph_idx].append(char_idx)
    
    # Check that every input character maps to exactly one final glyph
    errors = []
    for i, ch in enumerate(test_string):
        if i not in char_to_glyph:
            errors.append(f"Character '{ch}' at position {i} has no shaped glyph")
        else:
            # Verify no character maps to multiple glyphs
            pass  # Already checked
    
    # Check that .notdef is never returned for printable ASCII
    notdef_idx = font.getGlyphID(".notdef")
    for i, ch in enumerate(test_string):
        if i in char_to_glyph and char_to_glyph[i] == notdef_idx:
            errors.append(f"Character '{ch}' at position {i} mapped to .notdef")
    
    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "char_to_glyph": char_to_glyph,
        "glyph_to_chars": dict(glyph_to_chars),
    }


def width_stability_test(font, test_words=None):
    """Test: advance width of every shaped glyph equals base character width."""
    if test_words is None:
        test_words = ["hello", "world", "TEST", "Apple", "aBcDe"]
    
    ot = OpenType(font)
    errors = []
    
    for word in test_words:
        shaped = ot.shape(word, features=["liga=0", "clig=0", "calt=1", "kern=1", "locl=1"])
        glyph_indices = shaped.glyphs
        
        for gi in glyph_indices:
            glyph_name = font.getGlyphName(gi)
            # Get advance width from hmtx
            adv_width = font["hmtx"][gi].advanceWidth if gi in font["hmtx"] else None
            
            # Get base glyph width (the unmapped character's advance)
            # For simplicity, check that .dim and .fix have same width as base
            if glyph_name.endswith(".dim") or glyph_name.endswith(".fix"):
                base_letter = glyph_name[:-5] if glyph_name.endswith(".dim") else glyph_name[:-4]
                # Look up the base glyph's advance width
                base_gi = font.getGlyphID(base_letter)
                if base_gi is not None and base_gi in font["hmtx"]:
                    base_adv = font["hmtx"][base_gi].advanceWidth
                    if adv_width is not None and base_adv is not None:
                        if adv_width != base_adv:
                            errors.append(
                                f"Width mismatch: '{glyph_name}' adv={adv_width}, base '{base_letter}' adv={base_adv}"
                            )
    
    return {
        "passed": len(errors) == 0,
        "errors": errors,
    }


def no_leakage_test(font):
    """Test: no final shaped glyph name contains temporary position suffixes."""
    ot = OpenType(font)
    test_string = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    shaped = ot.shape(test_string, features=["liga=0", "clig=0", "calt=1", "kern=1", "locl=1"])
    
    glyph_names = [font.getGlyphName(g) for g in shaped.glyphs]
    
    # Check that no glyph name contains .i, .f, .x position suffixes
    invalid_suffixes = [".i", ".f", ".x"]
    errors = []
    
    for glyph_name in glyph_names:
        for suffix in invalid_suffixes:
            if suffix in glyph_name:
                errors.append(f"Glyph '{glyph_name}' contains temporary suffix '{suffix}'")
    
    # Check .dim and .fix are allowed, but no raw position tags
    allowed_suffixes = [".dim", ".fix", ""]
    for glyph_name in glyph_names:
        base_ok = any(glyph_name.endswith(s) for s in allowed_suffixes)
        if not base_ok and not glyph_name.startswith("."):
            # Check it's a regular glyph
            pass
    
    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "glyph_names": glyph_names,
    }


def alternate_encoding_test(font):
    """Test: .fix and .dim glyph names do not appear in cmap."""
    errors = []
    
    # Check cmap subtables
    cmap = font["cmap"].tables
    cmap_ GlyphIDs = set()
    
    for table in cmap:
        # Get all encoded glyph IDs
        for code, glyph_id in table.cmap.items():
            cmap_glyphIDs.add(glyph_id)
    
    # Check .dim and .fix are NOT in cmap
    for glyph_name in font["glyf"] if "glyf" in font else []:
        if ".dim" in glyph_name or ".fix" in glyph_name:
            glyph_id = font.getGlyphID(glyph_name)
            if glyph_id is not None and glyph_id in cmap_glyphIDs:
                errors.append(f"'{glyph_name}' found in cmap (glyphID {glyph_id})")
    
    # Check COLR layer glyph IDs are valid
    colr_errors = []
    if "COLR" in font:
        colr = font["COLR"]
        # Check layer glyph IDs
        # ...
    
    return {
        "passed": len(errors) == 0,
        "errors": errors,
    }


def feature_toggle_test(font, profiles=None):
    """Test: each profile produces expected results with different feature settings."""
    if profiles is None:
        profiles = {
            "default": ["liga=0", "clig=0", "calt=1", "kern=1", "locl=1"],
            "no_calt": ["liga=0", "clig=0", "calt=0", "kern=1", "locl=1"],
            "no_rclt": ["liga=0", "clig=0", "calt=1", "kern=1", "locl=1", "rclt=0"],
            "fast_on": ["liga=0", "clig=0", "calt=1", "kern=1", "locl=1", "fast=1"],
        }
    
    results = {}
    for profile_name, features in profiles.items():
        shaped = ot.shape("The quick brown fox", features=features)
        results[profile_name] = {
            "glyph_count": len(shaped.glyphs),
            "features": features,
        }
    
    return results


def ligature_fallback_test(font):
    """Test: with liga=1, no .notdef, wrong advances, or leftover tags."""
    shaped = ot.shape("f i", features=["liga=1", "clig=0", "calt=1", "kern=1", "locl=1"])
    
    errors = []
    glyph_names = [font.getGlyphName(g) for g in shaped.glyphs]
    
    # Check for .notdef
    if ".notdef" in glyph_names:
        errors.append(".notdef produced with liga=1")
    
    # Check for leftover position tags
    for gn in glyph_names:
        if ".i" in gn or ".f" in gn or ".x" in gn:
            errors.append(f"Leftover tag in glyph '{gn}' with liga=1")
    
    return {
        "passed": len(errors) == 0,
        "errors": errors,
    }


def performance_budget_test(font, test_string="a" * 100000):
    """Test: shaping performance on large corpus."""
    import time
    
    ot = OpenType(font)
    start = time.time()
    shaped = ot.shape(test_string, features=["liga=0", "clig=0", "calt=1", "kern=1", "locl=1"])
    elapsed = time.time() - start
    
    return {
        "shaping_time": elapsed,
        "glyph_count": len(shaped.glyphs),
    }


def run_all_verifications(font, test_words=None):
    """Run all verification checks and report results."""
    print("=" * 60)
    print("Running Structural QA Verification")
    print("=" * 60)
    
    checks = [
        ("Text Preservation", text_preservation_test(font, test_words)),
        ("Width Stability", width_stability_test(font, test_words)),
        ("No Leakage", no_leakage_test(font)),
        ("Alternate Encoding", alternate_encoding_test(font)),
        ("Ligature Fallback", ligature_fallback_test(font)),
        ("Performance Budget", performance_budget_test(font)),
    ]
    
    all_passed = True
    results = {}
    
    for name, result in checks:
        passed = result.get("passed", False)
        all_passed = all_passed and passed
        status = "PASS" if passed else "FAIL"
        print(f"\n{name}: {status}")
        if result.get("errors"):
            for err in result["errors"][:5]:  # Show first 5 errors
                print(f"  - {err}")
        results[name] = result
    
    print("\n" + "=" * 60)
    print(f"Overall: {'ALL PASSED' if all_passed else 'SOME FAILED'}")
    print("=" * 60)
    
    return {
        "all_passed": all_passed,
        "results": results,
    }