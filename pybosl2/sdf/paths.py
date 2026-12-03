# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause


# The SDF distance-field machinery the shape layers build on: the exact/decomposed polygon SDF
# (convex fast path, convex-deficiency decomposition for concave outlines, unsigned outline
# distance), the per-corner rounded/chamfered rect SDF, the 2-D convex hull, and the shared SDF
# utilities (_lv_hypot/_radius/_PENALTY). Path2D data is numpy throughout (see as_points()); only the
# native boundaries get plain-python lists.
#
# General-purpose path/bezier utilities (tangents, cut points, round_corners, superformula/egg
# outlines, Bezier sampling, ...) are NOT duplicated here -- pybosl2's own modules are canonical:
# pybosl2.paths.Path2D, pybosl2.beziers.Bezier, pybosl2.rounding.round_corners, pybosl2.shapes2d.egg/supershape
# and pybosl2.geometry. Use those directly.
#

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, NamedTuple

import numpy as np

from pybosl2.enums import EdgeMode
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.geometry import vector_angle3 as _vector_angle3
from pybosl2.path2d import Path2D
from pybosl2.paths import require_path
from pybosl2.sdf._libfive import LVTree, lv
from pybosl2.sdf.edges import _pick_radius

if TYPE_CHECKING:
    from collections.abc import Sequence

    from numpy.typing import ArrayLike, NDArray

    from pybosl2.paths import Path

    _VecLike = Sequence[float] | NDArray[np.float64]


def as_path_list(
    paths: "Path2D | Sequence[Path2D]", parameter: str = "paths", function: str = "as_path_list"
) -> list[NDArray[np.float64]]:
    """Normalize one `Path2D`, or a sequence of them, to a list of (n, 2) float arrays.

    This is the multi-outline entry-point convention polygon2d()/region2d()/polygon_prism()
    share. It used to accept any array-like spelling and *guess* which it had been given, by
    looking at whether the first element's first item was itself a sequence -- which is exactly
    the ambiguity SPEC C-7a removes. A `Path2D` says outright which it is, so there is nothing
    left to guess: one path, or several.

    Args:
        paths: one outline, or a sequence of them.
        parameter: the caller's parameter name, so a refusal points at the caller's argument.
        function: the caller's function name, for the same reason.

    Returns:
        One (n, 2) float array per outline.

    Raises:
        Bosl2ValueError: If `paths` is not a `Path2D` or a sequence of them (C-7b).

    """
    from collections.abc import Sequence as _Sequence

    from pybosl2.paths import Path as _PathBase
    from pybosl2.paths import require_path, require_paths

    if isinstance(paths, _PathBase):
        return [as_points(require_path(paths, parameter, function, Path2D))]
    if (
        isinstance(paths, _Sequence)
        and not isinstance(paths, (str, bytes))
        and len(paths) > 0
        and not isinstance(paths[0], _PathBase)
    ):
        # Raw points, either as one outline or as several. Deferring to require_paths() here would
        # say "paths[0] must be a Path2D" -- and for one raw outline, paths[0] is a *point*, so the
        # index would send the caller to wrap the wrong thing.
        raise Bosl2ValueError(
            f"{function}(): {parameter} must be a Path2D, or a sequence of them, not raw points -- "
            f"wrap one outline with Path2D(points), or wrap each of several."
        )
    return [as_points(p) for p in require_paths(paths, parameter, function, Path2D)]


def as_points(pts: ArrayLike) -> NDArray[np.float64]:
    """Normalize any array-like into the library-wide 2-D point path: an ``(n, 2)`` float array.

    Accepts lists, tuples, arrays, and Vec-ish rows. Per the project convention, path data is
    numpy everywhere INSIDE the libraries -- but must be converted with ``.tolist()`` before
    crossing any native boundary (frep bounds, ``polygon()``, ``translate()``, the osuse FFI):
    raw ndarrays there raise SystemError/TypeError and poison the interpreter.

    Args:
        pts: The points to operate on.

    """
    arr = np.asarray(pts, dtype=float)
    if not (arr.ndim == 2):
        raise Bosl2ValueError(f"expected a point path, got shape {arr.shape}")
    return arr


# Penalty multiplier used to push a quadrant candidate's SDF value far above any other
# candidate's real value once outside its own quadrant (see module docstring). Dimensionless;
# the mask itself already carries the right length units, so this just needs to be
# comfortably larger than 1 -- 10000 gives a huge safety margin without risking float
# precision issues at typical (mm-scale) board-game part sizes.
_PENALTY = 10000.0
_SQRT2 = math.sqrt(2)


def _radius(
    radius1: float | None = None,
    diameter1: float | None = None,
    radius2: float | None = None,
    diameter2: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    dflt: float = 1,
) -> float:
    """_pick_radius(), guaranteed non-None since `dflt` is always a real number here -- unlike.

    _pick_radius() itself, whose `dflt: None` default means its return type is `float | None`
    even when a caller always passes a concrete `dflt`. Not for callers that genuinely need to
    tell "not specified" apart from a real radius (see torus()/tube(), which call
    _pick_radius() directly with `dflt=None`).
    """
    result = _pick_radius(
        radius1=radius1,
        diameter1=diameter1,
        radius2=radius2,
        diameter2=diameter2,
        radius=radius,
        diameter=diameter,
        dflt=dflt,
    )
    assert result is not None
    return float(result)


def _lv_hypot(a: LVTree, b: LVTree) -> LVTree:
    return lv.sqrt(a * a + b * b)


def _rect2d(u: float, v: float, bu: float, bv: float, amount: list[float], mode: EdgeMode | list[EdgeMode]) -> float:
    """2-D SDF of a `2*bu` x `2*bv` rectangle centered at the origin, with an independent.

    per-corner edge treatment -- rounding radius or chamfer size, per `mode` (one
    :class:`~pybosl2.enums.EdgeMode` for all four corners, or a per-corner list) -- given by
    `amount[i]` at each of its 4 corners. `amount` is indexed the same way as
    pybosl2.shapes3d.EDGE_OFFSETS's per-axis rows: [(-,-), (+,-), (-,+), (+,+)] in (u, v) sign.
    """
    corner_modes = [mode] * 4 if isinstance(mode, EdgeMode) else list(mode)
    candidates = []
    for ci, (su, sv, a) in enumerate(((-1, -1, amount[0]), (1, -1, amount[1]), (-1, 1, amount[2]), (1, 1, amount[3]))):
        cmode = corner_modes[ci]
        if cmode == EdgeMode.ROUND:
            # Rounding is a Minkowski sum: shrink the rect by r, then re-offset the corner
            # outward by r via the hypot() term -- qu/qv are shifted by +r accordingly.
            qu = lv.abs(u) - bu + a
            qv = lv.abs(v) - bv + a
            base = lv.min(lv.max(qu, qv), 0) + _lv_hypot(lv.max(qu, 0), lv.max(qv, 0)) - a
        else:
            assert cmode == EdgeMode.CHAMFER
            # Chamfer is a plane cut: intersect the two plain axis-aligned half-planes with
            # a third diagonal half-plane `a` in from the sharp corner. qu/qv are NOT shifted
            # by `a` here (unlike rounding) -- only the diagonal term is.
            qu = lv.abs(u) - bu
            qv = lv.abs(v) - bv
            base = lv.max(lv.max(qu, qv), (qu + qv + a) / _SQRT2)
        mask = lv.max(0, -su * u) + lv.max(0, -sv * v)
        candidates.append(base + _PENALTY * mask)
    return lv.min(lv.min(candidates[0], candidates[1]), lv.min(candidates[2], candidates[3]))  # type: ignore[no-any-return]


def _polygon_sdf_xy(x: LVTree, y: LVTree, pts: ArrayLike) -> LVTree:
    """Signed distance to an arbitrary SIMPLE polygon (convex or concave, either winding order).

    at the 2-D point (x, y) -- unlike polygon_extrude()'s max-of-half-planes (convex only),
    this handles concave outlines correctly. The zero set (the actual surface, and therefore
    the sign) is exact; the *value* is exact perpendicular distance near every face and a
    sign-correct underestimate out past vertices -- the same documented tradeoff as
    polygon_extrude() and the rest of this module.

    Convex polygons are just the max of the edges' signed half-plane distances. Concave ones
    use a convex-deficiency decomposition: the polygon = its convex hull minus the "pocket"
    polygons between the hull and the boundary, each pocket handled recursively the same way,
    so the whole thing is a pure min/max tree of half-planes. An earlier version computed the
    concave sign from the winding number (an atan2 sum per edge) -- exact in value, but its
    angle-sum branch cut lies exactly on the polygon boundary, and libfive's dual-contouring
    feature detection turned that gradient discontinuity into spike/fin mesh artifacts (badly
    on dense round_corners() outlines, and it interval-pruned terribly on top). The
    decomposition has no branch cuts anywhere and prunes like any other max() chain.
    """
    return _convex_deficiency_sdf(x, y, _ccw(as_points(pts)))


