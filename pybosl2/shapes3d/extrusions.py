# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/shapes3d/extrusions.py
# FileSummary: Text3d, path_text, cross and extrusion-related math helpers.
# DocCategory: Foundational
# FileGroup: BOSL2

"""Text3d, path_text, cross and extrusion-related math helpers."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, cast, overload

from pybosl2._backend import backend_only
from pybosl2._edges_lang import Anchor
from pybosl2._native import native

if TYPE_CHECKING:
    from collections.abc import Sequence

    from openscad import PyOpenSCAD

    from pybosl2._helpers import GlyphPlacement
    from pybosl2.path2d import Path2D
    from pybosl2.path3d import Path3D
    from pybosl2.shapes2d import Bosl2Shape2D
from pybosl2.constants import CENTER
from pybosl2.enums import HAlign, TextAnchorType, VAlign
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.shapes2d import text as _text2d

# Import base class and helper functions from shapes3d.base
from .base import (
    Bosl2Solid,
    _anchor_offset_box3,
    _finish3,
)

if TYPE_CHECKING:  # real stub-typed imports for the checker (identical to pre-lazy)
    from pythonscad import cube as _ocube
    from pythonscad import cylinder as _ocylinder_native
    from pythonscad import hull as _ohull
    from pythonscad import minkowski as _ominkowski
    from pythonscad import polyhedron as _opolyhedron
    from pythonscad import sphere as _osphere_native
    from pythonscad import textmetrics as _otextmetrics
else:
    _ocube = native("cube")
    _ocylinder_native = native("cylinder")
    _ohull = native("hull")
    _ominkowski = native("minkowski")
    _opolyhedron = native("polyhedron")
    _osphere_native = native("sphere")
    _otextmetrics = native("textmetrics")


def _path_glyph(
    place: "GlyphPlacement",
    *,
    size: float,
    font: str,
    language: str,
    script: str,
    fn: int | None,
    fa: float | None,
    fs: float | None,
) -> "PyOpenSCAD":
    """Return one character of a `path_text` string as a raw native 2-D shape, centred on its pen.

    The alignment is fixed rather than a parameter: `path_text` places every letter itself, from
    the layout `plan_path_text` computed, so a typographic placement must not move it as well. The
    shift by half the advance is what puts the glyph's own centre at the point the layout chose.

    Args:
        place: The character and its advance, from :func:`pybosl2._helpers.plan_path_text`.
        size: The resolved font size.
        font: Font family name, resolved by the host's font engine (SPEC B-10).
        language: Language code handed to the font engine.
        script: Script code handed to the font engine.
        fn: Fragment count for the glyph outlines.
        fa: Minimum fragment angle for the glyph outlines.
        fs: Minimum fragment size for the glyph outlines.

    Returns:
        The glyph as a raw native, the letters being composed as natives and wrapped once at the
        end of `path_text`.

    """
    # `Bosl2Shape2D.shape` is the raw native and is typed `Any`, so the cast is what keeps this
    # function's own annotation honest rather than quietly widening it (PLAN T-2).
    return cast(
        "PyOpenSCAD",
        _text2d(
            place.char,
            size=size,
            font=font,
            halign="left",
            valign="baseline",
            language=language,
            script=script,
            fn=fn,
            fa=fa,
            fs=fs,
        )
        .translate([-place.advance / 2.0, 0])
        .shape,
    )


def _advance(char: str, font: str, size: float) -> float:
    """Return how far the pen moves after drawing *char*: the font's advance width for it.

    The CSG half of `path_text(textmetrics=True)`. Not the glyph's ink width, which is a different
    number and the wrong one: ``"I"`` at size 8 advances 2.900 and inks 1.233, and a space advances
    3.700 and inks nothing at all, so laying text out by ink would stack every space on its
    neighbours. The SDF backend asks its own engine the same question
    (`pybosl2.sdf.shapes2d.letter_advances`), because this is a measurement of the font rather than
    of either backend's geometry (SPEC B-10).

    Args:
        char: The character to measure.
        font: Font family name, resolved by the host's font engine.
        size: Font size.

    Returns:
        The advance width, in the same units as *size*.

    """
    # The stub types every value of the metrics dict as `float | list[float]`, so the subscript
    # needs its narrowing spelled out (T124).
    return float(cast("Sequence[float]", _otextmetrics(char, font=font, size=size)["advance"])[0])


def _interior_fillet_path(radius: float, angle: float, overlap: float, sides: int) -> list[list[float]]:
    """Return the 2-D cross-section of an interior_fillet(): the wedge bounded by the corner point, the.

    two tangent points on each wall (distance radius/tan(angle/2) from the corner), and the concave arc
    of radius *radius* joining them (center at distance radius/sin(angle/2) from the corner along the
    bisector) -- the generalization to arbitrary *angle* of the classic `cube() - cylinder()`
    quarter-round fillet at angle=90. Each straight wall edge is extended *overlap* past the ideal
    corner point so the piece unions cleanly onto both adjoining faces instead of meeting them at
    an exact, potentially non-manifold, edge.
    """
    from pybosl2._helpers import arc_points as _arc_points

    half = math.radians(angle / 2)
    tlen = radius / math.tan(half) if radius > 0 else 0.0
    p0 = [tlen, 0.0]
    p1 = [tlen * math.cos(math.radians(angle)), tlen * math.sin(math.radians(angle))]
    flap0 = [-overlap, 0.0]
    flap1 = [
        -overlap * math.cos(math.radians(angle)),
        -overlap * math.sin(math.radians(angle)),
    ]
    if radius <= 0:
        return [flap0, p0, p1, flap1]

    dist = radius / math.sin(half)
    center = [dist * math.cos(half), dist * math.sin(half)]
    start_a = math.degrees(math.atan2(p0[1] - center[1], p0[0] - center[0]))
    end_a = math.degrees(math.atan2(p1[1] - center[1], p1[0] - center[0]))
    sweep = ((end_a - start_a + 180) % 360) - 180
    arc_n = max(2, round(sides * abs(sweep) / 360)) + 1
    arc = _arc_points(arc_n, radius, start_a, sweep, center)
    return [flap0] + arc + [flap1]


# ---------------------------------------------------------------------------
# Section: Text
# ---------------------------------------------------------------------------


@backend_only("csg")
def text3d(
    text: str,
    height: float | None = None,
    size: float | None = None,
    font: str = "Liberation Sans",
    halign: "HAlign | str | None" = None,
    valign: "VAlign | str | None" = None,
    spacing: float = 1.0,
    direction: str = "ltr",
    language: str = "en",
    script: str = "latin",
    *,
    atype: "TextAnchorType | str | None" = None,
    center: bool = False,
    anchor: "Anchor | Sequence[float] | None" = None,
    spin: float = 0,
    orient: Anchor | Sequence[float] = Anchor.TOP,
    em: float | None = None,
    thickness: float | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Solid:
    """Return 3-D extruded text, with anchor/spin/orient support.

    Args:
        text:      text to create
        height:    extrusion depth (default 1). Give this or *thickness*, not both
        size:      OpenSCAD's font size -- the em divided by 0.72 (default 10). Give this or
                   *em*, not both
        font:      font to use (default "Liberation Sans"), resolved by the host's font
                   engine. An unknown name does **not** raise: the engine substitutes,
                   silently and differently per machine (SPEC B-10)
        halign:    horizontal alignment: "left", "center", "right" (overrides anchor)
        valign:    vertical alignment: "top", "center", "baseline", "bottom" (overrides anchor)
        spacing:   relative spacing multiplier between characters (default 1.0)
        direction: text direction: "ltr", "rtl", "ttb", "btt" (default "ltr")
        language:  language the text is in (default "en")
        script:    script the text is in (default "latin")
        atype:     what a y-centred anchor means (BOSL2 ``atype=``):
                   :attr:`~pybosl2.enums.TextAnchorType.BASELINE`, the default, makes it sit the
                   letters on the origin, and
                   :attr:`~pybosl2.enums.TextAnchorType.YCENTER` makes them straddle it. Omitted,
                   it follows *center*, as BOSL2's does.
        center:    centre the text on the origin: `anchor=CENTER` **and**
                   ``atype=YCENTER`` together, which is BOSL2's ``center=true`` and the way to ask
                   for text that is actually centred -- a y-centred anchor alone leaves the
                   letters on the baseline (T152)
        anchor:    anchor point in the anchor language (default the baseline-left corner,
                   ``(-1, 0, -1)``, or the centre when *center* is set), as every other
                   constructor takes it (SPEC C-10, PLAN O-6b).
                   *valign* is derived from its Y component when not given, which is where the
                   old ``"baseline[...]"`` string carried the typographic half (T39)
        spin:      Z-axis rotation in degrees (default 0)
        orient:    direction to rotate the top towards (default UP)
        em:        the em square -- the font's own size, unscaled. ``em=10`` is ``size=7.2``
                   (BOSL2's ``u_mul(em, 0.72)``); giving it beside *size* raises (SPEC D-5). It
                   sets the anchor box too, which is ``size x size x height`` as BOSL2's is
        thickness: BOSL2's other name for *height*; one depth, two spellings (SPEC C-21)
        fn: number of fragments for circle resolution. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: minimum fragment angle for circle resolution. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: minimum fragment size for circle resolution. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    Examples:
        .. pythonscad-example::

            from pybosl2 import text3d

            text3d("BOSL2", size=10, height=3).show()

    """
    # The typographic half of the placement is one rule shared with the SDF backend's `text3d`,
    # which builds the same glyph outlines into a field (SPEC PAR-1, B-10). Imported here rather
    # than at the top because `_helpers` imports this package back (PLAN M-5).
    from pybosl2._helpers import text_depth, text_placement, text_size

    size = text_size(size, em)
    height = text_depth(height, thickness)

    # BOSL2's own two defaults, in its own order: `center` picks the anchor and what a y-centred
    # anchor means, and either can still be given explicitly (SPEC B2-1).
    if atype is None:
        atype = TextAnchorType.YCENTER if center else TextAnchorType.BASELINE
    if anchor is None:
        anchor = Anchor.CENTER if center else (-1, 0, -1)
    av, ha, va = text_placement(anchor, halign, valign, atype)
    flat = _text2d(
        text,
        size=size,
        font=font,
        halign=ha,
        valign=va,
        spacing=spacing,
        direction=direction,
        language=language,
        script=script,
        fn=fn,
        fa=fa,
        fs=fs,
    )
    # .shape: _text2d() hands back a Bosl2Shape2D, but everything below works on raw natives
    # (_finish3) and the result is wrapped once, at the end.
    shape = flat.shape.linear_extrude(height=height, center=True, fn=fn, fa=fa, fs=fs)
    offset = _anchor_offset_box3([size, size, height], [0, 0, av[2]])
    return _finish3(shape, offset, spin, orient, size=None, anchor=av)


@overload
def path_text(
    path: Path3D,
    text: str,
    font: str = "Liberation Sans",
    size: float = 10,
    thickness: float | None = None,
    lettersize: float | Sequence[float] | None = None,
    offset: float = 0,
    reverse: bool = False,
    normal: Sequence[float] | Sequence[Sequence[float]] | None = None,
    top: Sequence[float] | Sequence[Sequence[float]] | None = None,
    *,
    center: bool = False,
    textmetrics: bool = False,
    kern: float | Sequence[float] = 0,
    language: str = "en",
    script: str = "latin",
    height: float | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Solid: ...
@overload
def path_text(
    path: Path2D,
    text: str,
    font: str = "Liberation Sans",
    size: float = 10,
    thickness: float | None = None,
    lettersize: float | Sequence[float] | None = None,
    offset: float = 0,
    reverse: bool = False,
    normal: Sequence[float] | Sequence[Sequence[float]] | None = None,
    top: Sequence[float] | Sequence[Sequence[float]] | None = None,
    *,
    center: bool = False,
    textmetrics: bool = False,
    kern: float | Sequence[float] = 0,
    language: str = "en",
    script: str = "latin",
    height: float | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> "Bosl2Shape2D": ...


@backend_only("csg")
def path_text(
    path: Path2D | Path3D,
    text: str,
    font: str = "Liberation Sans",
    size: float = 10,
    thickness: float | None = None,
    lettersize: float | Sequence[float] | None = None,
    offset: float = 0,
    reverse: bool = False,
    normal: Sequence[float] | Sequence[Sequence[float]] | None = None,
    top: Sequence[float] | Sequence[Sequence[float]] | None = None,
    *,
    center: bool = False,
    textmetrics: bool = False,
    kern: float | Sequence[float] = 0,
    language: str = "en",
    script: str = "latin",
    height: float | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> "Bosl2Solid | Bosl2Shape2D":
    """Place text characters along a path.

    A 3-D *path* gives extruded letters (a :class:`~pybosl2.shapes3d.Bosl2Solid`); a 2-D *path*
    gives flat letters (a :class:`~pybosl2.shapes2d.Bosl2Shape2D`), matching BOSL2, where a 2-D
    path yields a 2-D region.

    Args:
        path:        path to place the text on, a Path2D (flat letters) or Path3D (extruded)
        text:        text to create
        font:        font to use (default "Liberation Sans"), resolved by the host's font
                     engine. An unknown name does **not** raise: the engine substitutes,
                     silently and differently per machine (SPEC B-10)
        size:        font size divided by 0.72 (default 10)
        thickness:   depth of the letters (not allowed for a 2-D path)
        height:      BOSL2's other name for *thickness*; one depth, two spellings (SPEC C-21)
        lettersize:  scalar or array giving the size of the letters
        center:      center text on the path instead of starting at the first point (default False)
        offset:      distance to shift letters "up" towards the reader (default 0, 3-D paths only)
        normal:      direction(s) pointing towards the reader of the text (3-D paths only)
        top:         direction(s) pointing towards the top of the text
        reverse:     reverse the letters if true (default False, 3-D paths only)
        textmetrics: use the experimental textmetrics feature when lettersize is not given (default False)
        kern:        scalar or array giving per-letter size adjustments (default 0)
        language:    language the text is in (default "en"), handed to the font engine per glyph
        script:      script the text is in (default "latin"), handed to the font engine per glyph
        fn: number of fragments for circle resolution. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: minimum fragment angle for circle resolution. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: minimum fragment size for circle resolution. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    """
    # `_helpers` and `pybosl2.paths` are imported inside the call rather than at the top for two
    # separate reasons. `_helpers` imports this package back, so the edge is a genuine cycle
    # (PLAN M-5). And `pybosl2.paths` uses numpy, which isn't always loadable inside the real
    # PythonSCAD app -- a hardened-runtime-signed build combined with an ad-hoc-signed or
    # unsigned numpy install fails library validation -- so everything else in this file stays
    # free of it.
    from pybosl2._helpers import plan_path_text, text_depth

    # Two names for one depth (SPEC C-21): BOSL2 takes `thickness`, `height` and `h` here and
    # collapses them. `None` is not a default of 1 -- it means "do not extrude", which a 2-D
    # path requires -- so the shared resolver runs only when one of the two was given.
    thickness = None if height is None and thickness is None else text_depth(height, thickness)
    from pybosl2.shapes2d import Bosl2Shape2D as _Bosl2Shape2D

    # The layout is one rule shared with the SDF backend's `path_text`, which places the same
    # glyphs in a field (SPEC PAR-4, B-10). Only the two steps that need a backend are here:
    # making a glyph, and extruding it.
    dim, depth, placements = plan_path_text(
        path,
        text,
        size=size,
        thickness=thickness,
        lettersize=lettersize,
        offset=offset,
        reverse=reverse,
        normal=normal,
        top=top,
        center=center,
        kern=kern,
        advances=(lambda: [_advance(ch, font, size) for ch in text]) if textmetrics else None,
    )

    letters = []
    for place in placements:
        glyph = _path_glyph(place, size=size, font=font, language=language, script=script, fn=fn, fa=fa, fs=fs)
        letter = (
            glyph.linear_extrude(height=depth, fn=fn, fa=fa, fs=fs).translate([0.0, 0.0, offset - depth / 2.0])
            if dim == 3
            else glyph
        )
        letters.append(letter.multmatrix(place.matrix).translate(place.point))

    result = letters[0]
    for letter in letters[1:]:
        result = result | letter

    # A 2-D path lays the letters out flat, so the result is 2-D geometry: wrapping it as a
    # Bosl2Solid would hand back a "solid" that no 3-D operation can use.
    if dim == 2:
        return _Bosl2Shape2D(result, size=None, anchor=CENTER)
    return Bosl2Solid(result, size=None, anchor=CENTER)


def _s2cross(
    size: float | Sequence[float] = (10, 10),
    arm_width: float | Sequence[float] | None = None,
) -> "Bosl2Shape2D":
    """Return the 2‑D cross polygon as a Bosl2Shape2D (internal helper for the 3‑D cross)."""
    from pybosl2.shapes2d import cross as _cross2d

    return _cross2d(size=size, arm_width=arm_width)


@backend_only("csg")
def cross(
    size: float | Sequence[float] = (10, 10),
    height: float | None = None,
    arm_width: float | Sequence[float] | None = None,
    length: float | None = None,
    *,
    center: bool | None = None,
    anchor: Anchor | Sequence[float] = Anchor.CENTER,
    spin: float = 0,
    orient: Anchor | Sequence[float] = Anchor.TOP,
) -> Bosl2Solid:
    """Return a 3-D cross (plus) shape: two perpendicular centred rectangular prisms.

    Builds from the 2‑D :func:`~pybosl2.shapes2d.cross` polygon linear-extruded to *height*.

    Args:
        size:      overall XY size, a scalar square or ``[width, length]``
                   (default ``[10, 10]``).
        height:    Z-axis thickness (mutually exclusive with *length*).
        arm_width: width of each arm; a scalar or ``[horizontal, vertical]`` pair.
                   When *None* (default) the arms are one-third of the overall size.
        length:    alias for *height*.
        center:    centre alignment (default True).
        anchor:    anchor point (default Anchor.CENTER).
        spin:      Z-axis rotation in degrees after anchor (default 0).
        orient:    direction to rotate the top towards, after spin (default Anchor.TOP).

    Returns:
        A :class:`Bosl2Solid`.

    Examples:
        .. pythonscad-example::

            from pybosl2 import cross

            cross(size=30, height=5).show()

    """
    h = height if height is not None else length
    if not h:
        raise Bosl2ValueError("cross(): needs a positive height= (or its synonym length=).")
    if not (h > 0):
        raise Bosl2ValueError("cross(): need a positive height or length.")
    use_center = center if center is not None else True
    use_anchor = anchor
    if center is not None:
        use_anchor = Anchor.CENTER if center else Anchor.BOTTOM
    sz2d = [float(size)] * 2 if isinstance(size, (int, float)) else [float(size[0]), float(size[1])]
    sz3d = [sz2d[0], sz2d[1], float(h)]
    profile = _s2cross(size=sz2d, arm_width=arm_width)
    body = profile.linear_extrude(height=float(h), center=use_center)
    offset = _anchor_offset_box3(sz3d, use_anchor)
    return _finish3(body.shape, offset, spin, orient, size=sz3d, anchor=use_anchor)


def lofted_prism(
    sections: "Sequence[Sequence[Sequence[float]]]",
    heights: "Sequence[float]",
) -> Bosl2Solid:
    """Return the solid between stacked 2-D sections (SPEC PAR-1).

    The CSG half of a loft, and the short half: a stack of corresponding rings *is* a vertex grid,
    so :meth:`~pybosl2.vnf.VNF.vertex_array` builds the surface and the caps, and the solid is that
    mesh. The SDF half reads the same sections as a field, interpolating each vertex at the point's
    own height, which is where the work is (:func:`pybosl2.sdf.shapes3d.lofted_prism`); what both
    share is the rule for what makes a loft -- one check, in `plan_lofted_prism` (PAR-4).

    Every vertex corresponds across sections, which is what makes the interpolation on the other
    backend mean anything: the rings carry equal counts, and a vertex that disappears between two
    rings is given as a duplicate of the one it merges into.

    Args:
        sections: one closed ring of ``[x, y]`` points per station, all the same length and each
            with at least three points.
        heights: each section's ``z``, strictly increasing and one per section. The solid is built
            *where those heights put it*, as the rest of the extrusion family is
            (``linear_extrude`` runs from 0 to its height): the sections carry coordinates, so
            moving them under the caller would be answering a question they did not ask.

    Returns:
        The lofted solid.

    Raises:
        Bosl2ValueError: If the sections cannot be lofted -- fewer than two, mismatched counts,
            fewer than three points, or heights that do not increase -- naming which.

    Examples:
        .. pythonscad-example::

            from pybosl2 import lofted_prism

            square = [[-10, -10], [10, -10], [10, 10], [-10, 10]]
            waist = [[-4, -4], [4, -4], [4, 4], [-4, 4]]
            lofted_prism([square, waist, square], [0, 10, 20]).show()

    """
    from pybosl2._helpers import plan_lofted_prism
    from pybosl2.caps import CapType
    from pybosl2.path3d import Path3D
    from pybosl2.vnf import VNF

    rings, levels, _reference = plan_lofted_prism(sections, heights)
    grid = [Path3D([[point[0], point[1], level] for point in ring]) for ring, level in zip(rings, levels, strict=True)]
    mesh = VNF.vertex_array(grid, caps=CapType.BUTT, col_wrap=True)
    return cast("Bosl2Solid", mesh.polyhedron())
