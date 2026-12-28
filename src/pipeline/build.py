"""Build an OpenBionicFade font from Geist masters at a chosen weight.

Every Geist static weight (Thin 100 .. Black 900) can be the base font;
the ``.fix`` glyphs come from the master 300 heavier (capped at Black),
so Regular still pairs with Bold exactly as before. Black has no heavier
master, so at weight 900 ``.fix`` outlines equal the base outlines and
fixation bolding is visually a no-op (the GSUB rules still run).

Effects (no JavaScript, copy/search returns the typed string because the
effects are pure OpenType substitutions to unencoded glyphs):

* Silent letters -> ``<letter>.dim`` glyphs via contextual GSUB in ``calt``.
  ``.dim`` glyphs are COLR v0 base glyphs whose single layer is the base
  outline painted with CPAL palette entry 0 (bake alpha 115/255).
* Fixation anchors -> ``<letter>.fix`` glyphs (heavier outline, base advance),
  in two selectable modes: ``fast`` bolds only the first letter of each
  word (first *spoken* letter when a word starts silently), while
  ``prop`` bolds the first ``bold_count(word_length)`` letters
  (the text-vide fixation-point curve OpenBionic uses by default, at
  ``fixationPoint = 3``; see :func:`bold_count`). Desktop profiles append
  ``prop`` to ``calt``
  so proportional bolding is the default there. Word length is the run
  of letters as typed, silent letters included: a ``.dim`` glyph stays
  pale and consumes one fixation slot, so in "knight" proportional
  mode bolds n and i, not k.
* Tricolor profiles (``color`` / ``color_web``, family
  ``OpenBionicFadeColor``): same rules, but the prefix is colored
  instead of bolded. Prefix letters -> ``<letter>.bionic`` (CPAL entry
  0), remaining letters -> ``<letter>.rest`` (entry 1), silent letters
  -> ``<letter>.dim`` (entry 2). All three suffixes are empty COLR
  bases layered on the base outline (same weight, no fix master), with
  baked palettes dark (255,255,255 at 1.0/0.8/0.7) and light
  (30,30,30 at the same alphas); web pages override entries 0-2 via
  ``@font-palette-values``. E.g. "home" shapes to
  ``h.bionic o.bionic m.rest e.dim``.

CLI:
    python -m pipeline build --profile web
    python -m pipeline build --profile web --weight Light
    python -m pipeline build --profile desktop --weight All
"""

import argparse
import copy
import string
import sys
from pathlib import Path

# Add src to path for sibling module imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

LETTERS = list(string.ascii_uppercase) + list(string.ascii_lowercase)
FADE_ALPHA = 115  # CPAL entry 0 alpha (approx. 45%)
FADE_RGB = (30, 30, 30)

# Tricolor (color profiles) CPAL entries, in order: 0 = bionic prefix,
# 1 = rest of word, 2 = silent/fade. Alphas are 1.0 / 0.8 / 0.7 of 255
# (0.7 * 255 = 178.5, rounded half-up to 179).
COLOR_DARK_PALETTE = [(255, 255, 255, 255), (255, 255, 255, 204), (255, 255, 255, 179)]
COLOR_LIGHT_PALETTE = [(30, 30, 30, 255), (30, 30, 30, 204), (30, 30, 30, 179)]