def _ccw(pts: NDArray[np.float64]) -> NDArray[np.float64]:
    """`pts` in counter-clockwise order (reversed if the signed area says clockwise)."""
    nxt = np.roll(pts, -1, axis=0)
    area2 = float(np.sum(pts[:, 0] * nxt[:, 1] - nxt[:, 0] * pts[:, 1]))
    return pts if area2 > 0 else pts[::-1]


def _halfplane_max_sdf(x: LVTree, y: LVTree, ccw_pts: NDArray[np.float64]) -> LVTree:
    """Max of signed half-plane distances over a CCW convex polygon's edges (zero-length edges.

    skipped, tolerating duplicate points from densified/offset path data).
    """
    d = None
    n = len(ccw_pts)
    for i in range(n):
        x0, y0 = ccw_pts[i]
        x1, y1 = ccw_pts[(i + 1) % n]
        ex, ey = x1 - x0, y1 - y0
        elen = math.hypot(ex, ey)
        if elen < 1e-12:
            continue
        e = (ey / elen) * (x - x0) + (-ex / elen) * (y - y0)
        d = e if d is None else lv.max(d, e)
    if not (d is not None):
        raise Bosl2ValueError("polygon has no non-degenerate edges")
    return d


def _segment_sdf(x: LVTree, y: LVTree, a: "Sequence[float]", b: "Sequence[float]") -> LVTree:
    """Return the exact unsigned distance from (x, y) to the segment *a*--*b*.

    The usual clamped projection, written in the ops libfive has: the projection parameter is
    clamped to the segment with `min(max(t, 0), 1)`, so the nearest feature is the foot of the
    perpendicular in the middle and an endpoint past either end. No branch, and exact everywhere
    -- which is what :func:`_dilated_polygon_sdf` needs and what the half-plane field cannot give.

    Args:
        x: the sample point's x, as an expression.
        y: the sample point's y, as an expression.
        a: one end of the segment.
        b: the other end.

    Returns:
        The distance, as an expression.

    Raises:
        Bosl2ValueError: if the segment has no length, which has no nearest-point parameter.

    """
    edge = (float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))
    length2 = edge[0] * edge[0] + edge[1] * edge[1]
    if length2 < 1e-24:
        raise Bosl2ValueError("a zero-length segment has no distance function; drop it first")
    px, py = x - float(a[0]), y - float(a[1])
    along = lv.min(lv.max((px * edge[0] + py * edge[1]) / length2, 0.0), 1.0)
    return _lv_hypot(px - along * edge[0], py - along * edge[1])


def _dilated_polygon_sdf(x: LVTree, y: LVTree, pts: ArrayLike, radius: float) -> LVTree:
    """Return the field of a **convex** polygon grown by *radius* with round corners -- exactly.

    This is the shape BOSL2 draws for `rounding=` on a convex outline: `rect`, `regular_ngon` and
    `trapezoid` all inset the outline by `rounding/sin(half_angle)` and put an arc of that radius
    at each corner, which is precisely the Minkowski sum of the inset polygon and a disc. (For a
    regular n-gon the identity is worth stating: `sin((180 - 360/n)/2) = cos(180/n)`, so the
    inset-then-dilate lands back on the original apothem.)

    **`PyShape2D.offset` cannot build it, and that is not obvious.** Growing a field is `f - r`,
    which is the dilation only where `f` is a true Euclidean distance. The convex polygon field is
    `max` over the edges' half-planes, and :func:`_polygon_sdf_xy` says what that costs: exact
    near every face, and *an underestimate out past the vertices*. Dilating an underestimate
    rounds the corners by too little -- measured against BOSL2's own outline at **0.02mm on a
    12-gon, 0.40mm on a hexagon and 1.91mm on a triangle** of rounding 4, worst where the corner
    is sharpest, because that is where the underestimate is (T157). The SDF `regular_ngon`
    refused `rounding=` and its hint recommended exactly this route.

    What does work is a union rather than a growth. Every point within *radius* of a convex `P`
    has its nearest point of `P` on some edge, so the dilation is `P` together with one stadium
    per edge -- and a stadium is `_segment_sdf - radius`, which is exact. `min` of exact fields is
    the exact distance outside the union and the module's usual underestimate inside, so the zero
    set -- the surface, and the sign -- is exact. Measured at **5.3e-15** against BOSL2's outline
    over six n-gons.

    Args:
        x: the sample point's x, as an expression.
        y: the sample point's y, as an expression.
        pts: the polygon to grow, which must be convex.
        radius: how far to grow it. Must be positive; 0 has no stadiums and is the polygon itself.

    Returns:
        The field of the grown polygon, as an expression.

    Raises:
        Bosl2ValueError: if *radius* is negative, which shrinks rather than grows and is not this
            construction -- the nearest point of a shrunken polygon is not on the original's edge.

    """
    if radius < 0:
        raise Bosl2ValueError(
            f"_dilated_polygon_sdf() grows a polygon, so radius must be >= 0, got {radius}. "
            f"Shrinking is `offset(-r)`, which is exact inside, where this construction is not."
        )
    points = _ccw(as_points(pts))
    terms = [_halfplane_max_sdf(x, y, points)]
    if radius > 0:
        count = len(points)
        terms += [
            _segment_sdf(x, y, points[i], points[(i + 1) % count]) - radius
            for i in range(count)
            if math.hypot(*(points[(i + 1) % count] - points[i])) > 1e-12
        ]
    return _balanced_min(terms)


def _corner_circle_centres(pts: ArrayLike, radius: float) -> "NDArray[np.float64]":
    """Return the centre of the *radius* circle tucked into each corner of a convex polygon.

    This is the inward offset of the outline by *radius*: every edge moved in by that much, and
    the centres are where consecutive offset edges meet. It is what BOSL2's `rounding=` turns on
    -- the arcs it draws are arcs of these circles -- so dilating this polygon by *radius*
    reproduces the rounded outline exactly (:func:`_dilated_polygon_sdf`).

    Args:
        pts: the outline, which must be convex.
        radius: the corner radius. Must be positive and small enough to fit.

    Returns:
        One centre per input corner, in the same order as the counter-clockwise outline.

    Raises:
        Bosl2ValueError: if *radius* does not fit -- the offset outline has turned inside out,
            which is BOSL2's "too large for" rejection arriving from the other side.

    """
    points = _ccw(as_points(pts))
    count = len(points)
    out: list[list[float]] = []
    for index in range(count):
        back = points[index] - points[index - 1]
        on = points[(index + 1) % count] - points[index]
        unit_back = back / np.linalg.norm(back)
        unit_on = on / np.linalg.norm(on)
        # the inward normal of a CCW edge is its left normal, and the bisector of the two is the
        # direction the centre sits along; the sine is how far along it has to go.
        normals = np.array([-unit_back[1], unit_back[0]]) + np.array([-unit_on[1], unit_on[0]])
        bisector = normals / np.linalg.norm(normals)
        sine = float(np.dot(bisector, [-unit_back[1], unit_back[0]]))
        out.append(list(points[index] + bisector * (radius / sine)))
    centres = np.asarray(out, dtype=float)
    # Each centre sits exactly *radius* inside its own two edges by construction, so whether the
    # radius fits is a question about the *other* edges: if any of them is nearer than that, the
    # circle pokes out through a side it does not belong to and the offset outline has turned
    # inside out. `_is_convex` does not see this -- a diamond offset past its own incircle is
    # still a convex diamond, just inverted, which is how a radius of 20 on a 10 one got through.
    for centre in centres:
        nearest = max(
            _signed_edge_distance(centre, points[index], points[(index + 1) % count]) for index in range(count)
        )
        if nearest > -radius * (1 - 1e-9) + 1e-12:
            raise Bosl2ValueError(
                f"a corner treatment of {radius} does not fit this outline: its circle would "
                f"reach {nearest + radius:.6g} past a side it is not tucked into, so offsetting "
                f"inward by that much turns the outline inside out. Use a smaller one."
            )
    return centres


def _signed_edge_distance(
    point: "NDArray[np.float64]", start: "NDArray[np.float64]", end: "NDArray[np.float64]"
) -> float:
    """Return *point*'s signed distance to a CCW edge's line: negative inside, positive outside."""
    edge = end - start
    length = float(np.linalg.norm(edge))
    if length < 1e-12:  # pragma: no cover - callers drop degenerate edges first
        return -math.inf
    return float((edge[1] * (point[0] - start[0]) - edge[0] * (point[1] - start[1])) / length)


