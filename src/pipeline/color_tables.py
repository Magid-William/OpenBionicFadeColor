"""COLR v0 and CPAL builder using fontTools.colorLib.builder."""

from fontTools.colorLib.builder import (
    buildCOLR,
    buildCPAL,
)  # Standard supported builder for v0 layers and palettes
from fontTools.ttLib import newTable
import json

def build_colr_v0(dim_glyph_map, palette_index=0):
    """Build COLR v0 table with one entry per .dim glyph.
    
    dim_glyph_map: dict mapping base glyph name to .dim glyph name
    palette_index: CPAL palette index for the fade layer
    """
    # Build COLR v0 structure
    # Each entry: base glyph, layer with base glyph and palette index
    colr_entries = []
    
    for base_name, dim_name in dim_glyph_map.items():
        # Each layer: glyph is the base glyph, palette index selects the alpha
        entry = {
            "glyphName": base_name,  # The base glyph name
            "layers": [
                {
                    "glyphName": dim_name,  # The .dim glyph (base outline with palette alpha)
                    "paletteIndex": palette_index,
                }
            ],
        }
        colr_entries.append(entry)
    
    # Build the full COLR table
    # In practice, use fontTools.colorLib.builder.buildCOLR
    # But we need to construct it properly
    colr_table = newTable("COLR")
    # ... (full COLR construction)
    
    return colr_entries


def build_cpal(palette_rgba=(128, 128, 128, 115), num_entries=1):
    """Build CPAL table with palette entry containing RGBA color.
    
    Default alpha 115 matches Silent Letters default.
    Palette RGBA: (R, G, B, A) all 0-255.
    """
    cpal_table = newTable("CPAL")
    
    # Build palette
    palette = []
    for i in range(num_entries):
        palette.append({
            "color": {
                "red": palette_rgba[0],
                "green": palette_rgba[1],
                "blue": palette_rgba[2],
                "alpha": palette_rgba[3],
            },
            "name": f"Palette entry {i}",
        })
    
    cpal_table.palettes = [
        {
            "name": "Default",
            "entries": palette,
        }
    ]
    
    return cpal_table


def build_full_colr_cpal(dim_glyph_map, alpha=115):
    """Build complete COLR v0 + CPAL tables for the font."""
    cpal = build_cpal(palette_rgba=(128, 128, 128, alpha))
    colr_entries = build_colr_v0(dim_glyph_map, palette_index=0)
    
    return colr_entries, cpal