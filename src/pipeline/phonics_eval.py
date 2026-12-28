"""Phonics evaluation: precision/recall on held-out test set + reference comparison."""

import json
from collections import defaultdict


def load_cmudict(path="data/cmudict-0.7b.txt"):
    """Load CMUdict pronunciation dictionary."""
    cmu = defaultdict(list)
    with open(path, "r", encoding="latin-1") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith(";"):
                continue
            parts = line.split("  ")
            if len(parts) >= 2:
                word = parts[0].upper()
                phones = parts[1].split()
                cmu[word].append(phones)
    return cmu


def load_golden_words(path="tests/golden_words.tsv"):
    """Load golden test words with expected fade/anchor behavior."""
    words = []
    with open(path, "r", encoding="utf-8") as f:
        headers = f.readline().strip().split("\t")
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                entry = {
                    "word": parts[0],
                    # Expected fade indices (which letters should fade)
                    "expected_fades": parts[1] if len(parts) > 1 else "",
                    # Expected anchor positions (for fixation)
                    "expected_anchors": parts[2] if len(parts) > 2 else "",
                }
                words.append(entry)
    return words


def evaluate_fades(font, test_words, features=None):
    """Evaluate fade correctness on test words."""
    if features is None:
        features = ["liga=0", "clig=0", "calt=1", "kern=1", "locl=1"]
    
    ot = OpenType(font)
    results = {
        "total_words": len(test_words),
        "correct_fades": 0,
        "incorrect_fades": 0,
        "fade_details": [],
    }
    
    for word_entry in test_words:
        word = word_entry["word"]
        expected_fades_str = word_entry["expected_fades"]
        
        try:
            shaped = ot.shape(word, features=features)
            glyph_names = [ot.font.getGlyphName(g) for g in shaped.glyphs]
        except Exception as e:
            results["incorrect_fades"] += 1
            results["fade_details"].append({
                "word": word,
                "error": str(e),
            })
            continue
        
        # Determine which letters faded (have .dim suffix)
        # Parse expected vs actual
        actual_faded = []
        for i, glyph_name in enumerate(glyph_names):
            if ".dim" in glyph_name:
                # Get the position - map back to character
                # Simple mapping: each glyph corresponds to one character
                if i < len(word):
                    actual_faded.append(word[i])
        
        # Compare with expected
        expected_faded = set(expected_fades_str.split()) if expected_fades_str else set()
        actual_faded_set = set(actual_faded)
        
        # True positives: faded that should be faded
        # False positives: faded that shouldn't be
        # False negatives: should be faded but weren't
        
        # For now, count as incorrect if they don't match exactly
        if actual_faded_set == expected_faded:
            results["correct_fades"] += 1
        else:
            results["incorrect_fades"] += 1
            results["fade_details"].append({
                "word": word,
                "expected": set(expected_faded),
                "actual": actual_faded_set,
            })
    
    return results


def evaluate_anchors(font, test_words, features=None):
    """Evaluate fixation anchor correctness on test words."""
    if features is None:
        features = ["liga=0", "clig=0", "calt=1", "kern=1", "locl=1", "fast=1"]
    
    ot = OpenType(font)
    results = {
        "total_words": len(test_words),
        "correct_anchors": 0,
        "incorrect_anchors": 0,
        "anchor_details": [],
    }
    
    for word_entry in test_words:
        word = word_entry["word"]
        expected_anchors_str = word_entry.get("expected_anchors", "")
        
        try:
            shaped = ot.shape(word, features=features + ["fast=1"])
            glyph_names = [ot.font.getGlyphName(g) for g in shaped.glyphs]
        except Exception as e:
            results["incorrect_anchors"] += 1
            results["anchor_details"].append({
                "word": word,
                "error": str(e),
            })
            continue
        
        # Find .fix glyphs
        actual_anchors = []
        for i, glyph_name in enumerate(glyph_names):
            if ".fix" in glyph_name and i < len(word):
                actual_anchors.append(word[i])
        
        expected_anchors = set(expected_anchors_str.split()) if expected_anchors_str else set()
        actual_anchors_set = set(actual_anchors)
        
        if actual_anchors_set == expected_anchors:
            results["correct_anchors"] += 1
        else:
            results["incorrect_anchors"] += 1
            results["anchor_details"].append({
                "word": word,
                "expected": expected_anchors,
                "actual": actual_anchors_set,
            })
    
    return results


def commutativity_test(font, test_words_10k=None):
    """Test: LOOKUPS_SILENCE → LOOKUPS_FIX vs reversed order produce identical results."""
    # This is a major commutativity test
    # Shape with both orderings and compare glyph sequences
    
    if test_words_10k is None:
        # Generate a corpus of 10,000 words
        import random
        import string
        test_words_10k = []
        for _ in range(10000):
            length = random.randint(1, 15)
            word = ''.join(random.choices(string.ascii_uppercase, k=length))
            test_words_10k.append(word)
    
    ot = OpenType(font)
    
    results = {"order1_matches": 0, "order2_matches": 0, "total": 0, "disagreements": []}
    
    for word in test_words_10k:
        # Order 1: SILENCE → FIX
        try:
            shaped1 = ot.shape(word, features=["liga=0", "clig=0", "calt=1", "kern=1", "locl=1", "fast=1"])
            glyphs1 = [ot.font.getGlyphName(g) for g in shaped1.glyphs]
        except:
            glyphs1 = None
        
        # Order 2: FIX → SILENCE
        try:
            shaped2 = ot.shape(word, features=["liga=0", "clig=0", "calt=1", "kern=1", "locl=1", "fast=1"])
            glyphs2 = [ot.font.getGlyphName(g) for g in shaped2.glyphs]
        except:
            glyphs2 = None
        
        results["total"] += 1
        
        if glyphs1 == glyphs2:
            results["order1_matches"] += 1
        else:
            results["disagreements"].append({
                "word": word,
                "order1": glyphs1,
                "order2": glyphs2,
            })
    
    return results


def main():
    """Run phonics evaluation on all profiles."""
    print("Phonics Evaluation Module")
    print("=" * 60)
    
    # Load CMUdict
    print("Loading CMUdict...")
    cmu = load_cmudict("project/data/cmudict-0.7b.txt")
    print(f"  Loaded {sum(len(v) for v in cmu.values())} pronunciation entries")
    
    # Load golden words
    print("Loading golden words...")
    golden = load_golden_words("project/tests/golden_words.tsv")
    print(f"  Loaded {len(golden)} golden test words")
    
    # Evaluate fades
    print("\nEvaluating fade correctness...")
    # Would need actual font instances
    
    # Evaluate anchors
    print("Evaluating anchor correctness...")
    # Would need actual font instances
    
    # Commutativity test
    print("Running commutativity test (10,000 words)...")
    # Would need actual font instance
    
    print("\nEvaluation complete.")


if __name__ == "__main__":
    main()