def _corner_cut_points(pts: ArrayLike, radius: float) -> "NDArray[np.float64]":
    """Return the outline with each corner cut back to its *radius* circle's two tangent points.

    BOSL2 draws a chamfer as the **chord** of the same corner circle a rounding would arc around
    (`trapezoid`/`rect`: the arc sampled at two points), so the chamfered outline is this polygon,
    convex where the input was, and exact through the ordinary convex-polygon field -- no dilation
    and no new machinery.

    Note this is one of **two** chamfer conventions in BOSL2, and the other is not this: a
    `regular_ngon`'s chamfer is cut *perpendicular to the vertex axis*, which for a regular polygon
    is a different line from the tangent chord (measured at 0.40mm on a hexagon, 2.0mm on a
    triangle, T157). `regular_ngon2d` builds its own; this one serves the outlines whose corners
    are not all alike.

    Args:
        pts: the outline, which must be convex.
        radius: the chamfer's corner radius, in the same sense as a rounding of the same size.

    Returns:
        Two points per input corner, counter-clockwise.

    """
    points = _ccw(as_points(pts))
    count = len(points)
    out: list[list[float]] = []
    for index in range(count):
        back = points[index - 1] - points[index]
        on = points[(index + 1) % count] - points[index]
        unit_back = back / np.linalg.norm(back)
        unit_on = on / np.linalg.norm(on)
        half = math.acos(float(np.clip(np.dot(unit_back, unit_on), -1.0, 1.0))) / 2
        along = radius / math.tan(half)
        out.append(list(points[index] + unit_back * along))
        out.append(list(points[index] + unit_on * along))
    return np.asarray(out, dtype=float)


def _balanced_min(terms: "list[LVTree]") -> LVTree:
    """`min` of *terms* as a balanced tree -- :func:`_balanced_max`'s other half, same reason."""
    if not terms:  # pragma: no cover - callers always have the polygon itself
        raise Bosl2ValueError("nothing to take the minimum of")
    while len(terms) > 1:
        terms = [lv.min(terms[i], terms[i + 1]) if i + 1 < len(terms) else terms[i] for i in range(0, len(terms), 2)]
    return terms[0]


def _convex_deficiency_sdf(
    x: LVTree,
    y: LVTree,
    ccw_pts: NDArray[np.float64],
    _depth: int = 0,
    _budget: int | None = None,
) -> LVTree:
    """See _polygon_sdf_xy(): CCW polygon as (convex hull) minus (recursive pockets).

    The depth allowance comes from the outline's own vertex count, because that is what bounds it.
    Every pocket is a strict sub-chain of its parent, so the recursion cannot go deeper than there
    are points. A flat 16 stood here and was **not** a backstop against pathology, which is what
    its message claimed: a rack's outline peels one tooth per level, so 84 points need about 21
    levels, and `Rack` built an SDF solid whose field raised on evaluation rather than meshing
    wrongly. Nothing noticed because an SDF solid meshes to nothing in the test environment, so no
    test had ever evaluated a part's field (T121).
    """
    if _budget is None:
        _budget = len(ccw_pts) + 8
    if _depth > _budget:
        raise Bosl2ValueError(
            f"polygon decomposition recursed {_depth} deep on an outline of {len(ccw_pts)} points, "
            f"past the {_budget} its size allows -- every pocket should be shorter than the outline "
            f"it came from, so this outline is probably self-intersecting."
        )
    if _is_convex(ccw_pts):
        return _halfplane_max_sdf(x, y, ccw_pts)

    hull_idx = _convex_hull_indices(ccw_pts)
    d = _halfplane_max_sdf(x, y, ccw_pts[hull_idx])

    # Each stretch of boundary between consecutive hull vertices with interior points in
    # between is a pocket: the chain plus the hull's bridge edge closing it. The chain runs
    # CCW along the polygon, which walks the pocket's own outline CW -- _ccw() renormalizes
    # before recursing. Subtracting is just max(d, -pocket).
    n = len(ccw_pts)
    for k in range(len(hull_idx)):
        i0, i1 = hull_idx[k], hull_idx[(k + 1) % len(hull_idx)]
        chain = [ccw_pts[i0]]
        j = (i0 + 1) % n
        while j != i1:
            chain.append(ccw_pts[j])
            j = (j + 1) % n
        chain.append(ccw_pts[i1])
        if len(chain) < 3:
            continue
        pocket = _convex_deficiency_sdf(x, y, _ccw(np.asarray(chain)), _depth + 1, _budget)
        d = lv.max(d, -pocket)
    return d


def _convex_hull_indices(ccw_pts: NDArray[np.float64]) -> list[int]:
    """Return indices (into `ccw_pts`, in CCW boundary order) of the polygon's convex hull vertices.

    A genuine hull, by Andrew's monotone chain, and not the convexity filter this used to be. That
    filter walked the boundary dropping every vertex whose turn was not strictly left, repeatedly --
    which is not a hull, because dropping a vertex can leave a neighbour that *was* convex looking
    concave, and a single pass can over-prune. On one of `TorxMask`'s pockets, eight points
    collapsed to **two**: four of them share a y and so were dropped as collinear, and the cascade
    took the rest. A two-vertex "hull" has one stretch of boundary between its two vertices, so the
    pocket extracted from it was the whole chain again, and `_convex_deficiency_sdf` recursed on an
    identical eight points until its depth guard fired (SPEC S-2b). `Rack`, `RingGear` and
    `TorxMask` all built an SDF solid whose field could not be evaluated at all.

    The hull vertices of a *simple* polygon appear in its boundary order, so returning them sorted
    by index keeps the CCW order the caller needs, and the hull of three or more non-collinear
    points always has at least three vertices -- which is what makes every pocket a strict
    sub-chain and the recursion finite.

    Args:
        ccw_pts: the polygon's vertices, counter-clockwise.

    Returns:
        Indices of the hull vertices, in increasing boundary order.

    """
    n = len(ccw_pts)
    if n < 3:
        return list(range(n))
    order = sorted(range(n), key=lambda i: (float(ccw_pts[i][0]), float(ccw_pts[i][1])))

    def turn(o: int, a: int, b: int) -> float:
        ox, oy = ccw_pts[o]
        ax, ay = ccw_pts[a]
        bx, by = ccw_pts[b]
        return float((ax - ox) * (by - oy) - (ay - oy) * (bx - ox))

    lower: list[int] = []
    for i in order:
        while len(lower) >= 2 and turn(lower[-2], lower[-1], i) <= 1e-12:
            lower.pop()
        lower.append(i)
    upper: list[int] = []
    for i in reversed(order):
        while len(upper) >= 2 and turn(upper[-2], upper[-1], i) <= 1e-12:
            upper.pop()
        upper.append(i)
    hull = set(lower) | set(upper)
    return sorted(hull)


def _polygon_dist2_xy(x: LVTree, y: LVTree, pts: ArrayLike) -> LVTree:
    """UNSIGNED squared distance to the polygon outline `pts` at (x, y): the min over per-edge.

    point-to-segment distances (the segment clamp is just min/max -- no atan2/winding needed,
    so unlike the signed form this stays branch-cut-free everywhere).
    """
    pts = as_points(pts)
    n = len(pts)
    dist2_min = None
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        elen2 = ex * ex + ey * ey
        px, py = x - ax, y - ay
        t = lv.max(0, lv.min(1, (px * ex + py * ey) / elen2))
        dx, dy = px - t * ex, py - t * ey
        diameter2 = dx * dx + dy * dy
        dist2_min = diameter2 if dist2_min is None else lv.min(dist2_min, diameter2)
    return dist2_min


def _is_convex(pts: NDArray[np.float64]) -> bool:
    """Return True if the simple polygon `pts` is convex: every consecutive edge pair turns the same.

    way (cross products all >= 0 or all <= 0, tolerating collinear runs from densified arcs).
    """
    n = len(pts)
    pos = neg = False
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        cx, cy = pts[(i + 2) % n]
        cross = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
        if cross > 1e-12:
            pos = True
        elif cross < -1e-12:
            neg = True
        if pos and neg:
            return False
    return True


def _collinear(pts: ArrayLike) -> bool:
    arr = as_points(pts)
    if len(arr) < 3:
        return True
    ax, ay = arr[0]
    bx, by = arr[1]
    return bool(np.all(np.abs((bx - ax) * (arr[2:, 1] - ay) - (by - ay) * (arr[2:, 0] - ax)) < 1e-9))


def _hull2d_points(pts: ArrayLike) -> NDArray[np.float64]:
    """2-D convex hull (Andrew's monotone chain), CCW, of the given points."""
    unique = sorted({(float(p[0]), float(p[1])) for p in as_points(pts)})
    if len(unique) <= 2:
        return np.asarray([list(p) for p in unique], dtype=float)

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[Any] = []
    for p in unique:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list[Any] = []
    for p in reversed(unique):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.asarray([list(p) for p in lower[:-1] + upper[:-1]], dtype=float)