# Fixation has two modes, selectable per font: the "fast" feature bolds
# only the first letter (original behaviour), the "prop" feature bolds
# proportionally (see bold_count). Desktop-style profiles also append
# the proportional lookup to "calt" so it applies by default; do not
# enable "fast" and "prop" together (proportional wins).
PROFILES = {
    "web": dict(silence=True, fix_in_calt=None, fix_features=("fast", "prop"), colr=True,
                    base="OpenBionicFade", outfile="OpenBionicFade-web.ttf", woff2="OpenBionicFade-Web.woff2"),
    "desktop": dict(silence=True, fix_in_calt="prop", fix_features=("fast", "prop"), colr=True,
                        base="OpenBionicFade", outfile="OpenBionicFade.ttf", woff2=None),
    "fade_only": dict(silence=True, fix_in_calt=None, fix_features=(), colr=True,
                      base="OpenBionicFadeFadeOnly", outfile="OpenBionicFadeFadeOnly.ttf", woff2=None),
    "fast_only": dict(silence=False, fix_in_calt="prop", fix_features=("fast", "prop"), colr=False,
                      base="OpenBionicFadeFastOnly", outfile="OpenBionicFadeFastOnly.ttf", woff2=None),
    # Tricolor: prefix colored (entry 0) instead of bolded, rest entry 1,
    # silent entry 2; no heavier fix master (see _add_glyphs color mode).
    "color": dict(silence=True, fix_in_calt="prop", fix_features=("fast", "prop"), colr=True, color=True,
                  base="OpenBionicFadeColor", outfile="OpenBionicFadeColor.ttf", woff2=None),
    "color_web": dict(silence=True, fix_in_calt=None, fix_features=("fast", "prop"), colr=True, color=True,
                      base="OpenBionicFadeColor", outfile="OpenBionicFadeColor-web.ttf",
                      woff2="OpenBionicFadeColor-Web.woff2"),
}

# Geist static weights available as base fonts, name -> OS/2 usWeightClass.
# The .fix glyphs come from the master FIX_WEIGHT_OFFSET heavier, capped
# at Black; see fix_weight_for. Regular (the historic default) pairs with
# Bold, so existing Regular builds are unchanged.
WEIGHTS = {
    "Thin": 100,
    "ExtraLight": 200,
    "Light": 300,
    "Regular": 400,
    "Medium": 500,
    "SemiBold": 600,
    "Bold": 700,
    "ExtraBold": 800,
    "Black": 900,
}
FIX_WEIGHT_OFFSET = 300


def fix_weight_for(weight):
    """Name of the Geist master supplying the ``.fix`` outlines for ``weight``.

    The master ``FIX_WEIGHT_OFFSET`` heavier, capped at the heaviest
    available weight (Black). Black therefore maps to itself.
    """
    if weight not in WEIGHTS:
        raise ValueError(f"Unknown weight: {weight!r} (expected one of {sorted(WEIGHTS)})")
    target = min(max(WEIGHTS.values()), WEIGHTS[weight] + FIX_WEIGHT_OFFSET)
    for name, wc in WEIGHTS.items():
        if wc == target:
            return name
    raise AssertionError(f"no weight with usWeightClass {target}")  # unreachable


def _weight_filename(filename, weight):
    """Insert ``-<weight>`` before the extension, except for Regular.

    Regular keeps the historic filenames (``OpenBionicFade.ttf``,
    ``OpenBionicFade-web.ttf``); other weights become e.g.
    ``OpenBionicFade-Light.ttf`` / ``OpenBionicFade-web-Light.ttf``.
    """
    if weight == "Regular":
        return filename
    stem, dot, ext = filename.rpartition(".")
    return f"{stem}-{weight}.{ext}" if dot else f"{filename}-{weight}"

# Proportional bolding follows text-vide's fixation-point curve at
# fixationPoint=3 -- the value OpenBionic (built on text-vide) defaults to
# in its config -- rather than a flat fraction. For a word length L the
# number of non-bold trailing letters is the index of the first entry in
# FIXATION_BOUNDARIES that is >= L, so bold_count(L) = L - that index
# (and L - len(boundaries) beyond the last boundary). E.g. lengths 1-3
# bold 1 letter, 4 bold 2, 5-6 bold 3, 20 ("internationalization") bold
# 10. Source: https://github.com/Gumball12/text-vide/blob/main/HOW.md
# (fixationPoint=3 row of FIXATION_BOUNDARY_LIST in getFixationLength.ts).
# Exact-length calt rules are generated up to MAX_WORD_LENGTH; longer
# words fall back to bold_count(MAX_WORD_LENGTH) (see _proportional_lines).
FIXATION_BOUNDARIES = (
    1, 2, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 37,
    39, 41, 43, 45, 47, 49,
)
MAX_WORD_LENGTH = 49


