"""Generate markdown- and SVG-friendly renderings of text in OpenBionicFade.

The built font encodes its effects as OpenType substitutions to unencoded
glyphs: fixation letters become ``<letter>.fix`` (bold outline) and silent
letters become ``<letter>.dim``. This module shapes text with HarfBuzz
against a built font and translates the resulting glyph classes into formats
that survive outside a font-aware renderer:

* markdown -- bold runs wrapped in ``**…**``, faded (silent) runs in ``*…*``,
  everything else plain, e.g. ``**t**h*e* **qui**ck … *k***ni***gh*t``.
* SVG -- one ``<path>`` per glyph, drawn from the font's own outlines
  (``.fix`` glyphs are already the bold outlines; ``.dim`` glyphs are empty
  COLR bases, so the base letter's outline is drawn at ``--fade-opacity``).

CLI (via the pipeline entry point)::

    python -m pipeline generate "the quick brown fox" --format markdown
    python -m pipeline generate --format svg -o fox.svg "the quick brown fox"
    python -m pipeline generate --format both "…"   # markdown to stdout, SVG to file

With no TEXT argument, the specimen pangram is used.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
DEFAULT_FONT = PROJECT_ROOT / "build" / "fonts" / "OpenBionicFade-web.ttf"

DEFAULT_TEXT = (
    "the quick brown fox jumps over the lazy dog\n"
    "internationalization is a virtue knight walk sign psychology"
)

# FADE_ALPHA (115/255) from pipeline.build, as an SVG fill opacity.
DEFAULT_FADE_OPACITY = 0.45


@dataclass
class ShapedGlyph:
    char: str        # source character this glyph came from
    glyph_name: str  # shaped glyph name, e.g. "n.fix", "k.dim", "space"
    kind: str        # "bold" | "dim" | "plain"
    x_advance: int = 0
    x_offset: int = 0
    y_offset: int = 0


def _kind_of(glyph_name):
    if glyph_name.endswith(".fix"):
        return "bold"
    if glyph_name.endswith(".dim"):
        return "dim"
    return "plain"


def shape_line(text, font_path=DEFAULT_FONT, features=None):
    """Shape one line of text with HarfBuzz; return a list of ShapedGlyph."""
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont

    if features is None:
        features = {"liga": False, "calt": True, "prop": True}
    font_path = Path(font_path)
    font = TTFont(str(font_path))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(font_path.read_bytes())), buf, features)
    glyphs = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = font.getGlyphName(info.codepoint)
        cluster = info.cluster
        char = text[cluster] if 0 <= cluster < len(text) else ""
        glyphs.append(ShapedGlyph(char, name, _kind_of(name),
                                  pos.x_advance, pos.x_offset, pos.y_offset))
    return glyphs


def shape_text(text, font_path=DEFAULT_FONT, features=None):
    """Shape text line by line; return a list of lines of ShapedGlyph."""
    return [shape_line(line, font_path, features) for line in text.split("\n")]


_MD_ESCAPED = "\\`*_"


def _escape(char):
    return "\\" + char if char in _MD_ESCAPED else char


def glyphs_to_markdown(glyphs):
    """Render one shaped line as markdown (**bold**, *fade*, plain rest)."""
    out = []
    run_kind = None
    run_chars = []

    def flush():
        if not run_chars:
            return
        text = "".join(_escape(c) for c in run_chars)
        if run_kind == "bold":
            out.append(f"**{text}**")
        elif run_kind == "dim":
            out.append(f"*{text}*")
        else:
            out.append(text)

    for glyph in glyphs:
        if glyph.kind != run_kind:
            flush()
            run_kind, run_chars = glyph.kind, []
        run_chars.append(glyph.char)
    flush()
    return "".join(out)


def text_to_markdown(text, font_path=DEFAULT_FONT, features=None):
    """Shape ``text`` and render it as markdown, line by line."""
    return "\n".join(glyphs_to_markdown(line)
                     for line in shape_text(text, font_path, features))


def _outline_name(glyph_name, glyph_set):
    # .dim glyphs are empty COLR bases in the font; draw the base letter.
    name = glyph_name[:-len(".dim")] if glyph_name.endswith(".dim") else glyph_name
    return name if name in glyph_set else ".notdef"


def lines_to_svg(lines, font_path=DEFAULT_FONT, color="#202020",
                 fade_opacity=DEFAULT_FADE_OPACITY, background=None,
                 line_height=1.4):
    """Render shaped lines (see :func:`shape_text`) as a standalone SVG.

    Coordinates are in font units (the SVG viewBox scales to any size);
    pass ``width``/``height`` via CSS or an ``<img>`` tag when embedding.
    """
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.ttLib import TTFont

    font_path = Path(font_path)
    font = TTFont(str(font_path))
    glyph_set = font.getGlyphSet()
    upem = font["head"].unitsPerEm
    pad = upem // 4
    step = int(upem * line_height)
    width = pad * 2 + max(
        (sum(g.x_advance for g in line) for line in lines), default=0)
    height = pad * 2 + step * max(len(lines) - 1, 0) + upem

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">'
    ]
    if background:
        parts.append(
            f'<rect width="{width}" height="{height}" fill="{background}"/>')
    for row, line in enumerate(lines):
        baseline = pad + upem * 0.8 + row * step
        x = pad
        for glyph in line:
            pen = SVGPathPen(glyph_set)
            glyph_set[_outline_name(glyph.glyph_name, glyph_set)].draw(pen)
            d = pen.getCommands()
            if d:
                opacity = (f' fill-opacity="{fade_opacity}"'
                           if glyph.kind == "dim" else "")
                parts.append(
                    f'<path class="{glyph.kind}" fill="{color}"{opacity} '
                    f'transform="translate({x + glyph.x_offset} '
                    f'{baseline - glyph.y_offset}) scale(1,-1)" d="{d}"/>')
            x += glyph.x_advance
    parts.append("</svg>")
    return "\n".join(parts)


def text_to_svg(text, font_path=DEFAULT_FONT, features=None, **kwargs):
    """Shape ``text`` and render it as SVG (see :func:`lines_to_svg`)."""
    return lines_to_svg(shape_text(text, font_path, features),
                        font_path, **kwargs)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Render text with OpenBionicFade as markdown or SVG")
    parser.add_argument("text", nargs="?", default=DEFAULT_TEXT,
                        help="Text to render (default: specimen pangram)")
    parser.add_argument("--format", choices=("markdown", "svg", "both"),
                        default="markdown", help="Output format")
    parser.add_argument("--font", default=str(DEFAULT_FONT),
                        help="Built OpenBionicFade font to shape with")
    parser.add_argument("-o", "--output",
                        help="Output file for SVG (markdown goes to stdout; "
                             "with --format markdown this is the markdown file)")
    parser.add_argument("--color", default="#202020",
                        help="Foreground color for SVG text")
    parser.add_argument("--background",
                        help="Background color for SVG (default: transparent)")
    parser.add_argument("--fade-opacity", type=float,
                        default=DEFAULT_FADE_OPACITY,
                        help="Opacity of faded (silent) letters in SVG")
    args = parser.parse_args(argv)

    if args.format in ("markdown", "both"):
        markdown = text_to_markdown(args.text, args.font)
        if args.format == "markdown" and args.output:
            Path(args.output).write_text(markdown + "\n", encoding="utf-8")
        else:
            print(markdown)
    if args.format in ("svg", "both"):
        svg = text_to_svg(args.text, args.font, color=args.color,
                          background=args.background,
                          fade_opacity=args.fade_opacity)
        if args.output:
            Path(args.output).write_text(svg + "\n", encoding="utf-8")
        else:
            print(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