def superformula(
    theta: float,
    m1: float,
    m2: float,
    n1: float,
    n2: float,
    n3: float,
    a: float,
    b: float,
) -> float:
    """Return the superformula radius at angle `theta` (degrees).

    Args:
        theta: The angle in degrees.
        m1: First superformula rotational symmetry.
        m2: Second superformula rotational symmetry.
        n1: First superformula exponent.
        n2: Second superformula exponent.
        n3: Third superformula exponent.
        a: The first point or value.
        b: The second point or value.
    """
    t1 = abs(math.cos(math.radians(m1 * theta / 4)) / a) ** n2
    t2 = abs(math.sin(math.radians(m2 * theta / 4)) / b) ** n3
    return (t1 + t2) ** (-1.0 / n1)  # type: ignore[no-any-return]


def supershape_path(
    step: float = 0.5,
    n: int | None = None,
    m1: float = 4,
    m2: float | None = None,
    n1: float | None = None,
    n2: float | None = None,
    n3: float | None = None,
    a: float = 1,
    b: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
) -> NDArray[np.float64]:
    """Return the superformula outline as a closed point path -- same parameters and sampling as the.

    bosl2 port's supershape() (which builds a polygon() from the identical path).

    Args:
        step: Angular step in degrees between sampled points.
        n: Number of points to produce.
        m1: First superformula rotational symmetry.
        m2: Second superformula rotational symmetry.
        n1: First superformula exponent.
        n2: Second superformula exponent.
        n3: Third superformula exponent.
        a: The first point or value.
        b: The second point or value.
        radius: The radius.
        diameter: Diameter, instead of *radius*.

    """
    n_pts = n if n is not None else math.ceil(360.0 / step)
    n1v = n1 if n1 is not None else 1
    m2v = m2 if m2 is not None else m1
    n2v = n2 if n2 is not None else n1v
    n3v = n3 if n3 is not None else n2v
    bv = b if b is not None else a
    angs = [360.0 - i * 360.0 / n_pts for i in range(n_pts)]
    rvals = [superformula(t, m1, m2v, n1v, n2v, n3v, a, bv) for t in angs]
    rad = _pick_radius(radius=radius, diameter=diameter, dflt=None)
    scale = (rad / max(rvals)) if rad is not None else 1.0
    ang_r = np.radians(np.asarray(angs))
    rv = scale * np.asarray(rvals)
    return np.stack([rv * np.cos(ang_r), rv * np.sin(ang_r)], axis=1)


def bezier_points(curve: ArrayLike, u: float) -> NDArray[np.float64]:
    """Evaluate a Bezier curve (any degree, from its control points) at parameter u in [0, 1].

    -- de Casteljau.

    `curve` stays array-like rather than becoming a `Path` (SPEC C-7a's normalizer carve-out, PLAN
    T-4d): this is a per-sample kernel, called once per spline step inside `bezpath_points()`, and
    its "curve" is not always a polyline -- `path_to_bezpath()` evaluates it over a control array
    built from *normal vectors*, which no point type describes.

    Args:
        curve: The bezier curve, as its control points.
        u: Parameter along the curve, from 0 to 1.

    """
    pts = np.asarray(curve, dtype=float)
    while len(pts) > 1:
        pts = pts[:-1] + (pts[1:] - pts[:-1]) * u
    return pts[0]  # type: ignore[no-any-return]


def bezpath_points(
    bezpath: ArrayLike,
    splinesteps: int = 16,
    n_degree: int = 3,
    endpoint: bool = True,
) -> NDArray[np.float64]:
    """Sample a Bezier path (degree-N segments sharing endpoints, len % n_degree == 1) into a point.

    array -- same shape as the bosl2 port's bezpath_curve().

    Args:
        bezpath: The path as a sequence of bezier segments.
        splinesteps: How many segments each bezier is flattened into.
        n_degree: Degree of the bezier segments.
        endpoint: Include the final point in the result.

    """
    bez = as_points(bezpath)
    if len(bez) % n_degree != 1:
        raise Bosl2ValueError(
            f"bezpath_points(): a degree {n_degree} bezier path needs a multiple of {n_degree} "
            f"points plus 1, got {len(bez)}."
        )
    segs = (len(bez) - 1) // n_degree
    out = []
    for seg in range(segs):
        ctrl = bez[seg * n_degree : (seg + 1) * n_degree + 1]
        for i in range(splinesteps):
            out.append(bezier_points(ctrl, i / splinesteps))
    if endpoint:
        out.append(bez[-1])
    return np.asarray(out, dtype=float)


def egg_path(length: float, radius1: float, radius2: float, arc_radius: float, n: int = 90) -> NDArray[np.float64]:
    """Return the BOSL2-style egg outline: two end circles of radius radius1 (left) and radius2 (right), a.

    total length, and side arcs of radius arc_radius blending them -- as a closed point path.
    Mirrors the bosl2 port's _egg_path() construction, with a fixed arc sampling density.

    Args:
        length: The length.
        radius1: Radius at the start.
        radius2: Radius at the end.
        arc_radius: Radius of the arc inserted at each corner.
        n: Number of points to produce.

    """
    if length <= 0:
        raise Bosl2ValueError(f"egg_path(): length must be positive, got {length}.")
    if not (length / 2 < arc_radius):
        raise Bosl2ValueError("Side radius arc_radius must be larger than length/2")
    if not (length > radius1 + radius2):
        raise Bosl2ValueError("Length must be longer than radius1+radius2")
    c1 = [-length / 2 + radius1, 0.0]
    c2 = [length / 2 - radius2, 0.0]
    m_pts = list(reversed(_circle_circle_intersection(arc_radius - radius1, c1, arc_radius - radius2, c2)))
    if not (len(m_pts) == 2):  # pragma: no cover
        # defensive: the two guards above force arc_radius > length/2 > (radius1+radius2)/2, which
        # is exactly the condition under which the two blending circles meet in two points.
        raise Bosl2ValueError("egg_path(): circles do not intersect for the given length/radius1/radius2/arc_radius.")
    arcparms = []
    for m in m_pts:
        u1 = _unit2([c1[0] - m[0], c1[1] - m[1]])
        u2 = _unit2([c2[0] - m[0], c2[1] - m[1]])
        arcparms.append(
            [
                m,
                [c1[0] + radius1 * u1[0], c1[1] + radius1 * u1[1]],
                [c2[0] + radius2 * u2[0], c2[1] + radius2 * u2[1]],
            ]
        )
    path: list[list[float]] = []
    path += _arc_between(c2, [length / 2, 0.0], arcparms[0][2], n)
    path += _arc_between(arcparms[0][0], arcparms[0][2], arcparms[0][1], n)
    path += _arc_through(c1, arcparms[0][1], [-length / 2, 0.0], arcparms[1][1], n)
    path += _arc_between(arcparms[1][0], arcparms[1][1], arcparms[1][2], n)
    path += _arc_between(c2, arcparms[1][2], [length / 2, 0.0], n)
    return np.asarray(path, dtype=float)


def _unit2(v: list[float]) -> list[float]:
    n = math.hypot(v[0], v[1])
    return [v[0] / n, v[1] / n]


def _circle_circle_intersection(radius1: float, c1: list[float], radius2: float, c2: list[float]) -> list[list[float]]:
    d = math.dist(c1, c2)
    if d == 0 or d > radius1 + radius2 or d < abs(radius1 - radius2):
        return []
    a = (radius1**2 - radius2**2 + d**2) / (2 * d)
    h_sq = radius1**2 - a**2
    h = math.sqrt(max(0.0, h_sq))
    mx = c1[0] + a * (c2[0] - c1[0]) / d
    my = c1[1] + a * (c2[1] - c1[1]) / d
    ox = h * (c2[1] - c1[1]) / d
    oy = h * (c2[0] - c1[0]) / d
    return [[mx + ox, my - oy], [mx - ox, my + oy]]


def _arc_points(center: list[float], radius: float, a0: float, delta: float, steps: int) -> list[list[float]]:
    return [
        [
            center[0] + radius * math.cos(math.radians(a0 + delta * i / steps)),
            center[1] + radius * math.sin(math.radians(a0 + delta * i / steps)),
        ]
        for i in range(steps)  # endpoint deliberately excluded; the next arc supplies it
    ]


def _arc_between(center: list[float], p_start: list[float], p_end: list[float], n: int) -> list[list[float]]:
    """Arc around `center` from p_start to p_end, sweeping the shorter way around."""
    radius = math.dist(center, p_start)
    a0 = math.degrees(math.atan2(p_start[1] - center[1], p_start[0] - center[0]))
    a1 = math.degrees(math.atan2(p_end[1] - center[1], p_end[0] - center[0]))
    delta = (a1 - a0 + 180) % 360 - 180
    steps = max(3, math.ceil(n * abs(delta) / 360))
    return _arc_points(center, radius, a0, delta, steps)