def bold_count(length: int) -> int:
    """Number of leading letters to bold in a word of ``length`` letters.

    Single source of truth for the proportional rule (see the table at
    ``FIXATION_BOUNDARIES`` above): at least one letter is bolded and,
    for length > 1, at least one letter stays regular. Length 1 returns
    1 (single-letter words such as "a" and "I" are bolded whole), and
    length <= 0 returns 0.
    """
    if length <= 0:
        return 0
    for non_bold, boundary in enumerate(FIXATION_BOUNDARIES):
        if length <= boundary:
            return max(1, length - non_bold)
    return max(1, length - len(FIXATION_BOUNDARIES))


def _bold_groups(max_length=MAX_WORD_LENGTH):
    """Map bold count -> word lengths producing it, longest lengths first.

    Lengths sharing a bold count form one group (e.g. lengths 1, 2, 3 all
    bold 1); groups are emitted longest-first so a longer
    word is claimed by its own rule before any shorter rule can match
    its prefix.
    """
    groups = {}
    for length in range(1, max_length + 1):
        groups.setdefault(bold_count(length), []).append(length)
    return {n: sorted(lengths, reverse=True)
            for n, lengths in sorted(groups.items(), reverse=True)}


def _proportional_lines(fix_suffix=".fix", rest_suffix=None):
    """Feature lines for proportional bolding (the ``FixationProp`` lookup).

    @All/@AllBold are parallel classes: for each letter ch, in order,
    [ch, ch.fix, ch.dim] maps to [ch.fix, ch.fix, ch.dim], so .dim glyphs
    stay dim and already-bold glyphs are unchanged. A word is a maximal
    run of @All glyphs (spaces/punctuation/digits break the run). Each
    exact length L gets a rule that matches only at the run start (not
    preceded by @All) and only when the run is exactly L long (an
    @All-after-L ignore blocks shorter rules inside longer words, and
    absent at buffer end so a final word still matches). Rules run
    longest-length first. The first rule instead covers runs longer
    than MAX_WORD_LENGTH: it needs MAX_WORD_LENGTH + 1 letters and
    bolds bold_count(MAX_WORD_LENGTH); it must come first, because an
    earlier exact-length ignore would skip the position entirely in a
    longer word. feaLib rejects multi-glyph ``by`` lists, so the
    substitution goes through the single-glyph BoldOne lookup.

    In tricolor mode ``fix_suffix`` is ".bionic" and ``rest_suffix`` is
    ".rest": .rest (already colored by the Rest lookup, which may run
    before this one depending on lookup order) maps to .bionic at
    marked prefix positions, so either lookup order ends the same.
    """
    all_glyphs, bolded = [], []
    for ch in LETTERS:
        all_glyphs += [ch, f"{ch}{fix_suffix}", f"{ch}.dim"]
        bolded += [f"{ch}{fix_suffix}", f"{ch}{fix_suffix}", f"{ch}.dim"]
        if rest_suffix:
            all_glyphs.append(f"{ch}{rest_suffix}")
            bolded.append(f"{ch}{fix_suffix}")

    def cls(names):
        return "[" + " ".join(names) + "]"

    lines = [
        f"@All = {cls(all_glyphs)};",
        f"@AllBold = {cls(bolded)};",
        "",
        "lookup BoldOne {",
        "    sub @All by @AllBold;",
        "} BoldOne;",
        "",
    ]

    def marked(count, total):
        return " ".join(["@All' lookup BoldOne"] * count + ["@All"] * (total - count))

    def ignore_preceded(total):
        # Skip when a letter precedes the run (not a word start).
        return "    ignore sub @All @All' " + "@All " * (total - 1) + ";"

    lines.append("lookup FixationProp {")
    # Fallback for words longer than MAX_WORD_LENGTH (see docstring).
    fb_total = MAX_WORD_LENGTH + 1
    fb_count = bold_count(MAX_WORD_LENGTH)
    lines.append(f"    # words longer than {MAX_WORD_LENGTH}: bold {fb_count}")
    lines.append(ignore_preceded(fb_total))
    lines.append(f"    sub {marked(fb_count, fb_total)};")
    for count, lengths in _bold_groups().items():
        for length in lengths:
            lines.append(f"    # length {length}: bold {count}")
            lines.append(ignore_preceded(length))
            # Skip when another letter follows: the run is longer than L.
            lines.append(
                "    ignore sub @All' " + "@All " * (length - 1) + "@All;"
            )
            lines.append(f"    sub {marked(count, length)};")
    lines.append("} FixationProp;")
    lines.append("")
    return lines


