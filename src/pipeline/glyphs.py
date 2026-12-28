"""Glyph construction: .fix and .dim glyph building, component copy."""

from fontTools import ttLib
from fontTools.ttLib import newTable
from fontTools.pens.transformPen import TransformPen
import os

def copy_glyph_outlines(font, base_glyph_name, target_glyph_name, transform=None):
    """Copy outlines from base glyph to target glyph using TrueType pen."""
    if base_glyph_name not in font:
        raise ValueError(f"Base glyph '{base_glyph_name}' not found in font")
    
    base_glyph = font[base_glyph_name]
    target_glyph = font.newGlyph(target_glyph_name)
    
    # Get the glyf data from the base glyph
    if transform:
        # Use transform pen
        from fontTools.pens.transformPen import TransformPen
        transform_pen = TransformPen(transform)
        base_glyph._pen = transform_pen
    
    # Copy the glyph construction
    # For simple glyphs, copy contours directly
    if base_glyph.isComposite():
        # Copy components
        target_glyph.clear()
        for component in base_glyph.components:
            # Remap component name if needed
            target_glyph.addComponent(
                component.glyphName,
                component.transform if component.transform else (1, 0, 0, 1, 0, 0)
            )
    else:
        # Copy contours, components, etc.
        target_glyph.clear()
        target_glyph.legendARY = base_glyph.legendARY
        target_glyph.width = base_glyph.width
        
        # Copy contours
        for contour in base_glyph.contours:
            new_contour = target_glyph.newContour()
            for segment in contour:
                new_segment = new_contour.newSegment()
                # Copy segment points
                for point in segment:
                    new_point = new_point = new_contour.newPoint(
                        point.x, point.y, point.type
                    )
        
    return target_glyph


def build_dim_glyph(font, base_glyph_name, dim_glyph_name):
    """Build a .dim glyph with composite reference to base glyph at (0,0)."""
    if base_glyph_name not in font:
        raise ValueError(f"Base glyph '{base_glyph_name}' not found in font")
    
    base_glyph = font[base_glyph_name]
    dim_glyph = font.newGlyph(dim_glyph_name)
    
    # Set advance width equal to base
    base_width = font[base_glyph_name].width
    dim_glyph.width = base_width
    
    # Create composite: base glyph at offset (0,0)
    dim_glyph.clear()
    dim_glyph.addComponent(
        base_glyph_name,
        (1, 0, 0, 1, 0, 0)  # identity transform
    )
    
    return dim_glyph


def build_fix_glyph(font, base_glyph_name, fix_glyph_name, preserve_advance=True):
    """Build a .fix glyph from the Bold master with preserved advance width."""
    if base_glyph_name not in font:
        raise ValueError(f"Base glyph '{base_glyph_name}' not found in font")
    
    # We need the Bold version of the glyph
    base_glyph = font[base_glyph_name]
    base_width = base_glyph.width
    
    fix_glyph = font.newGlyph(fix_glyph_name)
    fix_glyph.width = base_width if preserve_advance else None
    
    # Copy outlines from Bold master - in practice this would
    # involve loading the Bold font and copying
    # For now, mark as needing Bold source
    fix_glyph.family_name = "bold_source"
    
    return fix_glyph


def construct_all_alternates(font, base_names, bold_font=None):
    """Construct .dim and .fix glyphs for all A-Z, a-z letters."""
    dim_names = [f"{n}.dim" for n in base_names]
    fix_names = [f"{n}.fix" for n in base_names]
    
    # Build .dim glyphs (composite to base at 0,0)
    for base_name, dim_name in zip(base_names, dim_names):
        build_dim_glyph(font, base_name, dim_name)
    
    # Build .fix glyphs from bold master
    for base_name, fix_name in zip(base_names, fix_names):
        build_fix_glyph(font, base_name, fix_name)
    
    return dim_names, fix_names