def _arc_through(
    center: list[float],
    p_start: list[float],
    p_mid: list[float],
    p_end: list[float],
    n: int,
) -> list[list[float]]:
    """Arc around `center` from p_start to p_end, sweeping through p_mid (maybe the long way)."""
    radius = math.dist(center, p_start)
    a0 = math.degrees(math.atan2(p_start[1] - center[1], p_start[0] - center[0]))
    am = math.degrees(math.atan2(p_mid[1] - center[1], p_mid[0] - center[0]))
    a1 = math.degrees(math.atan2(p_end[1] - center[1], p_end[0] - center[0]))
    d_mid = (am - a0) % 360
    d_end = (a1 - a0) % 360
    delta = d_end if d_mid <= d_end else d_end - 360
    steps = max(3, math.ceil(n * abs(delta) / 360))
    return _arc_points(center, radius, a0, delta, steps)


# ---------------------------------------------------------------------------
# Section: Open-path calculus (ports of the BOSL2 helpers rabbit_clip() needs)
# ---------------------------------------------------------------------------


def _v_sub(a: _VecLike, b: _VecLike) -> NDArray[np.float64]:
    return np.asarray(a, dtype=float) - np.asarray(b, dtype=float)  # type: ignore[no-any-return]


def _v_add(a: _VecLike, b: _VecLike) -> NDArray[np.float64]:
    return np.asarray(a, dtype=float) + np.asarray(b, dtype=float)  # type: ignore[no-any-return]


def _v_scale(a: _VecLike, s: float) -> NDArray[np.float64]:
    return np.asarray(a, dtype=float) * float(s)


def _v_norm(a: _VecLike) -> float:
    return float(np.linalg.norm(np.asarray(a, dtype=float)))


def _v_unit(a: _VecLike) -> NDArray[np.float64]:
    arr = np.asarray(a, dtype=float)
    n = float(np.linalg.norm(arr))
    if not (n > 1e-12):
        raise Bosl2ValueError("cannot normalize a zero vector")
    return arr / n


def _v_dot(a: _VecLike, b: _VecLike) -> float:
    return float(np.asarray(a, dtype=float) @ np.asarray(b, dtype=float))


def _lerp_pt(a: _VecLike, b: _VecLike, t: float) -> NDArray[np.float64]:
    aa = np.asarray(a, dtype=float)
    return aa + (np.asarray(b, dtype=float) - aa) * float(t)  # type: ignore[no-any-return]


def line_normal(p1: Sequence[float], p2: Sequence[float]) -> NDArray[np.float64]:
    """Return the unit 2-D normal (perpendicular, to the LEFT of travel) of the line through p1, p2 --.

    byte-for-byte the bosl2 port's convention.

    Args:
        p1: The start point.
        p2: The end point.

    """
    return _v_unit([p1[1] - p2[1], p2[0] - p1[0]])


def deriv(data: ArrayLike, h: "float | ArrayLike" = 1, closed: bool = False) -> NDArray[np.float64]:
    """Compute the numerical first derivative of vector-valued samples.

    Supports either a scalar step or a per-segment step list (the non-uniform variant
    path_tangents() feeds with segment lengths).

    Args:
        data: The values to operate on.
        h: The height.
        closed: Treat the path as closed, joining the last point back to the first.

    """
    pts = np.asarray(data, dtype=float)
    n_pts = len(pts)
    assert n_pts >= 2
    if isinstance(h, (int, float)):
        if closed:
            return (np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)) / (2 * h)  # type: ignore[no-any-return]
        first = pts[1] - pts[0] if n_pts < 3 else 3 * (pts[1] - pts[0]) - (pts[2] - pts[1])
        last = (
            pts[n_pts - 1] - pts[n_pts - 2]
            if n_pts < 3
            else (pts[n_pts - 3] - pts[n_pts - 2]) - 3 * (pts[n_pts - 2] - pts[n_pts - 1])
        )
        mid = (pts[2:] - pts[:-2]) / (2 * h) if n_pts > 2 else np.empty((0, pts.shape[1]))
        return np.vstack([[first / (2 * h)], mid, [last / (2 * h)]])

    hs = np.asarray(h, dtype=float)

    def dnu(
        f1: NDArray[np.float64],
        fc: NDArray[np.float64],
        f2: NDArray[np.float64],
        h1: float,
        h2: float,
    ) -> NDArray[np.float64]:
        g1 = _lerp_pt(fc, f1, h2 / h1) if h2 < h1 else f1
        g2 = _lerp_pt(fc, f2, h1 / h2) if h1 < h2 else f2
        return (np.asarray(g2, dtype=float) - np.asarray(g1, dtype=float)) / (2 * min(h1, h2))  # type: ignore[no-any-return]

    if closed:
        assert len(hs) == n_pts
        return np.asarray(
            [
                dnu(
                    pts[(n_pts + i - 1) % n_pts],
                    pts[i],
                    pts[(i + 1) % n_pts],
                    hs[(i - 1) % n_pts],
                    hs[i],
                )
                for i in range(n_pts)
            ]
        )
    assert len(hs) == n_pts - 1
    return np.vstack(
        [[(pts[1] - pts[0]) / hs[0]]]
        + [[dnu(pts[i - 1], pts[i], pts[i + 1], hs[i - 1], hs[i])] for i in range(1, n_pts - 1)]
        + [[(pts[n_pts - 1] - pts[n_pts - 2]) / hs[n_pts - 2]]]
    )


def path_tangents(path: "Path", closed: bool = False, uniform: bool = True) -> NDArray[np.float64]:
    """Compute unit tangents at each path point.

    When *uniform* is False the derivative is weighted by segment lengths, which is what
    rabbit_clip() uses.

    Takes a `Path` rather than either concrete type: a tangent is the same construction in 2-D and
    3-D, so both are meant (SPEC C-7a).

    Args:
        path: The path to operate on.
        closed: Treat the path as closed, joining the last point back to the first.
        uniform: Sample by arc length rather than by parameter.

    """
    pts = as_points(require_path(path, "path", "path_tangents"))
    if uniform:
        d = deriv(pts, closed=closed)
    else:
        seg_ends = np.roll(pts, -1, axis=0) if closed else pts[1:]
        seg_starts = pts if closed else pts[:-1]
        segs = np.linalg.norm(seg_ends - seg_starts, axis=1)
        if not np.all(segs > 1e-12):
            raise Bosl2ValueError("path_tangents(): the path has a repeated point (zero-length segment).")
        d = deriv(pts, h=segs, closed=closed)
    norms = np.linalg.norm(d, axis=1, keepdims=True)
    if not (np.all(norms > 1e-12)):
        raise Bosl2ValueError("cannot normalize a zero tangent")
    unit_tangents: NDArray[np.float64] = d / norms
    return unit_tangents


def _cubic_real_roots(p: list[float]) -> list[float]:
    """Real roots of a polynomial in power form (highest degree first), degree <= 3 --.

    enough for path_to_bezpath()'s extreme-finding cubic. Closed-form (Cardano with the
    trigonometric casework).
    """
    # trim leading (near-)zeros
    coeffs = list(p)
    while coeffs and abs(coeffs[0]) < 1e-14:
        coeffs.pop(0)
    if len(coeffs) <= 1:
        return []
    if len(coeffs) == 2:
        return [-coeffs[1] / coeffs[0]]
    if len(coeffs) == 3:
        a, b, c = coeffs
        disc = b * b - 4 * a * c
        if disc < 0:
            return []
        s = math.sqrt(disc)
        return [(-b - s) / (2 * a), (-b + s) / (2 * a)]
    a, b, c, d = coeffs
    # depressed cubic t^3 + pt + q, x = t - b/(3a)
    pp = (3 * a * c - b * b) / (3 * a * a)
    qq = (2 * b**3 - 9 * a * b * c + 27 * a * a * d) / (27 * a**3)
    shift = -b / (3 * a)
    disc = -(4 * pp**3 + 27 * qq * qq)
    if disc > 0:
        # three real roots (trigonometric method)
        m = 2 * math.sqrt(-pp / 3)
        theta = math.acos(max(-1.0, min(1.0, 3 * qq / (pp * m)))) / 3
        return [shift + m * math.cos(theta - 2 * math.pi * k / 3) for k in range(3)]
    # one real root (Cardano)
    u = -qq / 2 + math.sqrt(max(0.0, qq * qq / 4 + pp**3 / 27))
    v = -qq / 2 - math.sqrt(max(0.0, qq * qq / 4 + pp**3 / 27))
    cbrt = lambda x: math.copysign(abs(x) ** (1 / 3), x)  # noqa: E731
    return [shift + cbrt(u) + cbrt(v)]  # type: ignore[no-untyped-call]