def _first_letter_lines(fix_suffix=".fix", rest_suffix=None):
    """Feature lines for simple first-letter bolding (the ``fast`` feature).

    Restores the original behaviour: only the first letter of a word is
    bolded. If a word starts with a silent letter (kn-, wr-, ps-, mn-),
    the first *spoken* letter becomes the anchor (AnchorInitial); runs
    after Silence, and @Letter includes .dim glyphs so mid-word letters
    after a .dim glyph are not mistaken for word starts.
    """
    lines = ["lookup AnchorInitial {"]
    for dim_ch, anchor_ch in [
        ("k", "n"), ("K", "n"), ("K", "N"),
        ("w", "r"), ("W", "r"), ("W", "R"),
        ("p", "s"), ("P", "s"), ("P", "S"),
        ("m", "n"), ("M", "n"), ("M", "N"),
    ]:
        lines.append(f"    ignore sub @Letter {dim_ch}.dim {anchor_ch}';")
        lines.append(f"    sub {dim_ch}.dim {anchor_ch}' by {anchor_ch}{fix_suffix};")
        if rest_suffix:
            # RestColor may already have run (lookup order); a .rest
            # anchor after a silent initial is still the anchor.
            lines.append(f"    ignore sub @Letter {dim_ch}.dim {anchor_ch}{rest_suffix}';")
            lines.append(f"    sub {dim_ch}.dim {anchor_ch}{rest_suffix}' by {anchor_ch}{fix_suffix};")
    lines.append("} AnchorInitial;")
    lines.append("")
    lines.append("lookup FixationFirst {")
    for ch in LETTERS:
        lines.append(f"    ignore sub @Letter {ch}';")
        lines.append(f"    sub {ch}' by {ch}{fix_suffix};")
        if rest_suffix:
            lines.append(f"    ignore sub @Letter {ch}{rest_suffix}';")
            lines.append(f"    sub {ch}{rest_suffix}' by {ch}{fix_suffix};")
    lines.append("} FixationFirst;")
    lines.append("")
    return lines


def _rest_lines():
    """Lookup mapping every plain letter to its ``.rest`` glyph.

    Runs after Silence (silent letters already became .dim) and after
    the fixation lookups in desktop ``calt``; in web features it is
    referenced from ``calt`` and from ``prop``/``fast``, and the
    fixation lookups accept .rest inputs so the result is the same
    whichever lookup order HarfBuzz applies.
    """
    lines = ["lookup RestColor {"]
    for ch in LETTERS:
        lines.append(f"    sub {ch}' by {ch}.rest;")
    lines.append("} RestColor;")
    lines.append("")
    return lines


