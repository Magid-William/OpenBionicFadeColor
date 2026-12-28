"""Pattern extraction + ignore guards + exceptions for silence GSUB rules."""

import re
from collections import defaultdict

# Position tags
TAG_START = ".i"   # word-start
TAG_END = ".f"     # word-end
TAG_SINGLE = ".x"  # one-letter word

# Word boundary characters
WORD_BOUNDARIES = set(" .,;:!?'\"-()[]{}")


class ContextPattern:
    """Represents a contextual GSUB rule pattern."""
    
    def __init__(self, left_context, target, right_context, tag=None):
        self.left = left_context  # list of glyph names (may have tags)
        self.target = target      # glyph name (may have tag)
        self.right = right_context  # list of glyph names (may have tags)
        self.tag = tag            # position tag on target, e.g., ".i", ".f", ".x"
    
    def __repr__(self):
        return f"ContextPattern(left={self.left}, target={self.target}, right={self.right}, tag={self.tag})"


def extract_patterns_from_alignments(aligned_words, min_support=2, min_precision=0.995):
    """Extract general context patterns with position tags from aligned words.
    
    aligned_words: list of dicts with 'spelling', 'silent_indices', and alignment data
    min_support: minimum number of training silent positions that must match
    min_precision: minimum precision (silent matches / all matches) to accept rule
    """
    # Build frequency counters for candidate patterns
    # We'll look at windows around silent positions
    
    pattern_counts = defaultdict(lambda: {"matches": 0, "true_positives": 0})
    exception_candidates = defaultdict(set)
    
    for word_info in aligned_words:
        spelling = word_info["spelling"]
        silent = word_info["silent_indices"]
        
        for silent_pos in silent:
            # Extract context window (radius letters left and right)
            left_start = max(0, silent_pos - 5)
            right_end = min(len(spelling), silent_pos + 6)  # +1 for silent pos, +5 right
            
            left_ctx = spelling[left_start:silent_pos]
            right_ctx = spelling[silent_pos+1:right_end]
            
            # Create pattern key
            # We use simple letter identities plus position tags
            # Tag the silent position itself based on its position in word
            word_pos_tag = _get_word_position_tag(silent_pos, len(spelling))
            
            # Pattern: left_context + [silent] + right_context
            # Tag the silent letter
            pattern_key = (tuple(left_ctx), silent_pos, tuple(right_ctx), word_pos_tag)
            
            pattern_counts[pattern_key]["matches"] += 1
            pattern_counts[pattern_key]["true_positives"] += 1  # this is a real silent position
    
    # Filter by support and precision
    accepted_rules = []
    ignore_rules = []
    
    for key, counts in pattern_counts.items():
        support = counts["matches"]
        if support < min_support:
            continue
        
        precision = counts["true_positives"] / support if support > 0 else 0
        if precision >= min_precision:
            # Accept as general rule
            rule = ContextPattern(
                left_context=list(key[0]) if key[0] else [],
                target=format_silent_target(key[1], key[3]),  # silent pos with tag
                right_context=list(key[2]) if key[2] else [],
                tag=key[3]
            )
            accepted_rules.append(rule)
        else:
            # Too many false positives - will need ignore guards
            exception_candidates[key] = counts
    
    return accepted_rules, exception_candidates


def _get_word_position_tag(silent_pos, word_length):
    """Determine position tag for a letter based on its position in the word."""
    if word_length == 1:
        return ".x"  # one-letter word
    elif silent_pos == 0:
        return ".i"   # word-start
    elif silent_pos == word_length - 1:
        return ".f"   # word-end
    else:
        return ""     # middle letter (no tag)


def format_silent_target(silent_pos, word_pos_tag):
    """Format the target glyph for a silent substitution.
    
    Returns the .dim glyph name with position tag if applicable.
    """
    # The target is the .dim glyph of the base letter
    # with position tag if at word boundary
    tag_suffix = word_pos_tag if word_pos_tag else ""
    return f".dim{tag_suffix}" if word_pos_tag else ".dim"


def write_fea_rules(rules, filename, lookup_type="silence"):
    """Write extracted patterns as OpenType FEA source code."""
    fea_lines = []
    
    # Start lookup
    fea_lines.append(f"lookup {lookup_type}_general {{")
    
    # Positive rules
    for rule in rules:
        left = " ".join([f"sub {g}" for g in rule.left])
        target = rule.target
        right = " ".join([f"sub {g}" for g in rule.right])
        
        if rule.tag:
            # Contextual substitution with position tag
            ctx = f"glyph {target}' {rule.tag}"
        else:
            ctx = f"glyph {target}"
        
        rule_str = f"  {left} -> {ctx} @ {right}" if right else f"  {left} -> {ctx}"
        fea_lines.append(rule_str)
    
    # Ignore guards for exceptions
    # ... (would be added here)
    
    # End lookup
    fea_lines.append("} # end lookup")
    
    with open(filename, "w") as f:
        f.write("\n".join(fea_lines))
    
    return fea_lines