def path_to_bezpath(  # type: ignore[no-untyped-def]
    path: "Path",
    closed: bool = False,
    tangents: ArrayLike | None = None,
    uniform: bool = False,
    size=None,
    relsize=None,
) -> NDArray[np.float64]:
    """Build a cubic bezier path through the input points.

    Uses the given (or derived) tangents, with control-point lengths chosen so the
    curve deviates from each segment by *size* (absolute) or *relsize* (fraction of
    segment length).

    Args:
        path: The path to operate on.
        closed: Treat the path as closed, joining the last point back to the first.
        tangents: Tangent directions, one per point, instead of deriving them.
        uniform: Sample by arc length rather than by parameter.
        size: The size, one number or one per axis.
        relsize: Corner size as a fraction of the shorter adjacent segment.

    """
    if not (size is None or relsize is None):
        raise Bosl2ValueError("Can't define both size and relsize")
    pts = as_points(require_path(path, "path", "path_to_bezpath"))
    curvesize = size if size is not None else (relsize if relsize is not None else 0.1)
    relative = size is None
    lastpt = len(pts) - (0 if closed else 1)
    sizevect = [curvesize] * lastpt if isinstance(curvesize, (int, float)) else list(curvesize)
    assert len(sizevect) == lastpt
    tang = (
        np.asarray([_v_unit(tv) for tv in np.asarray(tangents, dtype=float)])
        if tangents is not None
        else path_tangents(path, uniform=uniform, closed=closed)
    )

    out = []
    for i in range(lastpt):
        first = pts[i]
        second = pts[(i + 1) % len(pts)]
        seglength = math.dist(first, second)
        if not (seglength > 0):
            raise Bosl2ValueError(f"zero-length path segment at index {i}")
        segdir = (second - first) / seglength
        tangent1 = tang[i]
        tangent2 = -tang[(i + 1) % len(pts)]  # points backward, along the curve
        parallel = abs(_v_dot(tangent1, segdir)) + abs(_v_dot(tangent2, segdir))
        lmax = seglength / parallel if parallel > 1e-12 else float("inf")
        sz = sizevect[i] * seglength if relative else sizevect[i]
        normal1 = tangent1 - segdir * _v_dot(tangent1, segdir)
        normal2 = tangent2 - segdir * _v_dot(tangent2, segdir)
        n11, n12, n22 = (
            _v_dot(normal1, normal1),
            _v_dot(normal1, normal2),
            _v_dot(normal2, normal2),
        )
        poly = [
            -3 * n11 + 6 * n12 - 3 * n22,
            7 * n11 - 9 * n12 + 2 * n22,
            -5 * n11 + 3 * n12,
            n11,
        ]
        if math.sqrt(sum(c * c for c in poly)) < 1e-12:
            uextreme = []
        else:
            uextreme = [r for r in _cubic_real_roots(poly) if 0 < r < 1]
        ctrl = np.asarray([np.zeros_like(normal1), normal1, normal2, np.zeros_like(normal1)])
        distlist = [_v_norm(bezier_points(ctrl, u)) for u in uextreme]
        if len(distlist) == 0:
            scale = 0.0
        elif len(distlist) == 1:
            scale = distlist[0]
        else:
            scale = sum(distlist) - 2 * min(distlist)
        ldesired = sz / scale if scale > 1e-12 else float("inf")
        ln = min(lmax, ldesired)
        out.append(first)
        out.append(first + tangent1 * ln)
        out.append(second + tangent2 * ln)
    out.append(pts[lastpt % len(pts)])
    return np.asarray(out, dtype=float)


def circle_circle_tangents(radius1: float, cp1: ArrayLike, radius2: float, cp2: ArrayLike) -> NDArray[np.float64]:
    """Tangent lines between two circles, each returned as a [point_on_circle1,.

    point_on_circle2] pair -- same construction and ORDERING as bosl2's port (rabbit_clip()
    indexes [0][1], so the ordering matters): 2 external tangents, then 2 internal ones if
    the circles don't overlap.

    Args:
        radius1: Radius at the start.
        cp1: The first control point.
        radius2: Radius at the end.
        cp2: The second control point.

    """
    cp1 = np.asarray(cp1, dtype=float)
    cp2 = np.asarray(cp2, dtype=float)
    dist = float(np.linalg.norm(cp2 - cp1))
    r_vals = [
        (radius2 - radius1) / dist,
        (radius2 - radius1) / dist,
        (-radius2 - radius1) / dist,
        (-radius2 - radius1) / dist,
    ]
    k_vals = [-1, 1, -1, 1]
    ext = [1, 1, -1, -1]
    if 1 - r_vals[2] ** 2 >= 0:
        n = 4
    elif 1 - r_vals[0] ** 2 >= 0:
        n = 2
    else:
        n = 0
    u = _v_unit(_v_sub(cp2, cp1))
    result = []
    for i in range(n):
        r = r_vals[i]
        s = math.sqrt(max(0.0, 1 - r * r))
        k = k_vals[i]
        coef = np.asarray([r * u[0] - k * s * u[1], k * s * u[0] + r * u[1]])
        p1 = cp1 - radius1 * coef
        p2 = cp2 - ext[i] * radius2 * coef
        if not np.array_equal(p1, p2):
            result.append([p1, p2])
    return np.asarray(result, dtype=float)


def offset_polyline(path: "Path2D", delta: float) -> NDArray[np.float64]:
    """Return the input open polyline shifted `delta` to the LEFT of its direction of travel, using.

    per-vertex averaged normals -- exact for smooth densely-sampled curves (which is all
    rabbit_clip() feeds it; it is NOT a general polygon offset with joint handling).

    Args:
        path: The path to operate on.
        delta: The offset distance; negative shrinks the outline.

    """
    pts = as_points(require_path(path, "path", "offset_polyline", Path2D))
    tang = path_tangents(path, closed=False, uniform=False)
    left = np.stack([-tang[:, 1], tang[:, 0]], axis=1)
    return pts + left * delta


# ---------------------------------------------------------------------------
# Section: Polygon-path utilities (pure-python ports of the pybosl2 helpers the
# cap-box polygon machinery needs -- byte-for-byte the same geometry, minus numpy)
# ---------------------------------------------------------------------------


def total_length(path: "Path", closed: bool = False) -> float:
    """Total arc length of an open (or closed) polyline, in 2-D or 3-D alike.

    Args:
        path: The path to operate on.
        closed: Treat the path as closed, joining the last point back to the first.
    """
    pts = as_points(require_path(path, "path", "total_length"))
    total = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
    if closed and len(pts) > 1:
        total += float(np.linalg.norm(pts[-1] - pts[0]))
    return total


def path_cut_points(path: "Path", cutdist: float | Sequence[float], closed: bool = False) -> list[list[Any]] | None:
    """Return the point(s) at the given arc-length distance(s) from the start of `path`, each as.

    [point, next_index] (point is an ndarray) -- same return shape (and increasing-distances
    requirement) as the bosl2 port's path_cut_points().

    Args:
        path: The path to operate on.
        cutdist: Distance from the corner at which the path is cut.
        closed: Treat the path as closed, joining the last point back to the first.

    """
    pts = as_points(require_path(path, "path", "path_cut_points"))
    if isinstance(cutdist, (int, float)):
        return path_cut_points(path, [cutdist], closed)
    if not (all((cutdist[i] < cutdist[i + 1] for i in range(len(cutdist) - 1)))):
        raise Bosl2ValueError("Cut distances must be an increasing list")

    def select(p: NDArray[np.float64] | Sequence[float], i: int) -> NDArray[np.float64]:
        return p[i % len(p)]  # type: ignore[return-value]

    def cut_single(dist: float, ind: int, eps: float = 1e-7) -> list:  # type: ignore[type-arg]
        while True:
            if ind == len(pts) - (0 if closed else 1):
                if not (dist < eps):
                    raise Bosl2ValueError("Path2D is too short for specified cut distance")
                return [np.array(select(pts, ind)), ind + 1]
            d = float(np.linalg.norm(select(pts, ind + 1) - pts[ind]))
            if d > dist:
                return [_lerp_pt(pts[ind], select(pts, ind + 1), dist / d), ind + 1]
            dist -= d
            ind += 1

    result: list[list] = []  # type: ignore[type-arg]
    pind = 0
    dtotal = 0.0
    for dist in cutdist:
        lastpt = None if not result else result[-1][0]
        dpartial = 0.0 if not result else float(np.linalg.norm(select(pts, pind) - lastpt))  # type: ignore[operator]
        nextpoint: list[Any]
        if dist < dpartial + dtotal:
            t = (dist - dtotal) / dpartial
            nextpoint = [_lerp_pt(lastpt, select(pts, pind), t), pind]  # type: ignore[arg-type]
        else:
            nextpoint = cut_single(dist - dtotal - dpartial, pind)
        result.append(nextpoint)
        dtotal = dist
        pind = nextpoint[1]
    return result