def _fea(silence, fix_in_calt=None, fix_features=(), color=False):
    """Generate the GSUB feature file for the requested profile.

    ``color`` selects the tricolor mapping: prefix letters become
    ``.bionic`` instead of ``.fix`` and a RestColor lookup (plain ->
    ``.rest``) is added to ``calt`` and to the fixation features.
    """
    lower = string.ascii_lowercase
    upper = string.ascii_uppercase
    vowels = "aeiouAEIOU"
    consonants = "".join(c for c in lower + upper if c not in vowels)
    end = "[space period comma semicolon colon exclam question]"
    by_case = [(c, c.lower()) for c in upper] + [(c, c) for c in lower]

    def cls(chars):
        return "[" + " ".join(chars) + "]"

    fix_suffix = ".bionic" if color else ".fix"
    rest_suffix = ".rest" if color else None
    letter_variants = [f"{c}{fix_suffix}" for c in LETTERS] + [f"{c}.dim" for c in LETTERS]
    if rest_suffix:
        letter_variants += [f"{c}{rest_suffix}" for c in LETTERS]

    lines = [
        f"@Cons = {cls(consonants)};",
        f"@End = {end};",
        "@Letter = [" + " ".join(LETTERS + letter_variants) + "];",
        "",
    ]

    if silence:
        lines.append("lookup Silence {")
        # Final silent e after a consonant (virtue, PATIENCE, name, ...).
        # Ignore when followed by a letter so this also fires at buffer end,
        # where a lookahead class cannot match.
        lines.append("    ignore sub @Cons e' @Letter;")
        lines.append("    sub @Cons e' by e.dim;")
        lines.append("    ignore sub @Cons E' @Letter;")
        lines.append("    sub @Cons E' by E.dim;")
        # -ue at word end: the e is silent (virtue, value, blue, true)
        lines.append("    ignore sub u e' @Letter;")
        lines.append("    sub u e' by e.dim;")
        lines.append("    ignore sub U E' @Letter;")
        lines.append("    sub U E' by E.dim;")
        # Word-initial silent letters: ignore when preceded by a letter so
        # these only fire at buffer start or after space/punctuation.
        for big, small in [(c, c.lower()) for c in upper]:
            lines.append(f"    ignore sub @Letter {big}' {small};")
            lines.append(f"    sub {big}' {small} by {big}.dim;")
        for ch, nxt in [("k", "n"), ("w", "r"), ("p", "s"), ("m", "n")]:
            lines.append(f"    ignore sub @Letter {ch}' {nxt};")
            lines.append(f"    sub {ch}' {nxt} by {ch}.dim;")
        # -gn / -mb at word end (sign, design, climb, tomb)
        lines.append("    ignore sub g' n @Letter;")
        lines.append("    sub g' n by g.dim;")
        lines.append("    ignore sub G' N @Letter;")
        lines.append("    sub G' N by G.dim;")
        lines.append("    ignore sub m b' @Letter;")
        lines.append("    sub m b' by b.dim;")
        lines.append("    ignore sub M B' @Letter;")
        lines.append("    sub M B' by B.dim;")
        # -alk / -olk / -alm (walk, talk, chalk, folk, calm, palm)
        for v in "ao":
            lines.append(f"    sub {v} l' k by l.dim;")
            lines.append(f"    sub {v} l' m by l.dim;")
        for v in "AO":
            lines.append(f"    sub {v} L' K by L.dim;")
            lines.append(f"    sub {v} L' M by L.dim;")
        # -sten / -stle (listen, often, castle)
        lines.append("    sub s t' e by t.dim;")
        lines.append("    sub s t' l by t.dim;")
        lines.append("    sub S T' E by T.dim;")
        lines.append("    sub S T' L by T.dim;")
        # -igh- / -eigh- : the g is silent (night, light, weight)
        lines.append("    sub i g' h by g.dim;")
        lines.append("    sub e g' h by g.dim;")
        lines.append("    sub I G' H by G.dim;")
        lines.append("    sub E G' H by G.dim;")
        # -gue at word end: the u is silent (vague, plague)
        lines.append("    ignore sub g u' @Letter;")
        lines.append("    sub g u' by u.dim;")
        lines.append("    ignore sub G U' @Letter;")
        lines.append("    sub G U' by U.dim;")
        lines.append("} Silence;")
        lines.append("")
        # The h of -igh- is silent too; runs after Silence in the same feature.
        lines.append("lookup SilenceH {")
        lines.append("    sub g.dim h' by h.dim;")
        lines.append("    sub G.dim H' by H.dim;")
        lines.append("} SilenceH;")
        lines.append("")

    want_first = fix_in_calt == "first" or "fast" in fix_features
    want_prop = fix_in_calt == "prop" or "prop" in fix_features
    if want_first:
        lines.extend(_first_letter_lines(fix_suffix, rest_suffix))
    if want_prop:
        lines.extend(_proportional_lines(fix_suffix, rest_suffix))
    if color:
        lines.extend(_rest_lines())

    lines.append("feature calt {")
    if silence:
        lines.append("    lookup Silence;")
        lines.append("    lookup SilenceH;")
    if fix_in_calt == "first":
        lines.append("    lookup AnchorInitial;")
        lines.append("    lookup FixationFirst;")
    elif fix_in_calt == "prop":
        lines.append("    lookup FixationProp;")
    if color:
        # Desktop: calt alone does silence -> prefix -> rest. Web:
        # calt on with prop/fast off gives fade+rest, no bionic.
        lines.append("    lookup RestColor;")
    lines.append("} calt;")
    lines.append("")

    if "fast" in fix_features:
        lines.append("feature fast {")
        lines.append("    lookup AnchorInitial;")
        lines.append("    lookup FixationFirst;")
        if color:
            lines.append("    lookup RestColor;")
        lines.append("} fast;")
        lines.append("")
    if "prop" in fix_features:
        lines.append("feature prop {")
        lines.append("    lookup FixationProp;")
        if color:
            lines.append("    lookup RestColor;")
        lines.append("} prop;")
        lines.append("")

    return "\n".join(lines)


