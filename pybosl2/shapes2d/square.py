# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/shapes2d/square.py
# FileSummary: Rectangles, squares, polygons, ngons and trapezoid shapes.
# DocCategory: Foundational
# FileGroup: BOSL2

"""Rectangles, squares, polygons, ngons and trapezoid shapes."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, cast

from pybosl2._backend import backend_only

# Import base class and helper functions from shapes2d.base
from pybosl2._helpers import (
    anchor_offset_box as _anchor_offset_box,
)
from pybosl2._helpers import (
    anchor_offset_hull as _anchor_offset_hull,
)
from pybosl2._helpers import (
    arc_points as _arc_points,
)
from pybosl2._helpers import (
    circle_pts as _circle_pts,
)
from pybosl2._helpers import (
    frag_count as _frag_count,
)
from pybosl2._helpers import (
    pick_radius as _pick_radius,
)
from pybosl2._helpers import (
    polar_to_xy as _polar_to_xy,
)
from pybosl2._helpers import (
    rect_path as _rect_path,
)
from pybosl2._helpers import (
    rotate2d as _rotate2d,
)
from pybosl2._native import native
from pybosl2.constants import CENTER
from pybosl2.enums import RectAnchorType
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.vectors import v_theta as _v_theta

from .base import (
    Bosl2Shape2D,
    _adjacent_angle_to_hypotenuse,
    _adjacent_angle_to_opposite,
    _finish,
    _opposite_angle_to_adjacent,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pybosl2._edges_lang import Anchor
    from pybosl2.path2d import Path2D


# Defined once in base.py: five identical copies is the same duplication C-21 is about, and
# only base.py imported the names its own copy referenced.

if TYPE_CHECKING:  # real stub-typed imports for the checker (identical to pre-lazy)
    from pythonscad import circle as _ocircle
    from pythonscad import fill as _ofill
    from pythonscad import hull as _ohull
    from pythonscad import polygon as _opolygon
    from pythonscad import square as _osquare
    from pythonscad import text as _otext
else:
    _ocircle = native("circle")
    _ofill = native("fill")
    _ohull = native("hull")
    _opolygon = native("polygon")
    _osquare = native("square")
    _otext = native("text")


# ---------------------------------------------------------------------------
# Section: 2D Primitives
# ---------------------------------------------------------------------------


@backend_only("csg", neutral="pybosl2.flat.square")
def square(
    size: float | Sequence[float] = 1,
    center: bool | None = None,
    rounding: float | Sequence[float] = 0,
    chamfer: float | Sequence[float] = 0,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Shape2D:
    """Return a rectangle, built via polygon() with BOSL2-style anchor/spin support.

    Args:
        size:     size of the square; a scalar uses the same size for X and Y
        center:   if given, overrides anchor (True -> CENTER, False -> FRONT+LEFT)
        rounding: corner rounding radius, or per-corner list [X+Y+,X-Y+,X-Y-,X+Y-] (default 0)
        chamfer:  corner chamfer size, or per-corner list [X+Y+,X-Y+,X-Y-,X+Y-] (default 0)
        anchor:   anchor point (default CENTER)
        spin:     Z-axis rotation in degrees after anchor (default 0)
        fn: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    Examples:
        .. pythonscad-example::

            from pybosl2 import shapes2d as s2

            s2.square(20).linear_extrude(height=5).show()

    """
    if rounding and chamfer:
        raise Bosl2ValueError("Cannot set both rounding and chamfer at the same time.")
    sz = [float(size), float(size)] if isinstance(size, (int, float)) else [float(v) for v in size]
    use_anchor = anchor
    if center is not None:
        use_anchor = CENTER if center else [-1, -1, 0]
    if rounding != 0 or chamfer != 0:
        path = _rect_path(sz, rounding=rounding, chamfer=chamfer, fn=fn, fa=fa, fs=fs)
        shape = _opolygon(path)
        offset = _anchor_offset_hull(path, use_anchor)
        return _finish(shape, offset, spin or 0, size=sz, anchor=use_anchor)
    shape = _osquare(sz, center=True)
    offset = _anchor_offset_box(sz, use_anchor)
    return _finish(shape, offset, spin or 0, size=sz, anchor=use_anchor)


#: `rect`'s anchor-type vocabulary. Deliberately not `AnchorType`, whose members are "hull",
#: "box" and "intersect": BOSL2 gives `rect()` a box/perimeter choice and the round shapes a
#: hull/intersect one, under the same parameter name.
_RECT_ANCHOR_TYPES = tuple(m.value for m in RectAnchorType)


@backend_only("csg", neutral="pybosl2.flat.rect")
def rect(
    size: float | Sequence[float] = 1,
    rounding: float | Sequence[float] = 0,
    atype: "RectAnchorType | str" = RectAnchorType.BOX,
    chamfer: float | Sequence[float] = 0,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Shape2D:
    """Return a rectangle with optional rounded or chamfered corners.

    Note: negative rounding/chamfer (BOSL2's "external roundover spikes") is not supported here.

    Args:
        size:     size of the rectangle; a scalar uses the same size for X and Y
        rounding: corner rounding radius, or per-corner list [X+Y+,X-Y+,X-Y-,X+Y-] (default 0)
        atype:    what to anchor to: :attr:`~pybosl2.enums.RectAnchorType.BOX`, the bounding box
                  (the default), or :attr:`~pybosl2.enums.RectAnchorType.PERIM`, the rounded or
                  chamfered perimeter. A string still works, since the enum is a ``StrEnum``.
        chamfer:  corner chamfer size, or per-corner list [X+Y+,X-Y+,X-Y-,X+Y-] (default 0)
        anchor:   anchor point (default CENTER)
        spin:     Z-axis rotation in degrees after anchor (default 0)
        fn: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    """
    rl = [float(rounding)] * 4 if isinstance(rounding, (int, float)) else [float(v) for v in rounding]
    cl = [float(chamfer)] * 4 if isinstance(chamfer, (int, float)) else [float(v) for v in chamfer]
    msg = "Cannot set both rounding and chamfer on the same corner."
    assert not any(a and b for a, b in zip(rl, cl, strict=False)), msg
    sz = [float(size), float(size)] if isinstance(size, (int, float)) else list(size)
    path = _rect_path(sz, rounding=rounding, chamfer=chamfer, fn=fn, fa=fa, fs=fs)
    shape = _opolygon(path)
    complex_shape = (rounding != 0 if isinstance(rounding, (int, float)) else any(rounding)) or (
        chamfer != 0 if isinstance(chamfer, (int, float)) else any(chamfer)
    )
    # `rect`'s anchor vocabulary is BOSL2's "box" / "perim", which is *not* `AnchorType`'s
    # "hull" / "box" / "intersect" -- the same parameter name carries two vocabularies, one per
    # shape family, faithfully to BOSL2. So it cannot route through `norm_atype`, and it was
    # validated by nothing: anything other than "perim" fell through to the box branch, so `"prim"`
    # silently anchored to the bounding box. The two differ -- a rounded 20x10 rect anchored LEFT
    # centres at y=0 under "box" and at `5 - rounding` under "perim" -- y=2 for the rounding of 3
    # this comment used to quote without naming it, and 4.0 and 3.0 for roundings of 1 and 2,
    # measured in T152. The anchor lands where the rounded edge is tangent (T116).
    if str(atype) not in _RECT_ANCHOR_TYPES:
        raise Bosl2ValueError(
            f"rect(): atype must be one of {', '.join(repr(a) for a in _RECT_ANCHOR_TYPES)}, got {atype!r}."
        )
    if complex_shape and str(atype) == RectAnchorType.PERIM:
        offset = _anchor_offset_hull(path, anchor)
        return _finish(shape, offset, spin, size=sz, anchor=anchor)
    offset = _anchor_offset_box(sz, anchor)
    return _finish(shape, offset, spin, size=sz, anchor=anchor)


def rect_path(
    size: float | Sequence[float] = 1,
    rounding: float | Sequence[float] = 0,
    chamfer: float | Sequence[float] = 0,
    anchor: Anchor | Sequence[float] = CENTER,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> list[list[float]]:
    """Return the *points* of a (optionally rounded/chamfered) rectangle -- BOSL2's ``rect()`` in its.

    function form, as opposed to :func:`rect` which returns 2-D geometry (a :class:`Bosl2Shape2D`).

    Use this when the rectangle is an input to further path math (e.g. a profile fed to
    :func:`base_bgtk.PolygonPrism`), not something to draw.

    Usage::

        rect_path([20, 4], rounding=[-3, -3, 0, 0], anchor=TOP + LEFT)

    Args:
        size:     [x, y] size (or a single number for a square)
        rounding: corner radius; a single value or per-corner list. Negative = concave.
        chamfer:  corner chamfer; a single value or per-corner list
        anchor:   BOSL2 anchor the path is translated onto (default CENTER)
        fn: number of fragments for circle resolution. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: minimum fragment angle for circle resolution. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: minimum fragment size for circle resolution. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    Note:
        For small radii this can emit one more point per corner than the real BOSL2 does
        (BOSL2 rounds the corner-arc segment count, this rounds up); the arc geometry is
        identical, only the sampling differs.

    """
    sz = [float(size), float(size)] if isinstance(size, (int, float)) else [float(v) for v in size]
    path = _rect_path(sz, rounding=rounding, chamfer=chamfer, fn=fn, fa=fa, fs=fs)
    offset = _anchor_offset_box(sz, anchor)
    return [[float(p[0]) + offset[0], float(p[1]) + offset[1]] for p in path]


@backend_only("csg", neutral="pybosl2.flat.polygon")
def polygon(
    path: Path2D,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
) -> Bosl2Shape2D:
    """Return a polygon with anchor/spin support.

    Args:
        path:   polygon path
        anchor: anchor point (default CENTER)
        spin:   Z-axis rotation in degrees after anchor (default 0)

    """
    from pybosl2.path2d import Path2D as _Path2D
    from pybosl2.paths import require_path

    path = cast("Path2D", require_path(path, "path", "polygon", _Path2D))
    # Iterating a Path2D yields numpy rows: the native accepts them, but no annotation of
    # `polygon()` describes that, and every other native polygon call in this package already
    # hands over plain floats because the FFI boundary rejects numpy scalars elsewhere (T124).
    return _finish(_opolygon([[float(point[0]), float(point[1])] for point in path]), anchor, spin)


# ---------------------------------------------------------------------------
# Section: Polygons
# ---------------------------------------------------------------------------


def _ngon_treatment_inset(sides: int, radius: float, rounding: float, chamfer: float) -> float:
    """Return how far a corner treatment pulls a vertex in, or refuse a size that cannot fit.

    Both treatments inset the vertex by ``amount / sin(half_angle)`` along its own axis, so the
    inset is shared; the limits are **not**, and conflating them is the defect T157 found.

    * A **rounding**'s arcs meet exactly when ``inset >= radius``, so that is its limit and it is
      the one BOSL2 states. Measured exact against the field right up to it.
    * A **chamfer**'s face reaches ``chamfer * cot(180/n)`` either side of the inset vertex, which
      runs out of room far sooner: it has to stay inside its own half-step, or neighbouring faces
      cross and the outline self-intersects. For a 12-gon of radius 10 the two limits are 9.66 and
      0.668 -- a factor of 14 -- and every crossed shape in between was built and extruded in
      silence, because the rounding's guard was the only one there (SPEC E-8).

    Args:
        sides: the number of sides.
        radius: the circumradius.
        rounding: the rounding asked for, or 0.
        chamfer: the chamfer asked for, or 0.

    Returns:
        The inset, in mm.

    Raises:
        Bosl2ValueError: if the treatment is too large for this polygon, with the limit named.

    """
    half_angle = math.radians((180 - 360.0 / sides) / 2)
    inset = (chamfer or rounding) / math.sin(half_angle)
    if inset >= radius:
        treatment = "chamfer" if chamfer else "rounding"
        raise Bosl2ValueError(
            f"{treatment} value {chamfer or rounding} is too large for a {sides}-gon of radius {radius}."
        )
    step = math.radians(180.0 / sides)
    limit = radius / (1 / math.tan(step) ** 2 + 1 / math.cos(step))
    if chamfer > limit:
        raise Bosl2ValueError(
            f"chamfer value {chamfer} is too large for a {sides}-gon of radius {radius}: "
            f"above {limit:.6g} the chamfer faces of neighbouring corners cross each "
            f"other. Use a smaller chamfer, or more sides."
        )
    return inset


def _regular_ngon_path(
    sides: int,
    radius: float,
    rounding: float = 0,
    chamfer: float = 0,
    realign: bool = False,
    align_tip: Sequence[float] | None = None,
    align_side: Sequence[float] | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> list[list[float]]:
    if not rounding and not chamfer:
        path = _circle_pts(radius, sides)
    else:
        if rounding and chamfer:  # pragma: no cover
            # defensive: regular_ngon(), the only caller, rejects the combination before it builds
            # the path.
            raise Bosl2ValueError("Cannot set both rounding and chamfer at the same time on an n-gon.")
        half_angle = math.radians((180 - 360.0 / sides) / 2)
        inset: float = _ngon_treatment_inset(sides, radius, rounding, chamfer)
        steps = max(1, int(_frag_count(radius, fn, fa, fs) // sides))
        path2: list[list[float]] = []
        for i in range(sides):
            a = 360 - i * 360.0 / sides
            p = _polar_to_xy(radius - inset, a)
            if chamfer:
                half_angle = math.radians(180.0 / sides)
                chamf_len = chamfer / math.sin(half_angle) * math.cos(half_angle)
                c1 = [
                    p[0] + chamf_len * math.cos(math.radians(a - 90)),
                    p[1] + chamf_len * math.sin(math.radians(a - 90)),
                ]
                c2 = [
                    p[0] + chamf_len * math.cos(math.radians(a + 90)),
                    p[1] + chamf_len * math.sin(math.radians(a + 90)),
                ]
                path2.append(c1)
                path2.append(c2)
            else:
                path2.extend(_arc_points(steps, rounding, a + 180.0 / sides, -360.0 / sides, p))
        maxx_idx = max(range(len(path2)), key=lambda k: path2[k][0])
        path = path2[maxx_idx:] + path2[:maxx_idx]
    extra_rot = 0.0
    if align_tip is not None:
        extra_rot += math.degrees(math.atan2(align_tip[1], align_tip[0]))
    elif align_side is not None:
        extra_rot += math.degrees(math.atan2(align_side[1], align_side[0])) + 180.0 / sides
    if realign:
        extra_rot -= 180.0 / sides
    if extra_rot:
        path = [_rotate2d(p, extra_rot) for p in path]
    return path


@backend_only("csg")
def regular_ngon(
    sides: int = 6,
    radius: float | None = None,
    diameter: float | None = None,
    outer_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_radius: float | None = None,
    inner_diameter: float | None = None,
    side: float | None = None,
    rounding: float = 0,
    chamfer: float = 0,
    realign: bool = False,
    align_tip: Sequence[float] | None = None,
    align_side: Sequence[float] | None = None,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Shape2D:
    """Return a regular N-gon (equilateral, equiangular polygon), built directly with polygon().

    Note: BOSL2's outer-radius parameter is named `or`, which collides with the Python
    keyword `or`; it is exposed here as `outer_radius` instead.

    Args:
        sides:          number of sides (default 6)
        radius:         outside radius, at the points
        outer_radius:   outside radius, at the points (BOSL2 ``or``)
        diameter:       outside diameter, at the points
        outer_diameter: outside diameter, at the points
        inner_radius:   inside radius, at the center of the sides
        inner_diameter: inside diameter, at the center of the sides
        side:           length of each side
        rounding:       rounding radius for the tips of the polygon (default 0)
        chamfer:        chamfer size for the tips of the polygon (default 0)
        realign:        put the midpoint of the last edge (instead of vertex 0) on the X+ axis (default False)
        align_tip:      rotate so the first vertex points in this 2-D direction (applied before spin)
        align_side:     rotate so the normal of side 0 points in this 2-D direction (applied before spin)
        anchor:         anchor point (default CENTER)
        spin:           Z-axis rotation in degrees after anchor (default 0)
        fn: arc smoothness overrides for rounded tips. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: arc smoothness overrides for rounded tips. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: arc smoothness overrides for rounded tips. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    Examples:
        .. pythonscad-example::

            from pybosl2 import shapes2d as s2

            s2.regular_ngon(sides=6, radius=15).linear_extrude(height=5).show()

    """
    if rounding and chamfer:
        raise Bosl2ValueError("Cannot set both rounding and chamfer at the same time.")
    if sides < 3:
        raise Bosl2ValueError(f"regular_ngon(): sides must be 3 or more, got {sides}.")
    sc = 1 / math.cos(math.radians(180.0 / sides))
    ir_s = inner_radius * sc if inner_radius is not None else None
    id_s = inner_diameter * sc if inner_diameter is not None else None
    side_s = side / 2 / math.sin(math.radians(180.0 / sides)) if side is not None else None
    dflt_val: float = side_s if side_s is not None else 0.0
    rad = _pick_radius(
        radius1=ir_s,
        diameter1=id_s,
        radius2=outer_radius,
        diameter2=outer_diameter,
        radius=radius,
        diameter=diameter,
        dflt=dflt_val,
    )
    if rad is None or rad <= 0:
        # _pick_radius() falls back to dflt, which is 0.0 when the caller named no size at all, so
        # `is None` alone never fires: the call used to return a polygon of coincident points whose
        # bounds() was infinite rather than raising (SPEC E-5).
        raise Bosl2ValueError(
            f"regular_ngon(): needs a size -- give radius, diameter, outer_radius, outer_diameter, "
            f"inner_radius, inner_diameter or side (got {rad})."
        )
    path = _regular_ngon_path(
        sides,
        rad,
        rounding=rounding,
        chamfer=chamfer,
        realign=realign,
        align_tip=align_tip,
        align_side=align_side,
        fn=fn,
        fa=fa,
        fs=fs,
    )
    shape = _opolygon(path)
    offset = _anchor_offset_hull(path, anchor)
    return _finish(shape, offset, spin)


@backend_only("csg")
def pentagon(
    radius: float | None = None,
    diameter: float | None = None,
    outer_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_radius: float | None = None,
    inner_diameter: float | None = None,
    side: float | None = None,
    rounding: float = 0,
    chamfer: float = 0,
    realign: bool = False,
    align_tip: Sequence[float] | None = None,
    align_side: Sequence[float] | None = None,
    *,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Shape2D:
    """Return a regular pentagon. See regular_ngon() for argument details.

    Args:
        radius: Radius to a vertex.
        diameter: Diameter to a vertex, instead of *radius*.
        outer_radius: Radius of the circumscribed circle.
        outer_diameter: Diameter of the circumscribed circle.
        inner_radius: inside radius, at the center of the sides.
        inner_diameter: inside diameter, at the center of the sides.
        side: length of each side.
        rounding: Corner rounding radius (CSG backend only).
        chamfer: chamfer size for the tips of the polygon (default 0)
        realign: Rotate by half a side (CSG backend only).
        align_tip: rotate so the first vertex points in this 2-D direction (applied before spin)
        align_side: rotate so the normal of side 0 points in this 2-D direction (applied before spin)
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor (CSG backend only).
        fn: Fragment count for the rounded corners; ambient default when omitted. Omitted, the ambient
            ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back out to fa/fs.
        fa: Minimum fragment angle for the rounded corners. Omitted, the ambient ``use_defaults(fa=...)`` value
            applies.
        fs: Minimum fragment size for the rounded corners. Omitted, the ambient ``use_defaults(fs=...)`` value
            applies.

    """
    return regular_ngon(
        sides=5,
        radius=radius,
        diameter=diameter,
        outer_radius=outer_radius,
        outer_diameter=outer_diameter,
        inner_radius=inner_radius,
        inner_diameter=inner_diameter,
        side=side,
        rounding=rounding,
        chamfer=chamfer,
        realign=realign,
        align_tip=align_tip,
        align_side=align_side,
        anchor=anchor,
        spin=spin,
        fn=fn,
        fa=fa,
        fs=fs,
    )


@backend_only("csg")
def hexagon(
    radius: float | None = None,
    diameter: float | None = None,
    outer_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_radius: float | None = None,
    inner_diameter: float | None = None,
    side: float | None = None,
    rounding: float = 0,
    chamfer: float = 0,
    realign: bool = False,
    align_tip: Sequence[float] | None = None,
    align_side: Sequence[float] | None = None,
    *,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Shape2D:
    """Return a regular hexagon. See regular_ngon() for argument details.

    Args:
        radius: Radius to a vertex.
        diameter: Diameter to a vertex, instead of *radius*.
        outer_radius: Radius of the circumscribed circle.
        outer_diameter: Diameter of the circumscribed circle.
        inner_radius: inside radius, at the center of the sides.
        inner_diameter: inside diameter, at the center of the sides.
        side: length of each side.
        rounding: Corner rounding radius (CSG backend only).
        chamfer: chamfer size for the tips of the polygon (default 0)
        realign: Rotate by half a side (CSG backend only).
        align_tip: rotate so the first vertex points in this 2-D direction (applied before spin)
        align_side: rotate so the normal of side 0 points in this 2-D direction (applied before spin)
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor (CSG backend only).
        fn: Fragment count for the rounded corners; ambient default when omitted. Omitted, the ambient
            ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back out to fa/fs.
        fa: Minimum fragment angle for the rounded corners. Omitted, the ambient ``use_defaults(fa=...)`` value
            applies.
        fs: Minimum fragment size for the rounded corners. Omitted, the ambient ``use_defaults(fs=...)`` value
            applies.

    """
    return regular_ngon(
        sides=6,
        radius=radius,
        diameter=diameter,
        outer_radius=outer_radius,
        outer_diameter=outer_diameter,
        inner_radius=inner_radius,
        inner_diameter=inner_diameter,
        side=side,
        rounding=rounding,
        chamfer=chamfer,
        realign=realign,
        align_tip=align_tip,
        align_side=align_side,
        anchor=anchor,
        spin=spin,
        fn=fn,
        fa=fa,
        fs=fs,
    )


@backend_only("csg")
def octagon(
    radius: float | None = None,
    diameter: float | None = None,
    outer_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_radius: float | None = None,
    inner_diameter: float | None = None,
    side: float | None = None,
    rounding: float = 0,
    chamfer: float = 0,
    realign: bool = False,
    align_tip: Sequence[float] | None = None,
    align_side: Sequence[float] | None = None,
    *,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Shape2D:
    """Return a regular octagon. See regular_ngon() for argument details.

    Args:
        radius: Radius to a vertex.
        diameter: Diameter to a vertex, instead of *radius*.
        outer_radius: Radius of the circumscribed circle.
        outer_diameter: Diameter of the circumscribed circle.
        inner_radius: inside radius, at the center of the sides.
        inner_diameter: inside diameter, at the center of the sides.
        side: length of each side.
        rounding: Corner rounding radius (CSG backend only).
        chamfer: chamfer size for the tips of the polygon (default 0)
        realign: Rotate by half a side (CSG backend only).
        align_tip: rotate so the first vertex points in this 2-D direction (applied before spin)
        align_side: rotate so the normal of side 0 points in this 2-D direction (applied before spin)
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor (CSG backend only).
        fn: Fragment count for the rounded corners; ambient default when omitted. Omitted, the ambient
            ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back out to fa/fs.
        fa: Minimum fragment angle for the rounded corners. Omitted, the ambient ``use_defaults(fa=...)`` value
            applies.
        fs: Minimum fragment size for the rounded corners. Omitted, the ambient ``use_defaults(fs=...)`` value
            applies.

    """
    return regular_ngon(
        sides=8,
        radius=radius,
        diameter=diameter,
        outer_radius=outer_radius,
        outer_diameter=outer_diameter,
        inner_radius=inner_radius,
        inner_diameter=inner_diameter,
        side=side,
        rounding=rounding,
        chamfer=chamfer,
        realign=realign,
        align_tip=align_tip,
        align_side=align_side,
        anchor=anchor,
        spin=spin,
        fn=fn,
        fa=fa,
        fs=fs,
    )


@backend_only("csg")
def right_triangle(
    size: Sequence[float] = (1, 1),
    *,
    center: bool | None = None,
    rounding: float = 0,
    chamfer: float = 0,
    anchor: Anchor | Sequence[float] | None = None,
    spin: float = 0,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Shape2D:
    """Return a right triangle, built directly with polygon().

    Args:
        size:     [width, length] of the right triangle
        center:   True forces anchor=CENTER, False forces anchor=[-1,-1] (default: use anchor=)
        rounding: corner rounding radius (default 0)
        chamfer:  corner chamfer size (default 0)
        anchor:   anchor point (default: [-1,-1], the right-angle corner)
        spin:     Z-axis rotation in degrees after anchor (default 0)
        fn: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    Examples:
        .. pythonscad-example::

            from pybosl2 import shapes2d as s2

            s2.right_triangle(size=[30, 20]).linear_extrude(height=5).show()

    """
    if rounding and chamfer:
        raise Bosl2ValueError("Cannot set both rounding and chamfer at the same time.")
    sz: Sequence[float] = [float(size), float(size)] if isinstance(size, (int, float)) else size
    if anchor is not None:
        use_anchor = anchor
    elif center:
        use_anchor = CENTER
    else:
        use_anchor = [-1, -1, 0]
    corners = [[sz[0] / 2, -sz[1] / 2], [-sz[0] / 2, -sz[1] / 2], [-sz[0] / 2, sz[1] / 2]]
    if rounding or chamfer:
        # Treat the corners in place, the way square() does, rather than growing and shrinking the
        # whole outline: grow-then-shrink restores the sharp corner (so chamfer= did nothing at
        # all), and a lone outward offset rounds the corners but enlarges the triangle.
        from pybosl2.enums import RoundingMethod
        from pybosl2.path2d import Path2D

        path = Path2D(corners, closed=True)
        treated = (
            path.round_corners(method=RoundingMethod.CIRCLE, radius=rounding, fn=fn, fa=fa, fs=fs)
            if rounding
            else path.round_corners(method=RoundingMethod.CHAMFER, joint=chamfer)
        )
        corners = [[float(point[0]), float(point[1])] for point in treated]
    shape = _opolygon(corners)
    offset = _anchor_offset_box(sz, use_anchor)
    return _finish(shape, offset, spin, size=sz, anchor=use_anchor)


def _trapezoid_path(
    height: float,
    width1: float,
    width2: float,
    shift: float,
    chamfer: float | Sequence[float],
    rounding: float | Sequence[float],
    flip: bool,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> list[list[float]]:
    chamfs: list[float] = list(chamfer) if isinstance(chamfer, (list, tuple)) else [chamfer] * 4  # type: ignore[list-item]
    rounds: list[float] = list(rounding) if isinstance(rounding, (list, tuple)) else [rounding] * 4  # type: ignore[list-item]
    srads: list[float] = [rounds[i] if rounds[i] else chamfs[i] for i in range(4)]
    rads = [abs(s) for s in srads]
    base = [
        [width2 / 2 + shift, height / 2],
        [-width2 / 2 + shift, height / 2],
        [-width1 / 2, -height / 2],
        [width1 / 2, -height / 2],
    ]
    angle1 = _v_theta([base[0][0] - base[3][0], base[0][1] - base[3][1]]) - 90
    angle2 = _v_theta([base[1][0] - base[2][0], base[1][1] - base[2][1]]) - 90
    angles = [angle1, angle2, angle2, angle1]
    qdirs = [[1, 1], [-1, 1], [-1, -1], [1, -1]]
    angle_pairs = [
        {
            "pos": (angles[0], 90),
            "flip": (angles[0], -90),
            "neg": (180 + angles[0], 90),
        },
        {
            "pos": (90, 180 + angles[1]),
            "flip": (270, 180 + angles[1]),
            "neg": (90, angles[1]),
        },
        {
            "pos": (180 + angles[2], 270),
            "flip": (180 + angles[2], 90),
            "neg": (angles[2], -90),
        },
        {
            "pos": (-90, angles[3]),
            "flip": (90, angles[3]),
            "neg": (270, 180 + angles[3]),
        },
    ]
    cpath = []
    for i in range(4):
        if rads[i] == 0:
            cpath.append(base[i])
            continue
        hyp = _adjacent_angle_to_hypotenuse(rads[i], angles[i])
        xoff = _adjacent_angle_to_opposite(rads[i], angles[i])
        sign_a = -1 if (srads[i] < 0 and flip) else 1
        a = [xoff * qdirs[i][1] * sign_a, -rads[i] * qdirs[i][1] * sign_a]
        sign_b = 1 if (srads[i] < 0 and not flip) else -1
        b = [a[0] + hyp * qdirs[i][0] * sign_b, a[1]]
        center = [base[i][0] + b[0], base[i][1] + b[1]]
        if srads[i] > 0:
            a0, a1 = angle_pairs[i]["pos"]  # type: ignore[index]
        elif flip:
            a0, a1 = angle_pairs[i]["flip"]  # type: ignore[index]
        else:
            a0, a1 = angle_pairs[i]["neg"]  # type: ignore[index]
        point_count = max(3, math.ceil(_frag_count(rads[i], fn, fa, fs) * abs(a1 - a0) / 360)) if rounds[i] else 2
        cpath.extend(_arc_points(point_count, rads[i], a0, a1 - a0, center))
    return list(reversed(cpath))


@backend_only("csg")
def trapezoid(
    height: float | None = None,
    width1: float | None = None,
    width2: float | None = None,
    angle: float | None = None,
    shift: float = 0,
    chamfer: float | Sequence[float] = 0,
    rounding: float | Sequence[float] = 0,
    flip: bool = False,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> Bosl2Shape2D:
    """Return a trapezoid with parallel front and back sides, built directly with polygon().

    Args:
        height:   Y-axis height of the trapezoid
        width1:   X-axis width of the front end
        width2:   X-axis width of the back end
        angle:    if given in place of height/width1/width2, the missing value is derived from this angle
        shift:    X-axis shift of the back of the trapezoid (default 0)
        rounding: corner rounding radius, or per-corner list [X+Y+,X-Y+,X-Y-,X+Y-] (default 0)
        chamfer:  corner chamfer length, or per-corner list [X+Y+,X-Y+,X-Y-,X+Y-] (default 0)
        flip:     point negative roundings/chamfers forward/back instead of left/right (default False)
        anchor:   anchor point (default CENTER)
        spin:     Z-axis rotation in degrees after anchor (default 0)
        fn: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: arc smoothness overrides for rounded corners. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    Examples:
        .. pythonscad-example::

            from pybosl2 import shapes2d as s2

            s2.trapezoid(height=20, width1=30, width2=15).linear_extrude(height=5).show()

    """
    defined = sum(x is not None for x in (height, width1, width2, angle))
    if defined != 3:
        raise Bosl2ValueError(
            f"trapezoid(): give exactly three of height=, width1=, width2= and angle= (got {defined})."
        )
    if height is None:
        assert width1 is not None
        assert width2 is not None
        assert angle is not None
        height = _opposite_angle_to_adjacent(abs(width2 - width1) / 2, abs(angle))
    if width1 is None:
        assert width2 is not None
        assert angle is not None
        width1 = width2 + 2 * (_adjacent_angle_to_opposite(height, angle) + shift)
    if width2 is None:
        assert width1 is not None
        assert angle is not None
        width2 = width1 - 2 * (_adjacent_angle_to_opposite(height, angle) + shift)
    if not (width1 >= 0):
        raise Bosl2ValueError("Degenerate trapezoid geometry.")
    if not (width2 >= 0):
        raise Bosl2ValueError("Degenerate trapezoid geometry.")
    if not (height > 0):
        raise Bosl2ValueError("Degenerate trapezoid geometry.")
    if not (width1 + width2 > 0):
        raise Bosl2ValueError("Degenerate trapezoid geometry.")
    path = _trapezoid_path(height, width1, width2, shift, chamfer, rounding, flip, fn, fa, fs)
    shape = _opolygon(path)
    offset = _anchor_offset_hull(path, anchor)
    return _finish(shape, offset, spin)