def path_normals(path: "Path2D", closed: bool = False) -> NDArray[np.float64]:
    """Return the 2-D normal (to the RIGHT of travel, matching the bosl2 port) at each path point.

    `Path2D`, not `Path`: rotating the tangent a quarter turn in the plane is a 2-D construction,
    and a 3-D path has a whole normal *plane* rather than one normal.

    Args:
        path: The path to operate on.
        closed: Treat the path as closed, joining the last point back to the first.

    """
    tangents = path_tangents(require_path(path, "path", "path_normals", Path2D), closed=closed)
    return np.stack([tangents[:, 1], -tangents[:, 0]], axis=1)


def _frag_count(r: float, fn: float | None = None, fa: float | None = None, fs: float | None = None) -> int:
    """Return the number of segments approximating a circle of radius `r` (OpenSCAD's $fn/$fa/$fs rules).

    Delegates to the central resolver. This re-derived the arithmetic and so skipped the ambient
    `use_defaults(...)` block values, which PLAN R-P3 exists to prevent -- the same drift as
    `Path2D._offset_segs`, in a second copy (T102).
    """
    from pybosl2._helpers import frag_count

    return frag_count(r, None if fn is None else int(fn), fa, fs)


def _circlecorner(
    p0: Sequence[float],
    p1: Sequence[float],
    p2: Sequence[float],
    d: float,
    r: float,
    fn: float | None = None,
) -> list[list[float] | NDArray[np.float64]]:
    prev = _v_unit(_v_sub(p0, p1))
    nxt = _v_unit(_v_sub(p2, p1))
    angle = _vector_angle3(p0, p1, p2) / 2
    start = _v_add(p1, _v_scale(prev, d))
    end = _v_add(p1, _v_scale(nxt, d))
    if abs(angle - 90) < 1e-9:
        return [start, end]
    bis = _v_unit(_v_add(prev, nxt))
    center = _v_add(p1, _v_scale(bis, r / math.sin(math.radians(angle))))
    n = max(3, math.ceil((90 - angle) / 180 * _frag_count(r, fn)))
    a0 = math.degrees(math.atan2(start[1] - center[1], start[0] - center[0]))
    a1 = math.degrees(math.atan2(end[1] - center[1], end[0] - center[0]))
    delta = (a1 - a0 + 180) % 360 - 180
    if n <= 1:
        return [start]
    return [
        [
            center[0] + r * math.cos(math.radians(a0 + i * delta / (n - 1))),
            center[1] + r * math.sin(math.radians(a0 + i * delta / (n - 1))),
        ]
        for i in range(n)
    ]


def round_corners(  # type: ignore[no-untyped-def]
    path: "Path2D", radius=None, r=None, closed: bool = True, fn: float | None = None
) -> NDArray[np.float64]:
    """Round every corner of a 2-D path to the given radius, inserting a tangent arc at each.

    vertex -- the bosl2 port's round_corners() (radius method), pure python.

    Args:
        path: The path whose corners are rounded.
        radius: The rounding radius. A single float applies to all corners; a list applies per-corner radii.
        r: Rounding radius, the short spelling of *radius*.
        closed: Override whether paths are treated as closed.
        fn: Fixed number of fragments per full circle; ambient default when omitted. Omitted, the ambient
            ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back out to fa/fs.

    """
    pts = as_points(require_path(path, "path", "round_corners", Path2D))
    n = len(pts)
    if not (n > 2):
        raise Bosl2ValueError(f"Path2D has length {n}. Length must be 3 or more.")
    size = radius if radius is not None else r
    if not (size is not None):
        raise Bosl2ValueError("Must specify radius")
    parm = list(size) if isinstance(size, (list, tuple)) else [size] * n

    dk = []
    for i in range(n):
        if (not closed and (i == 0 or i == n - 1)) or parm[i] == 0:
            dk.append([0.0, 0.0])
            continue
        p0, p1, p2 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
        angle = _vector_angle3(p0, p1, p2) / 2
        if not (angle > 1e-09):
            raise Bosl2ValueError(f"Path2D turns back on itself at index {i} with nonzero rounding")
        dk.append([parm[i] / math.tan(math.radians(angle)), parm[i]])

    out: list[Any] = []
    for i in range(n):
        if dk[i][0] == 0:
            out.append(pts[i])
            continue
        p0, p1, p2 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
        out.extend(_circlecorner(p0, p1, p2, dk[i][0], dk[i][1], fn))
    # drop consecutive duplicates (arc endpoints can coincide with straight-segment ends)
    cleaned: list[Any] = []
    for q in out:
        if not cleaned or math.dist(cleaned[-1], q) > 1e-9:
            cleaned.append(q)
    if closed and len(cleaned) > 1 and math.dist(cleaned[0], cleaned[-1]) < 1e-9:
        cleaned.pop()
    return np.asarray(cleaned, dtype=float)


# ---------------------------------------------------------------------------
# Section: the convex hull of discs (T140)
# ---------------------------------------------------------------------------
#
# The convex hull of a finite set of discs is bounded by arcs of some of the discs joined by their
# common outer tangent segments. For *equal* radii it is `conv(centres) + ball(r)`, which is why
# `hull2d_discs` can offset a polygon and be done; for unequal radii no single offset exists, and
# T139 faceted it over a fixed number of support directions instead. This is the exact form.
#
# The signed distance to a convex set K is `sup over unit d of (<d, x> - h_K(d))`, where `h_K` is
# K's support function -- and for a hull of discs `h_K(d) = max_i (<d, c_i> + r_i)`. That sup is
# attained at a *finite* set of directions: either the outward normal of a tangent segment, or the
# direction from a disc's centre to `x` when that direction lies within the arc the disc
# contributes. So the exact distance is a `max` over those features, which is what these build.


def disc_hull_features(
    discs: "Sequence[Sequence[float]]",
    eps: float = 1e-7,
) -> "tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]":
    """Return the hull's supporting lines and arcs for a set of ``(x, y, radius)`` discs.

    The lines come back as ``(nx, ny, offset)`` with unit outward normals, ordered
    counter-clockwise by normal angle. The arcs come back as ``(line_index, next_line_index,
    disc_index)``: the arc that carries the boundary from one line to the next, and which disc it
    lies on.

    Args:
        discs: the discs, each ``(x, y, radius)``, with contained ones already removed.
        eps: tolerance for "this line supports every disc" and "this disc touches this line".

    Returns:
        The supporting lines and the arcs between them.

    """
    lines: dict[float, tuple[float, float, float]] = {}
    for i in range(len(discs)):
        for j in range(i + 1, len(discs)):
            for normal in _outer_tangents(discs[i], discs[j]):
                nx, ny, offset = normal
                if all(nx * c[0] + ny * c[1] + c[2] <= offset + eps for c in discs):
                    lines.setdefault(round(math.atan2(ny, nx), 9), normal)
    ordered = [lines[k] for k in sorted(lines)]

    arcs: list[tuple[int, int, int]] = []
    for k, (nx, ny, offset) in enumerate(ordered):
        # Walking counter-clockwise along this line means moving along `perp(n)`, and the boundary
        # leaves it at the far end -- the tangent point on whichever disc it touches is furthest
        # that way. The arc there carries the boundary round to the next line.
        #
        # "the disc both lines touch" is the rule this looks like it should be, and it is wrong:
        # with two discs *both* lines touch *both* discs, so that rule hands the same disc to both
        # wedges and one disc never contributes an arc at all (measured, T140).
        tx, ty = -ny, nx
        touching = [t for t in enumerate(discs) if abs(nx * t[1][0] + ny * t[1][1] + t[1][2] - offset) <= 1e-6]
        if not touching:  # pragma: no cover - a supporting line touches two discs by construction
            continue
        best = max(touching, key=lambda t: t[1][0] * tx + t[1][1] * ty)
        arcs.append((k, (k + 1) % len(ordered), best[0]))
    return ordered, arcs


def _outer_tangents(
    first: "Sequence[float]",
    second: "Sequence[float]",
) -> "list[tuple[float, float, float]]":
    """The two common outer tangent lines of two discs, as ``(nx, ny, offset)``.

    A line with unit normal ``n`` supports both discs when ``<n, c_i> + r_i`` is the same for each,
    so ``<n, c_2 - c_1> = -(r_2 - r_1)``: the normal's component along the centre line is fixed and
    its perpendicular component has two signs. Neither exists when one disc contains the other,
    which the caller has already removed.

    Args:
        first: the first disc, ``(x, y, radius)``.
        second: the second disc.

    Returns:
        Zero or two tangent lines.

    """
    vx, vy = float(second[0]) - float(first[0]), float(second[1]) - float(first[1])
    length = math.hypot(vx, vy)
    gap = float(second[2]) - float(first[2])
    if length < 1e-12 or abs(gap) > length:
        return []
    ux, uy = vx / length, vy / length
    along = -gap / length
    across = math.sqrt(max(0.0, 1.0 - along * along))
    out = []
    for sign in (1.0, -1.0):
        nx = along * ux + sign * across * -uy
        ny = along * uy + sign * across * ux
        out.append((nx, ny, nx * float(first[0]) + ny * float(first[1]) + float(first[2])))
    return out