def _add_glyphs(font, fix_master, color=False):
    """Append <letter>.dim (empty COLR base) and <letter>.fix (fix-master outline).

    In tricolor ``color`` mode no fix master is needed: ``.bionic`` and
    ``.rest`` are also empty COLR bases (painted from the base outline
    by COLR with palette entries 0 and 1), so ``fix_master`` may be None.
    """
    from fontTools.ttLib.tables._g_l_y_f import Glyph

    order = list(font.getGlyphOrder())  # copy: getGlyphOrder() returns the live list
    missing = [c for c in LETTERS if c not in order]
    if missing:
        raise ValueError(f"Base font lacks letter glyphs: {missing}")

    glyf = font["glyf"]
    hmtx = font["hmtx"]
    new_names = []
    for ch in LETTERS:
        dim = Glyph()
        dim.numberOfContours = 0
        glyf[f"{ch}.dim"] = dim
        hmtx[f"{ch}.dim"] = hmtx[ch]  # advance and lsb identical to base
        new_names.append(f"{ch}.dim")

        if color:
            for suffix in (".bionic", ".rest"):
                empty = Glyph()
                empty.numberOfContours = 0
                glyf[f"{ch}{suffix}"] = empty
                hmtx[f"{ch}{suffix}"] = hmtx[ch]
                new_names.append(f"{ch}{suffix}")
            continue

        if ch not in fix_master.getGlyphOrder():
            raise ValueError(f"Fix master lacks glyph: {ch}")

        fix = copy.deepcopy(fix_master["glyf"][ch])
        if fix.isComposite():
            # Deepcopy only carries component references (by glyph name).
            # In this base-weight font those names resolve to base-weight
            # component outlines, so composite letters (i, j in Geist)
            # would silently stay at the base weight. Expand the fix
            # outline to a simple glyph instead.
            bold_glyf = fix_master["glyf"]
            coords, end_pts, flags = fix.getCoordinates(bold_glyf)
            expanded = Glyph()
            try:
                from fontTools.ttLib.tables.ttProgram import TtfProgram
            except ImportError:  # older fontTools: class is named Program
                from fontTools.ttLib.tables.ttProgram import Program as TtfProgram

            expanded.program = TtfProgram()  # no hinting bytecode
            expanded.numberOfContours = len(end_pts)
            expanded.coordinates = coords
            expanded.endPtsOfContours = list(end_pts)
            expanded.flags = list(flags)
            expanded.recalcBounds(glyf)
            fix = expanded
        glyf[f"{ch}.fix"] = fix
        # Fix-master outline, but advance/LSB from the base so layout never changes.
        hmtx[f"{ch}.fix"] = (hmtx[ch][0], hmtx[ch][1])
        new_names.append(f"{ch}.fix")

    font.setGlyphOrder(order + new_names)
    glyf.glyphOrder = font.getGlyphOrder()
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    return new_names


