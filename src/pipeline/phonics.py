"""Offline phonics: grapheme-phoneme alignment + silence labels from CMUdict."""

import re
from collections import defaultdict

# CMUdict ARPAbet phoneme inventory
ARPABET_VOWELS = {
    "AA", "AE", "AH", "AO", "AW", "AY",
    "EH", "ER", "EY", "IH", "IR", "OW", "OY",
    "UH", "UW",
}

ARPABET_CONSONANTS = {
    "B", "CH", "D", "DH", "F", "G", "HH", "JH", "K", "L", "M", "N", "NG",
    "OW", "PAU", "PH", "P", "R", "S", "SH", "T", "TH", "UH", "W", "Y", "Z", "ZH",
}

# Consonant digraphs that should protect all their letters
PROTECTED_DIGRAPHS = {"SH", "CH", "TH", "PH", "WH", "QU"}

# Trigraphs
TRIGRAPHS = {"TCH", "IGH"}


def normalize_word(word):
    """Normalize a word to lowercase, strip stress digits and suffixes."""
    # Lowercase
    word = word.lower()
    # Remove stress digits from ARPAbet vowels (they follow the vowel)
    # e.g., "EY1" -> "EY", "AH0" -> "AH"
    word = re.sub(r"[012]$", "", word)  # This works for simple cases
    # Strip (1), (2) variant suffixes from keys
    word = re.sub(r"\(\d\)$", "", word)
    return word


def tokenize_spelling(spelling):
    """Tokenize spelling into candidate graphemes from curated inventory."""
    tokens = []
    i = 0
    while i < len(spelling):
        matched = False
        
        # Try trigraphs first
        if i <= len(spelling) - 3:
            tri = spelling[i:i+3].lower()
            if tri in TRIGRAPHS:
                tokens.append(tri)
                i += 3
                matched = True
        
        # Try consonant digraphs
        if not matched and i <= len(spelling) - 2:
            dig = spelling[i:i+2].lower()
            if dig in PROTECTED_DIGRAPHS:
                tokens.append(dig)
                i += 2
                matched = True
        
        # Try single letter
        if not matched:
            tokens.append(spelling[i].lower())
            i += 1
            matched = True
    
    return tokens


def align_g2p(spelling, pronunciation):
    """Align grapheme tokens to phoneme list with minimum-cost DP.
    
    spelling: lowercase string of the word
    pronunciation: ARPAbet phoneme string (e.g., "K IH0 N AY1 T")
    """
    # Tokenize spelling
    graphemes = tokenize_spelling(spelling)
    
    # Parse phonemes
    phonemes = pronunciation.upper().split()
    
    # Cost table: allowed mappings
    # For now, use simple cost-based alignment
    # Build cost matrix
    n = len(graphemes)
    m = len(phonemes)
    
    # DP matrix
    # cost[i][j] = minimum cost to align graphemes[:i] to phonemes[:j]
    cost = [[float('inf')] * (m + 1) for _ in range(n + 1)]
    cost[0][0] = 0
    # Zero-phoneme option (grapheme -> ∅)
    zero_phoneme_cost = 1.0  # small cost for silent units
    
    for i in range(n + 1):
        for j in range(m + 1):
            if cost[i][j] == float('inf'):
                continue
            
            # Option 1: Skip grapheme (silent) -> move to next grapheme, same phoneme
            if i < n:
                cost[i+1][j] = min(cost[i+1][j], cost[i][j] + zero_phoneme_cost)
            
            # Option 2: Match grapheme to phoneme
            if i < n and j < m:
                g = graphemes[i]
                p = phonemes[j]
                
                # Check if mapping is allowed
                if g in ARPABET_CONSONANTS and p in ARPABET_CONSONANTS:
                    # Direct consonant mapping
                    mapping_cost = 0.0
                elif g in ARPABET_VOWELS and p in ARPABET_VOWELS:
                    # Vowel mapping
                    mapping_cost = 0.0
                elif g.isalpha() and p in ARPABET_CONSONANTS:
                    # Grapheme produces consonant
                    mapping_cost = 0.0
                elif g.isalpha() and p in ARPABET_VOWELS:
                    # Grapheme produces vowel
                    mapping_cost = 0.0
                else:
                    # Check special cases
                    mapping_cost = 1.0  # higher cost for unusual mappings
                
                cost[i+1][j+1] = min(cost[i+1][j+1], cost[i][j] + mapping_cost)
    
    # Find minimum cost path
    # Backtrack to find alignment
    i, j = n, m
    alignment = []
    
    while i > 0 or j > 0:
        if i > 0 and j > 0 and cost[i][j] == cost[i-1][j-1] + 0:  # matched
            alignment.append(("match", i-1, j-1))
            i -= 1
            j -= 1
        elif i > 0 and cost[i][j] == cost[i-1][j] + zero_phoneme_cost:  # silent
            alignment.append(("silent", i-1, j))
            i -= 1
        elif j > 0 and cost[i][j] == cost[i][j-1] + 0:  # extra phoneme (shouldn't happen normally)
            alignment.append(("extra_phoneme", i, j-1))
            j -= 1
        else:
            # Fallback
            if i > 0:
                alignment.append(("silent", i-1, j))
                i -= 1
            else:
                j -= 1
    
    alignment.reverse()
    
    return graphemes, phonemes, alignment


def determine_silence(spelling, pronunciations, consensus="all"):
    """Determine which letters are silent based on CMUdict pronunciations.
    
    spelling: the word spelling (A-Z letters only)
    pronunciations: list of ARPAbet pronunciation strings
    consensus: "all" means silent only if silent in ALL pronunciations
               "majority" means silent if silent in majority
    """
    # Align each pronunciation
    silent_sets = []
    
    for pron in pronunciations:
        graphemes, phonemes, alignment = align_g2p(spelling, pron)
        
        # From alignment, determine which graphemes are silent (map to ∅)
        # In our alignment, silent graphemes are those that map without a phoneme match
        silent_indices = set()
        
        for symbol, g_idx, p_idx in alignment:
            if symbol == "silent":
                silent_indices.add(g_idx)
        
        silent_sets.append(silent_indices)
    
    # Consensus: intersect or union
    if consensus == "all":
        # Silent only if silent in ALL pronunciations
        if not silent_sets:
            return set()
        common_silent = silent_sets[0].copy()
        for s in silent_sets[1:]:
            common_silent &= s
        return common_silent
    elif consensus == "majority":
        # Silent if silent in majority of pronunciations
        from collections import Counter
        counter = Counter()
        for s in silent_sets:
            counter.update(s)
        # Letters that appear in more than half
        threshold = len(silent_sets) / 2
        majority_silent = {idx for idx, count in counter.items() if count > threshold}
        return majority_silent
    
    return set()


def extract_silent_contexts(words_data, radius=3):
    """Extract local context windows for silent positions from aligned words.
    
    words_data: list of dicts with 'spelling', 'silent_indices', and context info
    radius: how many letters left and right to include in context
    """
    contexts = []
    
    for word_info in words_data:
        spelling = word_info["spelling"]
        silent = word_info["silent_indices"]
        
        for idx in silent:
            # Extract context window
            left_start = max(0, idx - radius)
            right_end = min(len(spelling), idx + radius + 1)
            
            left_context = spelling[left_start:idx]
            right_context = spelling[idx+1:right_end]
            
            # Include position tags
            context = {
                "word": spelling,
                "silent_pos": idx,
                "left_context": left_context,
                "right_context": right_context,
                "total_context_len": (idx - left_start) + (right_end - idx - 1),
            }
            contexts.append(context)
    
    return contexts