def drop_contained_discs(discs: "Sequence[Sequence[float]]") -> "list[tuple[float, float, float]]":
    """Return the discs that are not inside another one, which contribute nothing to the hull.

    Identical discs are broken by index so exactly one of them survives, and a disc inside another
    is dropped -- both because it cannot reach the boundary and because a contained disc has no
    outer tangent with its container, so leaving it in would lose that pair's lines.

    Args:
        discs: the discs, each ``(x, y, radius)``.

    """
    kept: list[tuple[float, float, float]] = []
    for i, disc in enumerate(discs):
        cx, cy, radius = float(disc[0]), float(disc[1]), float(disc[2])
        covered = False
        for j, other in enumerate(discs):
            if i == j:
                continue
            gap = math.dist((cx, cy), (float(other[0]), float(other[1]))) + radius - float(other[2])
            if gap < -1e-12 or (abs(gap) <= 1e-12 and j < i):
                covered = True
                break
        if not covered:
            kept.append((cx, cy, radius))
    return kept


def disc_hull_sdf_xy(
    x: LVTree,
    y: LVTree,
    discs: "Sequence[Sequence[float]]",
    lines: "Sequence[tuple[float, float, float]]",
    arcs: "Sequence[tuple[int, int, int]]",
) -> LVTree:
    """The exact signed distance to the convex hull of *discs*, as a `max` over its features.

    Each supporting line contributes its half-plane distance, which is a genuine constraint of the
    hull everywhere. Each arc contributes its disc's distance, but only within the wedge of
    directions that arc actually spans -- outside it the disc is not on the boundary and its term
    would cut into the hull. The wedge is gated by the two adjacent normals, with `_PENALTY`
    removing the term where it does not apply.

    Args:
        x: the x coordinate.
        y: the y coordinate.
        discs: the discs, each ``(x, y, radius)``.
        lines: supporting lines from :func:`disc_hull_features`.
        arcs: arcs from :func:`disc_hull_features`.

    Returns:
        The signed distance expression.

    """
    terms = [nx * x + ny * y - offset for nx, ny, offset in lines]
    for first, second, disc in arcs:
        nx0, ny0, _ = lines[first]
        nx1, ny1, _ = lines[second]
        centre = discs[disc]
        px, py = x - float(centre[0]), y - float(centre[1])
        entering = nx0 * py - ny0 * px  # non-negative once past the arc's first normal
        leaving = px * ny1 - py * nx1  # non-negative while short of its last
        # An intersection of two half-planes can only express a wedge up to 180 degrees wide, and
        # an arc is routinely wider -- with two discs one of the two always is, which is where the
        # first version of this lost 17mm of distance. There the wedge is the *union* instead, and
        # `n_first x n_second < 0` is exactly that case.
        reflex = (nx0 * ny1 - ny0 * nx1) < 0.0
        gate = lv.max(entering, leaving) if reflex else lv.min(entering, leaving)
        terms.append(_lv_hypot(px, py) - float(centre[2]) + _PENALTY * lv.min(gate, 0))
    return _balanced_max(terms)


def _balanced_max(terms: "list[LVTree]") -> LVTree:
    """`max` of *terms* as a balanced tree, keeping evaluation depth at log2(n).

    The same reason `SdfShape2D.union` folds pairwise: libfive re-evaluates the whole expression
    per sample point, and a linear fold nests one call per term.
    """
    if not terms:  # pragma: no cover - a hull always has at least one feature
        raise Bosl2ValueError("disc hull has no features")
    while len(terms) > 1:
        terms = [lv.max(terms[i], terms[i + 1]) if i + 1 < len(terms) else terms[i] for i in range(0, len(terms), 2)]
    return terms[0]


# -- The same decomposition, for sections whose vertices are expressions (SPEC PAR-4) ----------
#
# `_convex_deficiency_sdf` above decides *which* convex pieces a polygon is -- its hull, and the
# pockets between the hull and the boundary -- from the polygon's own float coordinates, and emits
# the half-planes with the coefficients folded at build time. A lofted prism needs the same
# decision with vertices that are *trees*: its section is interpolated between two rings, so every
# coordinate is a function of z. The decision is combinatorial and the emission is not, so the two
# are separated here rather than written twice: `_decomposition_plan` records the indices, and
# either emitter walks it. Folding the float path into the tree one would have cost every existing
# part a tree node per edge where it now has a constant.


class _Piece(NamedTuple):
    """One convex piece of a decomposed polygon, with the pockets subtracted from it.

    Attributes:
        indices: the polygon's own vertex indices, in counter-clockwise order.
        pockets: pieces to subtract, each decomposed the same way.
    """

    indices: tuple[int, ...]
    pockets: tuple[_Piece, ...]


def _decomposition_plan(
    points: "NDArray[np.float64]", indices: "Sequence[int]", depth: int = 0, budget: int | None = None
) -> _Piece:
    """Return which convex pieces *points* decomposes into, as indices rather than coordinates.

    The geometry here is `_convex_deficiency_sdf`'s, in the same order and with the same depth
    allowance; what differs is that it answers with a plan instead of a field, so a caller whose
    vertices are expressions can emit the same decomposition (T154).

    Args:
        points: the polygon, counter-clockwise.
        indices: each point's index in the section the caller will interpolate.
        depth: the recursion depth, for the allowance below.
        budget: the deepest recursion the outline's size allows; derived when None.

    Returns:
        The outermost :class:`_Piece`.

    Raises:
        Bosl2ValueError: If the recursion outruns what the outline's size allows, which means the
            outline is probably self-intersecting -- the same guard, and the same reason, as the
            float path's (T121).

    """
    if budget is None:
        budget = len(points) + 8
    if depth > budget:
        raise Bosl2ValueError(
            f"polygon decomposition recursed {depth} deep on an outline of {len(points)} points, "
            f"past the {budget} its size allows -- so this outline is probably self-intersecting."
        )
    if _is_convex(points):
        return _Piece(tuple(indices), ())
    hull = _convex_hull_indices(points)
    pockets: list[_Piece] = []
    n = len(points)
    for k in range(len(hull)):
        i0, i1 = hull[k], hull[(k + 1) % len(hull)]
        chain = [i0]
        j = (i0 + 1) % n
        while j != i1:
            chain.append(j)
            j = (j + 1) % n
        chain.append(i1)
        if len(chain) < 3:
            continue
        pocket = np.asarray([points[c] for c in chain])
        nxt = np.roll(pocket, -1, axis=0)
        area2 = float(np.sum(pocket[:, 0] * nxt[:, 1] - nxt[:, 0] * pocket[:, 1]))
        order = chain if area2 > 0 else chain[::-1]
        pockets.append(
            _decomposition_plan(np.asarray([points[c] for c in order]), [indices[c] for c in order], depth + 1, budget)
        )
    return _Piece(tuple(indices[h] for h in hull), tuple(pockets))


def _halfplane_max_trees(x: LVTree, y: LVTree, corners: "Sequence[tuple[LVTree, LVTree]]", floor: float) -> LVTree:
    """Max of signed half-plane distances over a counter-clockwise convex polygon of expressions.

    The float twin folds each edge's length at build time and skips a degenerate edge outright.
    Neither is available here: an edge's length is an expression, and whether it is zero depends on
    where along the loft the point is. So the length is floored instead, which matters only within
    *floor* of a station where two vertices meet -- and at such a station that edge lies in the end
    cap, where reading zero is the right answer anyway (T154).

    Args:
        x: the query point's first coordinate.
        y: its second.
        corners: the polygon's vertices, counter-clockwise.
        floor: the smallest edge length to divide by.

    Returns:
        The field.

    """
    distance: LVTree | None = None
    count = len(corners)
    for i in range(count):
        x0, y0 = corners[i]
        x1, y1 = corners[(i + 1) % count]
        edge_x, edge_y = x1 - x0, y1 - y0
        length = lv.max(lv.sqrt(edge_x * edge_x + edge_y * edge_y), floor)
        term = (edge_y / length) * (x - x0) - (edge_x / length) * (y - y0)
        distance = term if distance is None else lv.max(distance, term)
    if distance is None:  # pragma: no cover - a piece always has at least three corners
        raise Bosl2ValueError("a decomposed polygon piece has no edges")
    return distance


def _piece_sdf_trees(
    x: LVTree, y: LVTree, corners: "Sequence[tuple[LVTree, LVTree]]", piece: _Piece, floor: float
) -> LVTree:
    """Evaluate a :class:`_Piece` plan against vertices that are expressions."""
    distance = _halfplane_max_trees(x, y, [corners[i] for i in piece.indices], floor)
    for pocket in piece.pockets:
        distance = lv.max(distance, -_piece_sdf_trees(x, y, corners, pocket, floor))
    return distance