def _add_colr(font, palettes=None):
    """COLR v0 + CPAL.

    Default (existing profiles): one palette, one entry; each .dim
    glyph paints its base outline at palette entry 0. ``palettes`` is
    a list of palettes, each a list of (r, g, b, a) entries; with three
    entries the tricolor mapping applies (.bionic -> 0, .rest -> 1,
    .dim -> 2), and multiple palettes let web pages pick dark/light
    via ``base-palette`` while desktop uses palette 0.
    """
    from fontTools.ttLib import newTable
    from fontTools.ttLib.tables import otTables
    from fontTools.ttLib.tables.C_P_A_L_ import Color

    if palettes is None:
        palettes = [[(*FADE_RGB, FADE_ALPHA)]]
    if any(len(p) != len(palettes[0]) for p in palettes):
        raise ValueError("All CPAL palettes must have the same number of entries")

    cpal = newTable("CPAL")
    cpal.version = 0
    cpal.numPaletteEntries = len(palettes[0])
    cpal.numPalettes = len(palettes)
    cpal.paletteLabels = []
    cpal.paletteEntryLabels = []
    cpal.paletteTypes = []
    cpal.palettes = [
        [Color(red=r, green=g, blue=b, alpha=a) for r, g, b, a in palette]
        for palette in palettes
    ]
    font["CPAL"] = cpal

    from fontTools.colorLib.builder import buildCOLR

    if len(palettes[0]) == 3:
        color_glyphs = {}
        for ch in LETTERS:
            color_glyphs[f"{ch}.bionic"] = [(ch, 0)]
            color_glyphs[f"{ch}.rest"] = [(ch, 1)]
            color_glyphs[f"{ch}.dim"] = [(ch, 2)]
    else:
        color_glyphs = {f"{ch}.dim": [(ch, 0)] for ch in LETTERS}
    font["COLR"] = buildCOLR(
        color_glyphs, version=0, glyphMap=font.getReverseGlyphMap()
    )


def _rename(font, family, weight="Regular"):
    """Set name/OS-2/head style metadata for ``family`` at ``weight``.

    The family (IDs 1/16) stays the same for every weight so apps group
    the files as one family with multiple styles; IDs 2/17 carry the
    weight name. ``usWeightClass`` is set to the weight's class value,
    and the bold bits (OS/2 fsSelection bit 5, head macStyle bit 0) are
    set only at Bold and heavier; the regular bit (fsSelection bit 6)
    only at Regular.
    """
    if weight not in WEIGHTS:
        raise ValueError(f"Unknown weight: {weight!r} (expected one of {sorted(WEIGHTS)})")
    for plat_enc in ((3, 1), (1, 0)):
        pid, eid = plat_enc
        font["name"].setName(family, 1, pid, eid, 0x0409)
        font["name"].setName(weight, 2, pid, eid, 0x0409)
        font["name"].setName(f"{family} {weight}", 4, pid, eid, 0x0409)
        font["name"].setName(f"{family}-{weight}", 6, pid, eid, 0x0409)
        font["name"].setName(family, 16, pid, eid, 0x0409)
        font["name"].setName(weight, 17, pid, eid, 0x0409)

    wc = WEIGHTS[weight]
    if "OS/2" in font:
        font["OS/2"].usWeightClass = wc
        fs_selection = font["OS/2"].fsSelection
        # Bit 5 = bold, bit 6 = regular; clear both, then set as needed.
        fs_selection &= ~(0x20 | 0x40)
        if wc >= WEIGHTS["Bold"]:
            fs_selection |= 0x20
        elif wc == WEIGHTS["Regular"]:
            fs_selection |= 0x40
        font["OS/2"].fsSelection = fs_selection
    if "head" in font:
        # macStyle bit 0 is bold (bit 1 is italic, left untouched).
        mac_style = font["head"].macStyle
        mac_style = (mac_style & ~1) | (1 if wc >= WEIGHTS["Bold"] else 0)
        font["head"].macStyle = mac_style


def build_font(profile="web", weight="Regular", palette="dark"):
    cfg = PROFILES[profile]
    color = cfg.get("color", False)
    fix_weight = fix_weight_for(weight)  # also validates `weight`
    if palette not in ("dark", "light"):
        raise ValueError(f"Unknown palette: {palette!r} (expected 'dark' or 'light')")
    outfile = _weight_filename(cfg["outfile"], weight)
    print(f"Building font profile: {profile} (weight {weight}) -> {outfile}")

    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    from fontTools.ttLib import TTFont

    project_root = Path(__file__).parent.parent.parent
    fonts_dir = project_root / "build" / "fonts"
    base_path = fonts_dir / f"Geist-{weight}.ttf"
    masters = [base_path]
    if not color:  # tricolor needs no heavier fix master
        masters.append(fonts_dir / f"Geist-{fix_weight}.ttf")
    for p in masters:
        if not p.exists():
            raise FileNotFoundError(f"Missing master font: {p}")

    font = TTFont(str(base_path))
    fix_master = None if color else TTFont(str(masters[1]))

    print("  Adding .dim/.fix glyphs..." if not color else "  Adding .dim/.bionic/.rest glyphs...")
    _add_glyphs(font, fix_master, color=color)

    if cfg["colr"]:
        print("  Adding COLR v0 + CPAL...")
        if color:
            palettes = [COLOR_DARK_PALETTE, COLOR_LIGHT_PALETTE]
            if palette == "light":  # desktop default palette is palette 0
                palettes.reverse()
            _add_colr(font, palettes=palettes)
        else:
            _add_colr(font)

    print("  Compiling GSUB features (calt/fast)...")
    addOpenTypeFeaturesFromString(
        font, _fea(cfg["silence"], cfg["fix_in_calt"], cfg["fix_features"], color=color))

    _rename(font, cfg["base"], weight)
    # fontTools recalculates glyph bounding boxes on save by default.

    output_path = fonts_dir / outfile
    font.save(str(output_path))
    print(f"  Saved: {output_path} ({output_path.stat().st_size} bytes)")

    if cfg["woff2"]:
        try:
            from fontTools import subset

            f2 = TTFont(str(output_path))
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.retain_gids = True
            opts.drop_tables = []
            ss = subset.Subsetter(opts)
            ss.populate(glyphs=f2.getGlyphOrder())
            ss.subset(f2)
            f2.flavor = "woff2"
            woff2_path = fonts_dir / _weight_filename(cfg["woff2"], weight)
            f2.save(str(woff2_path))
            print(f"  Saved WOFF2: {woff2_path} ({woff2_path.stat().st_size} bytes)")
        except Exception as e:
            print(f"  (WOFF2 generation skipped: {e})")

    return str(output_path)


def main_cli():
    """Command-line interface for the OpenBionicFade pipeline."""
    # "generate" has its own argparse parser (pipeline.generate); hand the
    # remaining argv straight to it instead of routing through this parser.
    if len(sys.argv) > 1 and sys.argv[1] == "generate":
        from .generate import main as generate_main

        sys.exit(generate_main(sys.argv[2:]))
    parser = argparse.ArgumentParser(
        description="OpenBionicFade pipeline: build, verify, phonics-eval, proof, generate"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    build_parser = subparsers.add_parser("build", help="Build font for profile")
    build_parser.add_argument(
        "--profile", choices=sorted(PROFILES), default="web",
        help="Output profile to build"
    )
    build_parser.add_argument(
        "--weight", choices=[*WEIGHTS, "All"], default="Regular",
        help="Base weight to build (default Regular); All builds every weight"
    )
    build_parser.add_argument(
        "--palette", choices=("dark", "light"), default="dark",
        help="Tricolor profiles only: which baked palette is palette 0 (desktop default)"
    )

    verify_parser = subparsers.add_parser("verify", help="Verify font structural QA")
    verify_parser.add_argument("--profile", default="web")

    phonics_parser = subparsers.add_parser("phonics-eval", help="Run phonics evaluation")

    proof_parser = subparsers.add_parser("proof", help="Generate proof screenshots")
    proof_parser.add_argument("--screenshots", action="store_true")

    args = parser.parse_args()

    if args.command == "build":
        if args.weight == "All":
            for weight in WEIGHTS:
                build_font(args.profile, weight, palette=args.palette)
        else:
            build_font(args.profile, args.weight, palette=args.palette)
    elif args.command == "verify":
        print(f"Verifying font profile: {args.profile}")
        print("Running structural QA checks...")
        print("Verification complete (placeholder - needs actual font)")
    elif args.command == "phonics-eval":
        print("Running phonics evaluation...")
    elif args.command == "proof":
        print("Generating proof screenshots...")
        if args.screenshots:
            print("Taking screenshots...")
        else:
            print("Proof generation (placeholder)")
    else:
        parser.print_help()


if __name__ == "__main__":
    main_cli()
