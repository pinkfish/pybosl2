# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause


# The 3-D layer: PyShape (the lazy symbolic-SDF solid) and every 3-D shape constructor --
# cuboid/cube/sphere/cyl-family/torus/tube/pie_slice/prismoid/rect_tube/wedge/octahedron/
# convex_polyhedron/teardrop/onion/heightfield, the standalone cutters
# (interior_fillet/rounding_edge_mask/polygon_extrude), and polygon_prism (the
# offset_sweep-equivalent extrusion with rim treatments). See pybosl2/sdf/__init__.py's
# module docstring for the design rationale.
#

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, Callable, NoReturn, Self, TypeAlias, cast

import numpy as np

from pybosl2._anchoring import Anchorable
from pybosl2._backend import check_operand_backend as _check_operand_backend
from pybosl2._backend import require_same_backend as _require_same_backend
from pybosl2._backend import unsupported_feature as _unsupported_feature
from pybosl2._edges_lang import Anchor, resolve_anchor
from pybosl2._helpers import (
    effective_clip,
    rim_chamfer_legs,
    rim_fillet_centre,
    rim_wall_angle,
    rim_widest_radius,
)
from pybosl2._native import native
from pybosl2.bounds import Bounds3D
from pybosl2.color import Colorable
from pybosl2.distributors import Distributable
from pybosl2.enums import EdgeMode, HAlign, TextAnchorType, VAlign
from pybosl2.exceptions import Bosl2NotImplementedError, Bosl2ValueError, UnsupportedByBackendError
from pybosl2.groups import resolve_center_anchor
from pybosl2.path2d import Path2D
from pybosl2.path3d import Path3D
from pybosl2.paths import require_path
from pybosl2.sdf._constants import BOTTOM, CENTER, FRONT, LEFT, TOP
from pybosl2.sdf._libfive import LVTree, lv
from pybosl2.sdf._resolution import (
    find_material,
    refuse_bad_res,
    refuse_lost_part,
    refuse_resolution_too_coarse,
)
from pybosl2.sdf.edges import (
    _anchor_offset_box3,
    _anchor_offset_cyl,
    _anchor_offset_hull3,
    _anchor_offset_sphere,
    _pick_radius,
)
from pybosl2.sdf.edges import (
    edges as resolve_edges,
)
from pybosl2.sdf.paths import (
    _PENALTY,
    _SQRT2,
    _ccw,
    _convex_deficiency_sdf,
    _decomposition_plan,
    _lv_hypot,
    _piece_sdf_trees,
    _polygon_dist2_xy,
    _polygon_sdf_xy,
    _radius,
    _rect2d,
    as_path_list,
    as_points,
)

if TYPE_CHECKING:
    import os
    from collections.abc import Sequence
    from pathlib import Path as FilePath

    from numpy.typing import ArrayLike, NDArray

    from pybosl2._edges_lang import EdgeAtom
    from pybosl2._helpers import GlyphPlacement, RectTube
    from pybosl2.caps import CapSpec
    from pybosl2.paths import PathLike
    from pybosl2.points import PointLike
    from pybosl2.sdf.shapes2d import PyShape2D
    from pybosl2.textures import TextureData, TextureType
    from pybosl2.vnf import VNF


def _symmetric(shape: PyShape, direction: "tuple[float, float, float]", when: bool = True) -> PyShape:
    """Record that *shape*, as built, is unchanged by a turn about *direction* through the origin.

    A zero direction means spherical. Only the constructors that are *actually* symmetric say so:
    a textured or sheared cylinder is not, and neither is a polygonal prism or a pie slice.

    Args:
        shape: The freshly built field, centred on the origin.
        direction: The axis it may be turned about, or ``(0, 0, 0)`` for any.
        when: False to leave the shape unmarked -- so a caller states the condition where the
            shape is built rather than wrapping the construction in an `if`.

    Returns:
        The same shape, carrying its symmetry if it has one.

    """
    if when:
        shape._symmetry = (direction, (0.0, 0.0, 0.0))
    return shape


def _place(
    shape: PyShape,
    offset: "Sequence[float]",
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
) -> PyShape:
    """Anchor, spin and orient a freshly built field, in the order the CSG backend uses.

    SPEC PAR-4 asks for the same *options* on both backends, not just the same shapes, and `spin`
    and `orient` were missing from every SDF constructor -- 38 of the 176 gaps the option-parity
    check found. They are pure placement: a rotation about Z and a rotation of +Z onto the
    requested direction, which a distance field expresses exactly. Nothing about F-Rep made them
    hard; they had simply never been written.

    The order matches `pybosl2.shapes3d.base._finish3` -- offset, then spin, then orient -- because
    PAR-5 requires an identical call to place a shape identically on either backend, and these
    three do not commute.

    Args:
        shape: The field just built, centred on the origin.
        offset: The anchor offset to translate by.
        spin: Rotation about Z in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.

    Returns:
        The placed shape.

    """
    if any(offset):
        shape = shape.translate([float(v) for v in offset])
    if spin:
        shape = shape.rotate(float(spin), [0, 0, 1])
    direction = list(orient.vector) if isinstance(orient, Anchor) else [float(v) for v in orient]
    if direction == [0.0, 0.0, 1.0]:
        return shape
    if direction == [0.0, 0.0, -1.0]:
        return shape.rotate(180.0, [1, 0, 0])
    axis = [
        0.0 * direction[2] - 1.0 * direction[1],
        1.0 * direction[0] - 0.0 * direction[2],
        0.0 * direction[1] - 0.0 * direction[0],
    ]
    scale = math.sqrt(sum(v * v for v in axis))
    if scale < 1e-12:
        return shape
    axis = [v / scale for v in axis]
    unit_z = direction[2] / math.sqrt(sum(v * v for v in direction))
    angle = math.degrees(math.acos(max(-1.0, min(1.0, unit_z))))
    return shape.rotate(angle, axis)


def _matmul3(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _axis_angle_matrix(deg: float, axis: list[float]) -> list[list[float]]:
    """Return the Rodrigues' rotation matrix for `deg` degrees around `axis` (need not be unit)."""
    angle = math.radians(deg)
    n = math.sqrt(sum(a * a for a in axis))
    ax, ay, az = (a / n for a in axis)
    c, s, t = math.cos(angle), math.sin(angle), 1 - math.cos(angle)
    return [
        [t * ax * ax + c, t * ax * ay - s * az, t * ax * az + s * ay],
        [t * ax * ay + s * az, t * ay * ay + c, t * ay * az - s * ax],
        [t * ax * az - s * ay, t * ay * az + s * ax, t * az * az + c],
    ]


def _rotation_matrix(a: float | Sequence[float], v: list[float] | None = None) -> list[list[float]]:
    """Return a 3x3 rotation matrix matching the real rotate(obj, a, v)'s two calling conventions.

    `a` a lone angle (degrees) with an explicit axis `v`; `a` a 3-vector of Euler angles [x, y, z]
    applied X-then-Y-then-Z (the composition order OpenSCAD's own rotate([x, y, z]) uses); or `a` a
    lone angle with no axis, which turns about Z exactly as OpenSCAD's rotate(a) does -- the CSG
    backend accepts that form, so this one must too (SPEC PAR-4).
    """
    if v is not None:
        return _axis_angle_matrix(cast("float", a), v)
    if isinstance(a, (int, float)):
        return _axis_angle_matrix(float(a), [0, 0, 1])
    ax, ay, az = a
    rx = _axis_angle_matrix(ax, [1, 0, 0])
    ry = _axis_angle_matrix(ay, [0, 1, 0])
    rz = _axis_angle_matrix(az, [0, 0, 1])
    return _matmul3(_matmul3(rz, ry), rx)


def _rounded_box_sdf(x: LVTree, y: LVTree, z: LVTree, size: list[float], r: float) -> LVTree:
    """Return the exact SDF for a box uniformly rounded on every edge and corner.

    The Minkowski sum of a box (shrunk by `r` on every side) with a sphere of radius `r` -- the
    same construction pybosl2.shapes3d.cuboid() itself special-cases via a real minkowski() for
    edges="ALL". Unlike _cuboid_edge_sdf()'s general per-axis-plane composition (max() of three
    independently rounded-rectangle extrusions, which only *approximates* the true corner blend and
    leaves a visible seam where the three rounded faces meet), this is a single closed-form
    expression with an exact, seamless spherical corner -- no per-axis composition, so no seam.
    """
    hx, hy, hz = [s / 2 - r for s in size]
    qx = lv.abs(x) - hx
    qy = lv.abs(y) - hy
    qz = lv.abs(z) - hz
    mqx, mqy, mqz = lv.max(qx, 0), lv.max(qy, 0), lv.max(qz, 0)
    outside = lv.sqrt(mqx * mqx + mqy * mqy + mqz * mqz)
    inside = lv.min(lv.max(lv.max(qx, qy), qz), 0)
    return outside + inside - r


def _edge_matrices(
    amount: float,
    edge_set: list[list[int]],
    mode: EdgeMode,
) -> tuple[list[list[float]], list[list[EdgeMode]]]:
    """Return the per-edge treatment state for a single (amount, edge_set, mode) selection.

    The 3x4 amounts/modes matrices _cuboid_edge_sdf() consumes (EDGE_OFFSETS row/column order).
    """
    amounts = [[amount if edge_set[a][i] else 0.0 for i in range(4)] for a in range(3)]
    modes = [[mode] * 4 for _ in range(3)]
    return amounts, modes


def _cuboid_edge_sdf(
    x: LVTree,
    y: LVTree,
    z: LVTree,
    size: list[float],
    amounts: list[list[float]],
    modes: list[list[EdgeMode]],
    trimcorners: bool = True,
) -> LVTree:
    """Return the cuboid SDF with independent per-edge treatment.

    `amounts[axis][i]` (rounding radius or chamfer size, per `modes[axis][i]`) in EDGE_OFFSETS
    order. Everything is folded into ONE evaluation -- chaining several treatments by
    max()-ing full cuboid SDFs (the old .round()/.chamfer() composition) leaves their zero
    sets coincident along every untreated face, which libfive's mesher refines to the bitter
    end (a plain box ballooned to ~1M triangles and minutes of meshing).

    **`trimcorners` is what happens where three treated edges meet.** The general form below --
    the three axis-wise 2-D sections intersected -- *is* the untrimmed corner: it is BOSL2's
    "intersection of three cylinders", and for a chamfer it leaves the three cut planes meeting at
    a point. Trimming takes that point off with one more plane. This backend built the untrimmed
    shape for a uniform chamfer and had no way to say so, while the CSG backend trims by default:
    the same call gave a 24-vertex solid on one and a 32-vertex one on the other (T47).

    Per-edge amounts are always untrimmed, and there is nothing else they could be: a corner where
    three *differently* treated edges meet has no single amount to trim it by. A uniform
    **rounding** ignores the flag, because the CSG backend does: its trimmed and untrimmed meshes
    are identical.
    """
    uniform = len({a for row in amounts for a in row}) == 1
    if uniform and all(m == EdgeMode.ROUND for row in modes for m in row):
        # Uniform rounding (including the plain r=0 box): the exact closed-form SDF, whose corner
        # is a sphere. `trimcorners` is deliberately not consulted here, because **the CSG backend
        # ignores it for a rounding**: `cuboid(rounding=2, trimcorners=False)` and the default
        # produce byte-identical meshes, at every facet count checked. Honouring it here would
        # make the two backends differ on a call they currently agree on -- which is what the
        # first version of this did, and what meshing the CSG shape caught.
        return _rounded_box_sdf(x, y, z, size, amounts[0][0])

    p = [x, y, z]
    b = [s / 2 for s in size]
    # Perpendicular-axis pairs, in the same (row, column) order as EDGE_OFFSETS: axis 0 (X)
    # varies over (Y, Z), axis 1 (Y) over (X, Z), axis 2 (Z) over (X, Y).
    axes_perp = [(1, 2), (0, 2), (0, 1)]

    def axis_sdf(axis: int) -> LVTree:
        pa, pb = axes_perp[axis]
        d2d = _rect2d(p[pa], p[pb], b[pa], b[pb], amounts[axis], modes[axis])
        slab = lv.abs(p[axis]) - b[axis]
        return lv.max(d2d, slab)

    box = lv.max(lv.max(axis_sdf(0), axis_sdf(1)), axis_sdf(2))
    if trimcorners and uniform and all(m == EdgeMode.CHAMFER for row in modes for m in row) and amounts[0][0]:
        # The corner facet, measured off the CSG backend's own mesh: its three vertices sit on
        # `x + y + z = sum(half) - 2c` for every chamfer size, so that is the plane, normalised.
        cut = amounts[0][0]
        corner = (lv.abs(x) + lv.abs(y) + lv.abs(z) - (sum(b) - 2 * cut)) / math.sqrt(3.0)
        box = lv.max(box, corner)
    return box


def _one_way_trip(call: str, *, because: str) -> UnsupportedByBackendError:
    """The refusal for a call that wants mesh topology a distance field does not have.

    SPEC A-6 says a call must not hand back a solid the other backend owns, and B-5 says a lossy
    conversion must not happen silently. Together they rule out the obvious implementation of a
    mesh operation on a field -- mesh it, do the thing, return the mesh -- so what is left is to
    say so, under the name the caller wrote (E-1, E-6) and with the explicit route in the message.

    Six methods did it the other way until T135: `repair`, `oversample`, `separate`, `wrap`, `pull`
    and `partition` each returned a `CsgSolid` from inside `use_backend("sdf")`. Four needed no
    mesh at all and now answer in the field; these are the two that do, plus `separate`.

    Args:
        call: The call as the caller wrote it, e.g. ``"wrap()"``.
        because: One sentence on what the field cannot supply. Ends with a full stop.

    Returns:
        The error to raise.

    """
    return UnsupportedByBackendError(
        call,
        "sdf",
        hint=f"{because} If you want it on the meshed solid, convert explicitly with "
        f".to_csg().{call.rstrip('()')}(...) -- that is a one-way trip out of the field, which is "
        f"why it is not taken for you (SPEC B-5).",
    )


#: Native operations that genuinely need a mesh: they consume or produce mesh topology, so
#: answering them by meshing the field is inherent rather than a silent conversion (SPEC B-5).
#: Everything a caller can do to a *field* is a real method on SdfSolid; anything not in either
#: place is refused with the explicit .to_csg() route.
#:
#: Only names SdfSolid does NOT implement belong here -- an entry that is also a real method never
#: reaches the fallback and is exactly the kind of stale record that let `projection` claim to be
#: CSG-only while working (SPEC PAR-3). tests/test_backend_parity.py checks this.
_MESH_OPERATIONS = frozenset(
    {
        # "size" used to live here, forwarding to the *meshed* solid's native size query. It is a
        # real property now -- the nominal anchor box (SPEC S-2a) -- and geometry measurement is
        # bounds(), so there is nothing left to forward.
        "linear_extrude",  # 2-D -> 3-D on the meshed profile
        "rotate_extrude",
        "offset",  # native mesh offset
        "roof",
        "background",  # the % modifier applied to the meshed solid
        "textmetrics",
    }
)


#: A shape's rotational symmetry: the line, or the point, that it may be turned about without its
#: bounding box changing. `(direction, point)` with a zero direction means spherical -- any axis
#: through *point*. It exists because a bound is a *claim*, and the one `rotate` computes is the
#: axis-aligned box of the rotated **corner box**: exact for a cuboid, and 37% too wide for a
#: sphere, which reports 27.3 across after a 30-degree spin that cannot move it (SPEC S-2b, PAR-5).
#:
#: Only `rotate` reads it, and only when the rotation line *is* the symmetry line. `translate`
#: carries the point along; everything else drops it, because a shape that has been cut, unioned
#: or scaled is no longer the shape whose symmetry was recorded.
Symmetry = tuple[tuple[float, float, float], tuple[float, float, float]]


#: A containment tighter than the box: `(points, radius)` claims the solid lies inside the convex
#: hull of *points* grown by a ball of *radius*. Every shape has one trivially -- its box's eight
#: corners, with radius 0 -- so what this field records is a *better* one, and only where it is
#: provable. The invariant a constructor must keep is both halves at once: the hull contains the
#: solid, **and** its axis-aligned box grown by the radius is the box the shape reports. Over-claim
#: the hull and `rotate` under-reports, which clips geometry at mesh time -- the one direction that
#: fails silently and in the shape rather than in a number.
#:
#: Only `rotate` reads it, and it exists because `rotate` had nothing better: it transformed the old
#: box's eight corners, which is exact for a shape that fills its box and loose for one that does
#: not. An octagonal prism 22.17 across came out 28.97 after the half-facet turn `TrussFoot` and
#: `TrussJoiner` give their plugs -- 31% wide, on a backend whose selling point is exact bounds
#: (SPEC S-2b, PAR-5). A prism knows better: the maximum of a linear function over a polygon is
#: attained at a vertex, so the outline's own points *are* the extreme set, under any rotation and
#: whether the outline is convex or not.
#:
#: The radius is for the shapes with no finite extreme set. A circle is one point and its radius; a
#: rounded rectangle is the four corners of the box it insets to, grown by the rounding. A cylinder
#: is its axis segment grown by its radius -- which over-reports the *height* by that radius, and
#: costs nothing, because `rotate` keeps whichever of the two boxes is tighter on each axis.
Hull = tuple[list[list[float]], float]


def _claiming(shape: PyShape, points: "Sequence[Sequence[float]]", radius: float = 0.0) -> PyShape:
    """Attach a `Hull` claim to a freshly built *shape* and hand it back.

    The caller is asserting both halves of the `Hull` contract: the convex hull of *points* grown
    by *radius* contains the solid, and its axis-aligned box is the box *shape* already reports.
    `tests/test_the_hull_claim_is_sound.py` checks the second half of that for every constructor
    that makes the claim, because getting it wrong under-reports the box and clips the mesh.

    Args:
        shape: The shape to annotate, modified in place.
        points: The hull's points.
        radius: The ball the hull is grown by; 0 for a finite extreme set.

    Returns:
        *shape*.

    """
    shape._hull = ([[float(c) for c in point] for point in points], float(radius))
    return shape


def _hull_box(
    hull: "Hull | None", matrix: "Sequence[Sequence[float]] | None" = None
) -> "tuple[list[float], list[float]] | None":
    """The axis-aligned box of *hull*, optionally after the linear map *matrix*.

    Args:
        hull: The `(points, radius)` claim, or None.
        matrix: A 3x3 row-major matrix to apply to each point first.

    Returns:
        A `(mn, mx)` pair, or None when there is no hull to read.

    """
    if hull is None:
        return None
    points, radius = hull
    if not points:
        return None
    moved = (
        points
        if matrix is None
        else [[sum(matrix[r][k] * point[k] for k in range(3)) for r in range(3)] for point in points]
    )
    return (
        [min(point[i] for point in moved) - radius for i in range(3)],
        [max(point[i] for point in moved) + radius for i in range(3)],
    )


def _turns_about_its_own_axis(
    symmetry: "Symmetry | None", a: "float | Sequence[float] | None", v: "Sequence[float] | None"
) -> bool:
    """Report whether this rotation leaves the shape, and so its bounding box, exactly where it is.

    True only when the rotation line **is** the symmetry line. A cylinder standing on the Z axis
    spun about Z is unmoved; the same cylinder shifted to `x = 3` and spun about Z is not, which is
    why the symmetry carries a point and not just a direction.

    Args:
        symmetry: The shape's recorded symmetry, or ``None``.
        a: The angle, or a list of Euler angles.
        v: The axis, when *a* is an angle.

    Returns:
        True if the box may be kept as it is.

    """
    if symmetry is None or v is None or isinstance(a, (list, tuple)):
        return False  # Euler triples are three rotations; not worth reasoning about here
    direction, point = symmetry
    axis = [float(c) for c in v]
    length = math.sqrt(sum(c * c for c in axis))
    if length < 1e-12:
        return False
    unit = [c / length for c in axis]
    # The rotation is about a line through the origin, so the symmetry point has to lie on it.
    along = sum(point[i] * unit[i] for i in range(3))
    if any(abs(point[i] - along * unit[i]) > 1e-9 for i in range(3)):
        return False
    if not any(direction):
        return True  # spherical: any axis through the point will do
    scale = math.sqrt(sum(c * c for c in direction))
    return all(abs(direction[i] / scale - unit[i] * (1 if along >= 0 else 1)) < 1e-9 for i in range(3)) or all(
        abs(direction[i] / scale + unit[i]) < 1e-9 for i in range(3)
    )


def _finer_part(a: "tuple[float, str] | None", b: "tuple[float, str] | None") -> "tuple[float, str] | None":
    """Return whichever of two recorded parts is smaller (SPEC E-8)."""
    if a is None:
        return b
    if b is None:
        return a
    return a if a[0] <= b[0] else b


def _finest_part_of(shapes: "Sequence[PyShape]", what: str) -> "tuple[float, str] | None":
    """Return the smallest operand a boolean was handed, as ``(extent, description)``.

    Each operand contributes its own narrowest extent and whatever it recorded itself, so a part
    nested three booleans deep still reaches the shape that gets meshed.
    """
    best: "tuple[float, str] | None" = None
    for shape in shapes:
        own = min(b - a for a, b in zip(shape.mn, shape.mx, strict=True))
        best = _finer_part(best, _finer_part((own, what), shape._finest_part))
    return best


class SdfSolid(Colorable, Anchorable, Distributable):
    """Wrap a libfive SDF kept as a *symbolic* function of (x, y, z).

    Rather than an already-evaluated tree or an already-meshed solid, plus the bounding box
    (`mn`/`mx`) frep() needs and (for cuboid-shaped instances) enough metadata to add more edge
    treatments after the fact.

    `res` is this backend's one quality control and it is a density, not a count or a pitch:
    `frep()` hands it to libfive as `min_feature = 1/res`, the size at which its octree stops
    subdividing, so **higher is finer** and `res=10` resolves features down to 0.1mm. A shape
    thinner than two of those cells is not meshed roughly but lost, so meshing refuses and names
    the `res` that would carry it (SPEC R-8, E-8; `pybosl2/sdf/_resolution.py`).

    Extra controls beyond a bare `frep()` call:
      - Lazy, cached meshing: the real PythonSCAD/libfive C extension is only touched by
        .mesh() (or by falling through __getattr__ to a real method like .show()/.color()),
        so a chain of edits never re-meshes early.
      - translate(v): shifts the SDF itself (`f(p) -> f(p - v)`), exact and free -- no
        meshing involved -- and keeps chamfer()/round() working correctly afterwards by
        tracking where the cuboid's own local origin currently sits.
      - Boolean composition with another PyShape (`|` union, `&` intersection, `-`
        difference) via min()/max()/negate on the two SDFs directly, cheaper and more
        exact than meshing both shapes first and doing mesh-level CSG.
      - round(radius, edges=, except_edges=) / chamfer(size, edges=, except_edges=):
        add more edge treatment to an existing cuboid-shaped PyShape. Because this
        intersects (max()) the requested treatment into the *current* SDF rather than
        rebuilding from scratch, edges can be built up incrementally with different
        treatments -- e.g. `cuboid(size).round(2, edges=Anchor.Z).chamfer(1, edges=[TOP+LEFT])`
        -- which a single pybosl2.shapes3d.cuboid() call can't do (rounding/chamfer are
        mutually exclusive there, one radius for the whole call).

    CAVEAT: like pybosl2.shapes3d.Bosl2Solid, this is a plain Python wrapper (composition),
    not a subclass of the real native PyOpenSCAD type. round()/chamfer() additionally only
    make sense for cuboid-shaped instances (built by cuboid(), or by a prior round()/
    chamfer() call on one) -- they assert if `cuboid_size` isn't set, the same restriction
    Bosl2Solid places on its own edge/corner masking methods.
    """

    #: which realize backend this Solid belongs to -- the F-Rep/SDF (libfive) backend. See
    #: pybosl2/_backend.py; Bosl2Solid is the "csg" counterpart. Lets a common Solid tell them apart
    #: and reject cross-backend booleans (CrossBackendError).
    backend = "sdf"

    #: This shape is three-dimensional; see CsgSolid.dimensions (SPEC E-7).
    dimensions = 3

    def __init__(
        self,
        sdf_fn: Callable,  # type: ignore[type-arg]
        mn: Sequence[float],
        mx: Sequence[float],
        res: int = 10,
        cuboid_size: Sequence[float] | None = None,
        cuboid_center: Sequence[float] = (0.0, 0.0, 0.0),
        cuboid_edge_amounts: Sequence[Sequence[float]] | None = None,
        cuboid_edge_modes: Sequence[Sequence[EdgeMode]] | None = None,
    ) -> None:
        refuse_bad_res(res)
        self._sdf_fn = sdf_fn
        self.mn = list(mn)
        self.mx = list(mx)
        self.res = res
        self.cuboid_size = list(cuboid_size) if cuboid_size is not None else None
        self.cuboid_center = tuple(cuboid_center)
        # 3x4 per-edge treatment state (EDGE_OFFSETS order) for cuboid-shaped instances --
        # round()/chamfer() MERGE into these and rebuild one single-pass SDF instead of
        # max()-wrapping treatment layers (see _cuboid_edge_sdf's docstring for why).
        self.cuboid_edge_amounts = (
            [list(row) for row in cuboid_edge_amounts] if cuboid_edge_amounts is not None else None
        )
        self.cuboid_edge_modes = [list(row) for row in cuboid_edge_modes] if cuboid_edge_modes is not None else None
        self._mesh_cache = None
        self._baked_cache = None
        #: The smallest *part* this shape was composed from, as ``(extent, description)``, when a
        #: boolean was handed an operand narrower than the result's own box. A cutter or a union
        #: term below the sampling grid is a hole or a lug that will not appear in the mesh, and
        #: the result's own extent cannot reveal it (SPEC E-8). None means "nothing smaller than
        #: my own box", which is what every primitive records.
        self._finest_part: tuple[float, str] | None = None
        # appearance travels with the field and is applied when it is realized (SPEC C-19)
        self._colour: tuple[Any, float | None] | None = None
        self._modifier: str | None = None
        # the nominal anchor box (SPEC S-2a), if one was attached; metadata, like colour, so it
        # survives every exact transform rather than forcing a mesh
        self._nominal_size: list[float] | None = None
        self._nominal_anchor: Any = None
        self._symmetry: "Symmetry | None" = None
        self._hull: "Hull | None" = None
        # Flattened boolean operands so chained `a | b | c`, `a & b & c`, and `a - b - c`
        # always fold into balanced O(log N) libfive trees (SPEC B-11).
        self._union_terms: tuple[Callable[..., Any], ...] | None = None
        self._intersect_terms: tuple[Callable[..., Any], ...] | None = None
        self._diff_terms: tuple[Callable[..., Any], tuple[Callable[..., Any], ...]] | None = None

    def _corner_hull(self) -> "Hull":
        """This shape's box as a hull: the trivial claim every shape can make."""
        return (
            [
                [
                    self.mn[0] if i & 1 == 0 else self.mx[0],
                    self.mn[1] if i & 2 == 0 else self.mx[1],
                    self.mn[2] if i & 4 == 0 else self.mx[2],
                ]
                for i in range(8)
            ],
            0.0,
        )

    def _wrap(
        self,
        sdf_fn: Callable,  # type: ignore[type-arg]
        mn: Sequence[float],
        mx: Sequence[float],
        cuboid_size: Sequence[float] | None = None,
        cuboid_center: Sequence[float] = (0.0, 0.0, 0.0),
        cuboid_edge_amounts: Sequence[Sequence[float]] | None = None,
        cuboid_edge_modes: Sequence[Sequence[EdgeMode]] | None = None,
        symmetry: "Symmetry | None" = None,
        hull: "Hull | None" = None,
    ) -> PyShape:
        out = PyShape(
            sdf_fn,
            mn,
            mx,
            self.res,
            cuboid_size,
            cuboid_center,
            cuboid_edge_amounts,
            cuboid_edge_modes,
        )
        out._symmetry = symmetry
        # Not carried by default, for the reason `symmetry` is not: most operations here invalidate
        # it, and the failure is silent. Every caller that keeps one says so.
        out._hull = hull
        # colour is metadata, so it survives every exact transform rather than forcing a mesh
        out._colour = self._colour
        out._modifier = self._modifier
        out._nominal_size = None if self._nominal_size is None else list(self._nominal_size)
        out._nominal_anchor = self._nominal_anchor
        # A rotate, a translate or a mirror moves a feature without resizing it, so what the
        # composition recorded still holds; `scale` is the one transform that changes it, and
        # adjusts the figure at its own call site (SPEC E-8).
        out._finest_part = self._finest_part
        return out

    def with_nominal_size(self, size: Sequence[float], *, anchor: Any = None) -> PyShape:
        """Return this field carrying *size* as its nominal anchor box (SPEC S-2a).

        The SDF twin of :meth:`pybosl2.shapes3d.Bosl2Solid.with_nominal_size`, so a part can name
        the frame it anchors to without reaching for a native handle -- the thing that made the
        parts library CSG-only (TASKS T14). Like colour, the box rides the field as metadata and
        survives every exact transform; `bounds()` still reports the field's own exact extents.

        Args:
            size: The nominal box, as ``[x, y, z]``.
            anchor: Which point of that box the shape is positioned by; keeps the current one when
                omitted.

        Returns:
            A new shape around the same field, with the nominal box attached.

        """
        out = self._wrap(
            self._sdf_fn,
            self.mn,
            self.mx,
            self.cuboid_size,
            self.cuboid_center,
            self.cuboid_edge_amounts,
            self.cuboid_edge_modes,
        )
        out._nominal_size = [float(v) for v in size]
        if anchor is not None:
            out._nominal_anchor = anchor
        return out

    @property
    def size(self) -> "list[float] | None":
        """The nominal anchor box, or None if this shape never had one attached (SPEC S-2a)."""
        return None if self._nominal_size is None else list(self._nominal_size)

    def _record_anchor(self, anchor: Any) -> None:
        """Note that `reanchor()` moved this field onto *anchor* (see `Anchorable`)."""
        if self._nominal_size is not None:
            self._nominal_anchor = anchor

    # ---- colour: recorded on the field, applied when it is realized (SPEC C-19) -------------

    def _recoloured(self, colour: Any, modifier: str | None) -> PyShape:
        """Return a copy of this shape carrying *colour* and *modifier*."""
        out = self._wrap(
            self._sdf_fn,
            self.mn,
            self.mx,
            self.cuboid_size,
            self.cuboid_center,
            self.cuboid_edge_amounts,
            self.cuboid_edge_modes,
        )
        out._colour = colour
        out._modifier = modifier
        return out

    def _color_native(self, c: Any = None, alpha: float | None = None) -> PyShape:
        """Record the colour; it is applied to the mesh when the shape is realized."""
        return self._recoloured((c, alpha), self._modifier)

    def _highlight_native(self) -> PyShape:
        """Record the highlight (``#``) modifier."""
        return self._recoloured(self._colour, "highlight")

    def _ghost_native(self) -> PyShape:
        """Record the ghost (``%``) modifier."""
        return self._recoloured(self._colour, "ghost")

    def _apply_appearance(self, meshed: Any) -> Any:
        """Apply any recorded colour/modifier to *meshed* and return it."""
        if self._colour is not None:
            colour, alpha = self._colour
            meshed = meshed.color(colour, alpha) if alpha is not None else meshed.color(colour)
        if self._modifier == "highlight":
            meshed = meshed.highlight()
        elif self._modifier == "ghost":
            meshed = meshed.background()
        return meshed

    def sdf(self) -> LVTree:
        """Return the fully-evaluated libfive expression tree at the real coordinate trees."""
        return self._sdf_fn(lv.x(), lv.y(), lv.z())

    def bounds(self) -> Bounds3D:
        """Return this shape's axis-aligned bounding box (SPEC S-2b).

        Exact and cheap -- every SDF constructor records its tight ``mn``/``mx``, so no meshing is
        needed (unlike measuring a CSG solid). Matches :meth:`pybosl2.shapes3d.base.CsgSolid.bounds`.

        Returns:
            The :class:`~pybosl2.bounds.Bounds3D` box, carrying ``min``/``max``, ``center``,
            ``size`` and the per-axis extents.

        Examples:
            .. pythonscad-example::

                from pybosl2 import cuboid, use_backend

                with use_backend("sdf"):
                    shape = cuboid([40, 30, 20])
                print(shape.bounds().size)
                shape.show()

        """
        return Bounds3D.from_min_max(self.mn, self.mx)

    def vnf(self) -> "VNF":
        """Return this solid as a mesh (SPEC C-8, S-19a).

        For a solid a sweep built, this is the very mesh it was skinned from -- kept rather than
        discarded so that returning a `Solid` (S-19a) costs the caller nothing who wanted the mesh.
        For any other solid it is meshed on demand.

        Returns:
            The :class:`~pybosl2.vnf.VNF`, with faces wound counter-clockwise seen from outside.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Path2D

                bar = Path2D([[-5, -5], [5, -5], [5, 5], [-5, 5]], closed=True).linear_sweep(height=20)
                print(bar.vnf().volume())     # 2000.0
                bar.show()

        """
        from pybosl2.vnf import VNF

        stashed = getattr(self, "_vnf", None)
        if stashed is not None:
            return cast("VNF", stashed)
        return VNF.from_solid(self)

    def export(
        self, path: "str | os.PathLike[str]", *, file_format: str | None = None, check: bool = True
    ) -> "FilePath":
        """Write this shape to a file (SPEC S-53).

        The way out of the library: a shape you have built becomes a file you can slice, share or
        diff. The mesh formats are written by pybosl2 itself, so this works wherever
        ``import pybosl2`` does -- no CAD runtime required (S-54).

        Args:
            path: destination file. Its suffix picks the format -- ``.stl``, ``.obj``, ``.off``,
                ``.ply`` -- unless *file_format* overrides it.
            file_format: explicit format name (``"stl"``, ``"stla"`` for ASCII STL, ``"obj"``,
                ``"off"``, ``"ply"``).
            check: validate the mesh first and refuse to write one that is open or inside out
                (SPEC S-55). Pass ``False`` for a surface that is open on purpose.

        Returns:
            The path written, so the call can be chained or logged.

        Raises:
            Bosl2ValueError: If the format is unknown, or *check* is on and the mesh is not a
                closed, outward-wound solid.

        Examples:
            .. pythonscad-example::

                from pybosl2 import cuboid, cyl

                bracket = cuboid([40, 30, 10], rounding=3) - cyl(radius=4, height=20)
                bracket.export("bracket.stl")
                bracket.show()

        """
        from pathlib import Path as _FilePath

        from pybosl2.export import write_mesh

        return write_mesh(self.vnf(), _FilePath(path), file_format=file_format, check=check)

    # --- The CSG-only surface, refused explicitly (SPEC C-12, C-13, PAR-3) ---------------------
    # Declared as real methods rather than left to __getattr__ so that the neutral contract can
    # carry them: attachment is part of the core object model (C-12), and "the SDF backend refuses
    # it explicitly" (C-13) is better served by a method that says why than by a missing name.
    # They are real methods for a second reason too -- since Python 3.12 `isinstance` against a
    # runtime-checkable Protocol uses static lookup, so a member supplied only by __getattr__ makes
    # `isinstance(sdf_solid, Solid)` false for a perfectly good solid (PLAN T-6b).

    def _refuse(self, feature: str) -> "NoReturn":
        """Raise the standard refusal for a CSG-only feature (SPEC B-4, E-2)."""
        from pybosl2.exceptions import UnsupportedByBackendError

        raise UnsupportedByBackendError(
            feature,
            "sdf",
            hint=(
                "attachment, tagging and the edge treatments need a shape's face and edge "
                "structure, which a distance field does not retain. Build it on the default (csg) "
                "backend, or bring this field across with `.to_csg()` first."
            ),
        )

    # These take `*_args` deliberately. A refusal must fire however it is called, and
    # copying the CSG signature verbatim made `sdf_shape.attach()` raise TypeError about
    # missing arguments instead of the error that teaches (SPEC E-2). The loose form costs
    # the contract nothing: `(*args: Any, **kwargs: Any)` satisfies any protocol signature,
    # so `Shape` declares the real one and callers are checked against that (SPEC C-23).
    # These take `*_args` deliberately. A refusal must fire however it is called, and copying
    # the CSG signature verbatim made `sdf_shape.attach()` raise TypeError about missing
    # arguments instead of the error that teaches (SPEC E-2). The loose form costs the contract
    # nothing: `(*args: Any, **kwargs: Any)` satisfies any protocol signature, so `Shape`
    # declares the real one and callers are checked against that (SPEC C-23).
    def attach(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: attachment is a CSG-backend feature (SPEC C-13)."""
        self._refuse("attach")

    def position(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: attachment is a CSG-backend feature (SPEC C-13)."""
        self._refuse("position")

    def align(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: attachment is a CSG-backend feature (SPEC C-13)."""
        self._refuse("align")

    def tag(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: tagging serves attachment, which is CSG-only (SPEC C-13)."""
        self._refuse("tag")

    def tag_this(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: tagging serves attachment, which is CSG-only (SPEC C-13)."""
        self._refuse("tag_this")

    def diff(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: tag-driven boolean resolution is CSG-only (SPEC C-13). Use `-` instead."""
        self._refuse("diff")

    def intersect(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: tag-driven boolean resolution is CSG-only (SPEC C-13). Use `&` instead."""
        self._refuse("intersect")

    def realize(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: there are no attachments to resolve; attachment is CSG-only (SPEC C-13)."""
        self._refuse("realize")

    def edge_mask(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: edge treatments are CSG-only; use the `rounding=`/`chamfer=` parameters."""
        self._refuse("edge_mask")

    def edge_profile(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: edge treatments are CSG-only; use the `rounding=`/`chamfer=` parameters."""
        self._refuse("edge_profile")

    def edge_profile_asym(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: edge treatments are CSG-only; use the `rounding=`/`chamfer=` parameters."""
        self._refuse("edge_profile_asym")

    def corner_profile(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: corner treatments are CSG-only; use the `rounding=`/`chamfer=` parameters."""
        self._refuse("corner_profile")

    def face_profile(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: face treatments are CSG-only; use the `rounding=`/`chamfer=` parameters."""
        self._refuse("face_profile")

    def round_edges(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: edge treatments are CSG-only; use `cuboid(rounding=...)` instead."""
        self._refuse("round_edges")

    def chamfer_edges(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: edge treatments are CSG-only; use `cuboid(chamfer=...)` instead."""
        self._refuse("chamfer_edges")

    def cove_edges(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: edge treatments are CSG-only, and a cove has no constructor parameter."""
        self._refuse("cove_edges")

    def projection(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: a 2-D shadow of a field has no closed form (SPEC PAR-3). Use `.to_csg()`."""
        self._refuse("projection")

    def _center_size(self) -> tuple[list[float], list[float]]:
        """Return the bounding box as the raw ``(center, size)`` pair the native layer reports."""
        box = self.bounds()
        return list(box.center), list(box.size)

    def show(self) -> "SdfSolid":
        """Hand this shape to the renderer as the output of the script, and return it.

        Meshing the field is unavoidable here and is not the implicit conversion SPEC B-5
        forbids: rendering *is* meshing, and nothing meshed is handed back — the return value is
        this SDF shape, so the chain stays in SDF-land.

        Returns:
            This shape, so the call can be chained or assigned.
        """
        self._apply_appearance(self.mesh()).show()
        return self

    def mesh(self) -> Any:
        """Mesh this SDF into a real solid via frep() (cached after the first call).

        Pads `mn`/`mx` slightly beyond the shape's own tight bounding box before sampling:
        frep()'s octree evaluator needs the surface to lie strictly *inside* the sampled
        domain to see a sign change. Every constructor here sets mn/mx to the shape's exact
        bounds (e.g. cuboid()'s +-size/2), so any flat face sits exactly on the domain
        boundary -- libfive then finds no sign change there and leaves that face unmeshed
        (a hollow shell for e.g. a rounded box/cylinder, or an entirely empty mesh for a
        plain unrounded box, whose every face is flush with the domain boundary).
        """
        if self._mesh_cache is None:
            # BEFORE SAMPLING, NOT AFTER: a shape the grid cannot carry meshes to nothing, and an
            # empty viewport or an empty STL looks exactly like a modelling mistake (SPEC E-8).
            refuse_resolution_too_coarse(self.mn, self.mx, res=self.res, what="this solid")
            refuse_lost_part(self._finest_part, res=self.res)
            pad = [max(1e-3, (b - a) * 0.01) for a, b in zip(self.mn, self.mx, strict=False)]
            mn = [a - p for a, p in zip(self.mn, pad, strict=False)]
            mx = [b + p for b, p in zip(self.mx, pad, strict=False)]
            self._mesh_cache = native("frep")(self.sdf(), mn, mx, self.res)
        return self._mesh_cache

    def _baked(self) -> Any:
        """Return this SDF's mesh as a plain polyhedron -- an ordinary solid, not an frep handle.

        frep() hands back a handle that still carries the libfive field, and PythonSCAD only
        supports rendering that handle: reading its bounding box (``obj.position``/``obj.size``,
        what :meth:`~pybosl2.shapes3d.Bosl2Solid.bounds` and every bbox anchor need) corrupts it,
        so the next render segfaults the app -- exit -11, empty stderr, no geometry. Reading the
        vertices/faces out and rebuilding them as a polyhedron is safe and exact (the same
        triangles libfive produced), and the result behaves like any other CSG solid: measurable,
        unionable, reusable. Cached alongside :meth:`mesh`, so the field is meshed only once.

        Falls back to the frep handle itself when the mesh has no faces to rebuild from -- an
        empty field, or the numeric test mock, whose ``mesh()`` returns points only.
        """
        if self._baked_cache is None:
            handle = self.mesh()
            verts, faces = handle.mesh()
            if not verts and not faces:
                # The message used to name both causes and ask the caller to tell them apart by
                # re-meshing. The field can answer it: finding material proves the field is not
                # empty, so the mesh being empty is the resolution (SPEC E-8). Probing proves
                # presence only -- see `find_material` -- which is all this branch needs, and the
                # cost is paid on a path that has already failed (T151).
                inside = find_material(self._sdf_fn, self.mn, self.mx)
                cell = 1.0 / float(self.res)
                if inside is not None:
                    at = ", ".join(f"{c:g}" for c in inside)
                    raise Bosl2ValueError(
                        f"this solid meshed to nothing at res={self.res:g}, and the field is not "
                        f"empty -- there is material at ({at}). So the resolution is the problem: "
                        f"it resolves no feature finer than {cell:g}mm, and nothing in this solid "
                        f"is that thick. Pass a finer res= (SPEC E-8)."
                    )
                raise Bosl2ValueError(
                    f"this solid meshed to nothing at res={self.res:g}, and a probe of its own "
                    f"field found no material in its bounds, so the field is empty or very nearly "
                    f"so -- an intersection or a difference that removed everything is the usual "
                    f"cause. If it should not be empty, its features are finer than the "
                    f"{cell:g}mm this resolution keeps; pass a finer res= (SPEC E-8)."
                )
            # polyhedron() winds its faces the opposite way round from the mesh() output; handing
            # them over as-is builds the solid inside out (see VNF.polyhedron()).
            self._baked_cache = (
                native("polyhedron")(points=verts, faces=[list(f)[::-1] for f in faces], convexity=10)
                if verts and faces
                else handle
            )
        return self._baked_cache

    def __getattr__(self, name: str) -> Any:
        # A private name is this class's own bookkeeping, probed by copy/pickle/hasattr: answer
        # the miss here rather than meshing the field (libfive) -- and rather than asking the
        # frep() handle, whose attribute lookup segfaults PythonSCAD on an unknown name.
        if name.startswith("_"):
            raise AttributeError(name)
        # A CSG-only feature (attachment/anchoring) on the SDF backend raises a clear error rather
        # than meshing (libfive) just to fail with a confusing AttributeError. The dunder guard
        # that used to stand here could not fire: the line above returns for every name starting
        # with an underscore, which every dunder does, so it read as a condition doing work and
        # did none (T137).
        _unsupported = _unsupported_feature("sdf", name)
        if _unsupported is not None:
            raise _unsupported
        # Everything a caller can do to a *field* is implemented on this class, so anything left
        # is either an operation that genuinely needs a mesh (it consumes or produces mesh
        # topology) or a mistake. Meshing for the first is honest; meshing for the second is the
        # silent, lossy conversion SPEC B-5 forbids -- so say so instead (PLAN E-P6).
        if name in _MESH_OPERATIONS:
            return getattr(self.mesh(), name)
        raise _one_way_trip(name, because=f"the sdf backend has no {name!r}.")

    # ---- SDF-level composition ----

    def translate(self, v: Sequence[float]) -> PyShape:
        tx, ty, tz = (list(v) + [0.0, 0.0, 0.0])[:3]
        fn = self._sdf_fn
        new_fn = lambda x, y, z: fn(x - tx, y - ty, z - tz)  # noqa: E731
        new_mn = [self.mn[0] + tx, self.mn[1] + ty, self.mn[2] + tz]
        new_mx = [self.mx[0] + tx, self.mx[1] + ty, self.mx[2] + tz]
        new_center = (
            self.cuboid_center[0] + tx,
            self.cuboid_center[1] + ty,
            self.cuboid_center[2] + tz,
        )
        moved = None
        if self._symmetry is not None:
            direction, point = self._symmetry
            moved = (direction, (point[0] + tx, point[1] + ty, point[2] + tz))
        hull = None
        if self._hull is not None:
            points, radius = self._hull
            hull = ([[p[0] + tx, p[1] + ty, p[2] + tz] for p in points], radius)
        return self._wrap(
            new_fn,
            new_mn,
            new_mx,
            self.cuboid_size,
            new_center,
            self.cuboid_edge_amounts,
            self.cuboid_edge_modes,
            moved,
            hull,
        )

    def rotate(self, a: float | Sequence[float] | None = None, v: Sequence[float] | None = None) -> PyShape:
        """Rotate the SDF itself (`f(p) -> f(R^-1 p)`), exact and free -- no meshing involved.

        So (like translate()) a shape can still be .round()ed/.chamfer()ed/composed afterward
        without forcing an early mesh. Matches the real rotate(obj, a, v)'s two calling
        conventions: `rotate(angle, axis)`, or `rotate([x, y, z])` for Euler angles.

        Unlike translate(), this drops cuboid_size/cuboid_center metadata (so round()/chamfer()
        assert afterward) -- edges="TOP"/"LEFT"/etc. are global-frame selectors, evaluated
        before any rotation, the same order pybosl2's own anchor/edges-then-spin/orient applies
        them in, so treating edges post-rotation wouldn't mean what it looks like it means.

        Args:
            a: The shape or value to combine.
            v: The vector.

        """
        if a is None:
            raise Bosl2ValueError("rotate(): give an angle (with an axis) or a list of Euler angles.")
        m = _rotation_matrix(a, list(v) if v is not None else None)
        mt = [[m[j][i] for j in range(3)] for i in range(3)]  # transpose == inverse for a rotation
        fn = self._sdf_fn
        new_fn = lambda x, y, z: fn(  # noqa: E731
            mt[0][0] * x + mt[0][1] * y + mt[0][2] * z,
            mt[1][0] * x + mt[1][1] * y + mt[1][2] * z,
            mt[2][0] * x + mt[2][1] * y + mt[2][2] * z,
        )
        corners = [
            [
                self.mn[0] if i & 1 == 0 else self.mx[0],
                self.mn[1] if i & 2 == 0 else self.mx[1],
                self.mn[2] if i & 4 == 0 else self.mx[2],
            ]
            for i in range(8)
        ]
        if _turns_about_its_own_axis(self._symmetry, a, v):
            # The shape is being turned about the very line it is symmetric around, so it does not
            # move and neither does its box. Recomputing it from the rotated corners would report
            # a sphere 37% wider after a spin that cannot touch it.
            return self._wrap(new_fn, list(self.mn), list(self.mx), symmetry=self._symmetry)
        rotated = [[sum(m[r][k] * c[k] for k in range(3)) for r in range(3)] for c in corners]
        new_mn = [min(c[i] for c in rotated) for i in range(3)]
        new_mx = [max(c[i] for c in rotated) for i in range(3)]
        # A shape that knows a tighter containment than its own box says so in `_hull`, and this is
        # the only thing that reads it. Both boxes contain the solid, so the tighter of the two on
        # each axis contains it too -- which is why a cylinder may claim its axis segment grown by
        # its radius without the ball's extra height ever reaching the answer (T136).
        hull = None
        if self._hull is not None:
            hull_mn, hull_mx = _hull_box(self._hull, m)  # type: ignore[misc]
            new_mn = [max(new_mn[i], hull_mn[i]) for i in range(3)]
            new_mx = [min(new_mx[i], hull_mx[i]) for i in range(3)]
            points, radius = self._hull
            hull = ([[sum(m[r][k] * p[k] for k in range(3)) for r in range(3)] for p in points], radius)
        return self._wrap(new_fn, new_mn, new_mx, hull=hull)

    # ---- directional moves: exact, and they keep the field (SPEC C-1, PLAN E-P6) ------------

    def right(self, x: float) -> PyShape:
        """Move this shape *x* along +X.

        Args:
            x: The X coordinate.
        """
        return self.translate([x, 0.0, 0.0])

    def left(self, x: float) -> PyShape:
        """Move this shape *x* along -X.

        Args:
            x: The X coordinate.
        """
        return self.translate([-x, 0.0, 0.0])

    def back(self, y: float) -> PyShape:
        """Move this shape *y* along +Y.

        Args:
            y: The Y coordinate.
        """
        return self.translate([0.0, y, 0.0])

    def forward(self, y: float) -> PyShape:
        """Move this shape *y* along -Y.

        Args:
            y: The Y coordinate.
        """
        return self.translate([0.0, -y, 0.0])

    # SPEC C-22, with the CSG spelling: a mirror about the YZ or XZ plane is not two-dimensional.
    def xflip(self, x: float = 0.0) -> PyShape:
        """Mirror across the plane at *x*, perpendicular to X.

        Args:
            x: The X coordinate of the mirror plane.

        Returns:
            The mirrored shape.
        """
        return self.translate([-x, 0.0, 0.0]).mirror([1, 0, 0]).translate([x, 0.0, 0.0])

    def yflip(self, y: float = 0.0) -> PyShape:
        """Mirror across the plane at *y*, perpendicular to Y.

        Args:
            y: The Y coordinate of the mirror plane.

        Returns:
            The mirrored shape.
        """
        return self.translate([0.0, -y, 0.0]).mirror([0, 1, 0]).translate([0.0, y, 0.0])

    def up(self, z: float) -> PyShape:
        """Move this shape *z* along +Z.

        Args:
            z: The Z coordinate.
        """
        return self.translate([0.0, 0.0, z])

    def down(self, z: float) -> PyShape:
        """Move this shape *z* along -Z.

        Args:
            z: The Z coordinate.
        """
        return self.translate([0.0, 0.0, -z])

    def scale(self, v: float | Sequence[float]) -> PyShape:
        """Scale the SDF (`f(p) -> s_min * f(p / s)`), exact zero set, no meshing involved.

        `v` a single factor or a per-axis [sx, sy, sz], matching the real scale(). The value is
        renormalized by the smallest factor so it stays a conservative (never-overestimating)
        distance under non-uniform scaling; for uniform scaling it stays exact. Drops
        cuboid_size/cuboid_center metadata (so round()/chamfer() assert afterward), same
        rationale as rotate(): edge selectors are pre-transform concepts.

        Args:
            v: The vector.

        """
        s = [float(v)] * 3 if isinstance(v, (int, float)) else [float(a) for a in v]
        if not (all((a > 0 for a in s))):
            raise Bosl2ValueError(f"scale() factors must be positive, got {s}")
        fn = self._sdf_fn
        smin = min(s)
        new_fn = lambda x, y, z: smin * fn(x / s[0], y / s[1], z / s[2])  # noqa: E731
        new_mn = [self.mn[i] * s[i] for i in range(3)]
        new_mx = [self.mx[i] * s[i] for i in range(3)]
        # The hull survives a scale when scaling it is still a hull: always for a point set, and
        # for a ball only when the factors are equal, since an unevenly scaled ball is an ellipsoid.
        hull = None
        if self._hull is not None:
            points, radius = self._hull
            if radius == 0.0 or len(set(s)) == 1:
                hull = ([[p[i] * s[i] for i in range(3)] for p in points], radius * s[0])
        out = self._wrap(new_fn, new_mn, new_mx, hull=hull)
        if self._finest_part is not None:
            # Scaling up is how a shape built below the grid becomes meshable, and `res` is fixed
            # at construction (R-6), so the recorded part has to scale with it or the refusal
            # would outlive the problem.
            size, what = self._finest_part
            out._finest_part = (size * smin, what)
        return out

    def mirror(self, v: Sequence[float]) -> PyShape:
        """Reflect across the plane through the origin with normal `v`, exact and free.

        `f(p) -> f(Mp)`, with M the Householder reflection, matching the real mirror(). Drops
        cuboid_size/cuboid_center metadata, same rationale as rotate(): edge selectors are
        pre-transform concepts.

        Args:
            v: The vector.

        """
        nx, ny, nz = (float(a) for a in v)
        nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
        if not (nlen > 0):
            raise Bosl2ValueError("mirror() normal must be nonzero")
        nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
        m = [
            [1 - 2 * nx * nx, -2 * nx * ny, -2 * nx * nz],
            [-2 * nx * ny, 1 - 2 * ny * ny, -2 * ny * nz],
            [-2 * nx * nz, -2 * ny * nz, 1 - 2 * nz * nz],
        ]
        fn = self._sdf_fn
        # A reflection is its own inverse, so the same matrix maps sample points back.
        new_fn = lambda x, y, z: fn(  # noqa: E731
            m[0][0] * x + m[0][1] * y + m[0][2] * z,
            m[1][0] * x + m[1][1] * y + m[1][2] * z,
            m[2][0] * x + m[2][1] * y + m[2][2] * z,
        )
        corners = [
            [
                self.mn[0] if i & 1 == 0 else self.mx[0],
                self.mn[1] if i & 2 == 0 else self.mx[1],
                self.mn[2] if i & 4 == 0 else self.mx[2],
            ]
            for i in range(8)
        ]
        refl = [[sum(m[r][k] * c[k] for k in range(3)) for r in range(3)] for c in corners]
        new_mn = [min(c[i] for c in refl) for i in range(3)]
        new_mx = [max(c[i] for c in refl) for i in range(3)]
        return self._wrap(new_fn, new_mn, new_mx)

    def multmatrix(self, matrix: Sequence[Sequence[float]] | np.ndarray) -> PyShape:
        """Apply a 4x4 affine transformation matrix to the SDF, exact and free.

        Args:
            matrix: The 4x4 matrix to apply.
        """
        import numpy as np

        m = np.asarray(matrix, dtype=float)
        if not (m.shape == (4, 4)):
            raise Bosl2ValueError("multmatrix requires a 4x4 matrix")
        try:
            mt = np.linalg.inv(m)
        except np.linalg.LinAlgError:
            raise Bosl2ValueError("multmatrix requires an invertible matrix") from None

        fn = self._sdf_fn

        def new_fn(x, y, z):  # type: ignore[no-untyped-def]
            return fn(
                mt[0, 0] * x + mt[0, 1] * y + mt[0, 2] * z + mt[0, 3],
                mt[1, 0] * x + mt[1, 1] * y + mt[1, 2] * z + mt[1, 3],
                mt[2, 0] * x + mt[2, 1] * y + mt[2, 2] * z + mt[2, 3],
            )

        corners = [
            [
                self.mn[0] if i & 1 == 0 else self.mx[0],
                self.mn[1] if i & 2 == 0 else self.mx[1],
                self.mn[2] if i & 4 == 0 else self.mx[2],
            ]
            for i in range(8)
        ]
        transformed = []
        for c in corners:
            cx = m[0, 0] * c[0] + m[0, 1] * c[1] + m[0, 2] * c[2] + m[0, 3]
            cy = m[1, 0] * c[0] + m[1, 1] * c[1] + m[1, 2] * c[2] + m[1, 3]
            cz = m[2, 0] * c[0] + m[2, 1] * c[1] + m[2, 2] * c[2] + m[2, 3]
            transformed.append([cx, cy, cz])

        new_mn = [min(c[i] for c in transformed) for i in range(3)]
        new_mx = [max(c[i] for c in transformed) for i in range(3)]
        # A pure translation is a translate() spelt as a matrix, so the cuboid metadata is still
        # true of the result -- and it is what tells a later difference() that this shape is a
        # plain axis-aligned box it can trim against. Any rotation or scale in the matrix turns
        # the box into something else, so the metadata is dropped as before.
        if self.cuboid_size is not None and np.allclose(m[:3, :3], np.eye(3)):
            centre = [self.cuboid_center[i] + float(m[i, 3]) for i in range(3)]
            return self._wrap(
                new_fn,
                new_mn,
                new_mx,
                self.cuboid_size,
                centre,
                self.cuboid_edge_amounts,
                self.cuboid_edge_modes,
            )
        return self._wrap(new_fn, new_mn, new_mx)

    def _distribute(self, mats: list[np.ndarray]) -> list:  # type: ignore[type-arg]
        """Return a list of multmatrix copies of this shape, one per matrix."""
        return [self.multmatrix(m) for m in mats]

    def distribute_on_path(
        self,
        path: "Path3D",
        num_copies: int | None = None,
        spacing: float | None = None,
        start_pos: float | None = None,
        dist: Sequence[float] | None = None,
        rotate_children: bool = True,
    ) -> PyShape:
        """Distribute copies of this solid along *path*, oriented to the 3-D path direction.

        Works identically to :meth:`~pybosl2.shapes3d.Bosl2Solid.distribute_on_path`.

        Args:
            path: A :class:`~pybosl2.path3d.Path3D`.
            num_copies: Number of copies.
            spacing: Distance between copies.
            start_pos: Starting position along the path.
            dist: Explicit list of distances from path start.
            rotate_children: If True, rotate each copy to align with the path.

        Returns:
            A :class:`PyShape` union of all positioned copies.
        """
        import math

        import numpy as np

        length = path.perimeter()
        is_closed = getattr(path, "closed", False)
        if dist is not None:
            distances = sorted(float(x) for x in dist)
        elif start_pos is not None:
            if num_copies is not None and spacing is not None:
                distances = [start_pos + i * spacing for i in range(num_copies)]
            elif num_copies is not None:
                distances = list(np.linspace(start_pos, length, num_copies))
            else:
                distances = list(np.arange(start_pos, length, spacing))
        elif num_copies is not None and spacing is None:
            distances = list(np.linspace(0, length, num_copies, endpoint=not is_closed))
        else:
            if not (spacing is not None):
                raise Bosl2ValueError("distribute_on_path(): provide num_copies, spacing, or dist.")
            cnt = num_copies if num_copies is not None else int(math.floor(length / spacing)) + (0 if is_closed else 1)
            ptlist = [i * spacing for i in range(cnt)]
            center = sum(ptlist) / len(ptlist)
            if is_closed:
                distances = sorted((e - center) % length for e in ptlist)
            else:
                distances = [e + length / 2 - center for e in ptlist]
        distances = [min(max(dst, 0.0), length) for dst in distances]
        cutlist = path.cut_points(distances, closed=is_closed, direction=True)
        results: list[PyShape] = []
        for cp in cutlist:
            copied = self.translate([float(v) for v in cp.point])
            if rotate_children:
                d = np.asarray(cp.direction, dtype=float)
                n = np.asarray(cp.normal, dtype=float)
                xv = d / (float(np.linalg.norm(d)) or 1)
                zv = n / (float(np.linalg.norm(n)) or 1)
                yv = np.cross(zv, xv)
                yv = yv / (float(np.linalg.norm(yv)) or 1)
                rotm = np.eye(4)
                rotm[:3, 0], rotm[:3, 1], rotm[:3, 2] = xv, yv, zv
                copied = copied.multmatrix(rotm.tolist())
            results.append(copied)
        out = results[0]
        for r in results[1:]:
            out = out | r
        return out

    def to_sdf(self) -> PyShape:
        """Return self since the solid is already on the SDF backend (converter no-op)."""
        return self

    def to_csg(self) -> Any:
        """Convert to the CSG backend: mesh the SDF (libfive frep) and wrap it as a Bosl2Solid.

        Exact -- the meshed surface IS the field's zero set. This is the supported bridge for mixing
        an SDF shape into CSG booleans (``csg_solid | sdf_solid.to_csg()``). Needs libfive at call
        time (like any SDF meshing).

        The mesh is rebuilt as a polyhedron on the way over so what lands in the CSG world is an
        ordinary solid: one that can be measured (bounding box, bbox anchoring), combined, and
        used more than once. Handing the frep handle straight over cannot do any of that --
        measuring it corrupts it and the render then segfaults.
        """
        from pybosl2.shapes3d import Bosl2Solid

        return Bosl2Solid(self._baked())

    def bounding_box(self, excess: float = 0) -> PyShape:
        """Return the smallest axis-aligned cuboid containing this solid, grown by *excess*.

        Uses the stored exact ``mn``/``mx`` bounds (no meshing needed).

        Args:
            excess: Extra padding added to each dimension.

        Returns:
            A new :class:`PyShape` cuboid whose bounding box encloses this solid plus
            *excess* on every side.

        Example:

            .. code-block:: python

                from pybosl2.solid import sphere, use_backend

                with use_backend("sdf"):
                    ball = sphere(radius=10)
                    box = ball.bounding_box(excess=2)
                    # box.bounds() → size=(24, 24, 24)   (20 + 2 × 2)
        """
        center = [(a + b) / 2 for a, b in zip(self.mn, self.mx, strict=False)]
        size = [b - a + 2 * excess for a, b in zip(self.mn, self.mx, strict=False)]
        return cuboid(size).translate(center)

    def inside(self, point: Sequence[float]) -> bool:
        """Return ``True`` if *point* is inside (or on) this solid's surface.

        Evaluates the signed-distance field at *point* -- exact, no meshing.

        Args:
            point: A 3-D point ``[x, y, z]``.

        Returns:
            ``True`` when the SDF at *point* is ≤ 0.
        """
        tree = self.sdf()
        d = tree(float(point[0]), float(point[1]), float(point[2]))
        return bool(float(d) <= 0)

    def chain_hull(self, *others: PyShape) -> PyShape:
        """Return the chain-hull of this shape with *others* in order.

        Hulls consecutive pairs: ``hull(self, others[0]) | hull(others[0], others[1]) | ...``.

        Args:
            *others: Additional shapes to chain-hull with.

        Returns:
            A new :class:`PyShape` that is the union of the consecutive-pair hulls.
        """
        _require_same_backend("chain_hull", "sdf", *others)
        parts = [self] + list(others)
        if len(parts) < 2:
            return self
        result: PyShape | None = None
        for i in range(len(parts) - 1):
            pair_hull = parts[i].hull(parts[i + 1])
            result = pair_hull if result is None else result | pair_hull
        return result  # type: ignore[return-value]

    def offset3d(self, radius: float) -> PyShape:
        """Expand (positive *radius*) or contract (negative *radius*) this solid's surface.

        On the SDF backend this is exact and fast -- it adds or subtracts *radius*
        from the signed-distance field.  No meshing or minkowski needed.

        Args:
            radius: Offset distance.  Positive expands outward, negative contracts inward.

        Returns:
            A new :class:`PyShape` with the offset surface.

        Example:

            .. code-block:: python

                from pybosl2.solid import cuboid, use_backend

                with use_backend("sdf"):
                    box = cuboid([10, 20, 30])
                    bigger = box.offset3d(2)   # all faces pushed out by 2 mm
                    smaller = box.offset3d(-1)  # all faces pulled in by 1 mm
        """
        fa = self._sdf_fn

        def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
            return fa(x, y, z) - float(radius)

        r = float(radius)
        return PyShape(sdf_fn, [self.mn[i] - r for i in range(3)], [self.mx[i] + r for i in range(3)], self.res)

    def round3d(
        self,
        radius: float | None = None,
        *,
        outer_radius: float | None = None,
        inner_radius: float | None = None,
    ) -> PyShape:
        """Round the corners of this solid (BOSL2 round3d()).

        *radius* rounds all edges; *outer_radius* only convex corners;
        *inner_radius* only concave corners.  Uses three offset passes on the SDF
        field -- exact and fast, no minkowski.

        Args:
            radius: Radius for all corners.
            outer_radius: Radius for convex (outer) corners only.
            inner_radius: Radius for concave (inner) corners only.

        Returns:
            A new :class:`PyShape` with rounded edges.
        """
        orr = outer_radius if outer_radius is not None else (radius if radius is not None else 0)
        irr = inner_radius if inner_radius is not None else (radius if radius is not None else 0)
        return self.offset3d(orr).offset3d(-irr - orr).offset3d(irr)

    def __or__(self, other: PyShape) -> PyShape:
        _check_operand_backend("sdf", other, 3)
        return PyShape.union(self, other)

    def __and__(self, other: PyShape) -> PyShape:
        _check_operand_backend("sdf", other, 3)
        return PyShape.intersection(self, other)

    def __sub__(self, other: PyShape) -> PyShape:
        _check_operand_backend("sdf", other, 3)
        return PyShape.difference(self, other)

    def __ror__(self, other: PyShape) -> PyShape:
        _check_operand_backend("sdf", other, 3)
        return PyShape.union(other, self)

    def __rand__(self, other: PyShape) -> PyShape:
        _check_operand_backend("sdf", other, 3)
        return PyShape.intersection(other, self)

    def __rsub__(self, other: PyShape) -> PyShape:
        _check_operand_backend("sdf", other, 3)
        return PyShape.difference(other, self)

    def __add__(self, other: Any) -> PyShape:
        try:
            len(other)
            return self.translate(other)
        except (TypeError, ValueError):
            return NotImplemented

    def __radd__(self, other: Any) -> PyShape:
        try:
            len(other)
            return self.translate(other)
        except (TypeError, ValueError):
            return NotImplemented

    def __mul__(self, other: Any) -> PyShape:
        return self.scale(other)

    def __rmul__(self, other: Any) -> PyShape:
        return self.scale(other)

    @staticmethod
    def union(*shapes: PyShape) -> PyShape:
        """Return the union of the given PyShapes (min() of their SDFs), as one PyShape.

        Accepts either varargs or a single list. Flattens nested unions so chained
        ``a | b | c | ...`` expressions fold into a balanced O(log N) tree (SPEC B-11).
        """
        shs = _as_shape_list(shapes, call="union")
        if len(shs) == 1:
            return shs[0]
        fns: list[Callable[..., Any]] = []
        for s in shs:
            if s._union_terms is not None:
                fns.extend(s._union_terms)
            else:
                fns.append(s._sdf_fn)

        def sdf_fn(x, y, z):  # type: ignore[no-untyped-def]
            return _balanced(lv.min, [f(x, y, z) for f in fns])

        mn = [min(s.mn[i] for s in shs) for i in range(3)]
        mx = [max(s.mx[i] for s in shs) for i in range(3)]
        out = PyShape(sdf_fn, mn, mx, max(s.res for s in shs))
        out._union_terms = tuple(fns)
        out._finest_part = _finest_part_of(shs, "a part of this union")
        return out

    @staticmethod
    def intersection(*shapes: PyShape) -> PyShape:
        """Return the intersection of the given PyShapes (max() of their SDFs), as one PyShape.

        Accepts either varargs or a single list. Flattens nested intersections so
        chained ``a & b & c & ...`` expressions fold into a balanced O(log N) tree
        (SPEC B-11).
        """
        shs = _as_shape_list(shapes, call="intersection")
        if len(shs) == 1:
            return shs[0]
        fns: list[Callable[..., Any]] = []
        for s in shs:
            if s._intersect_terms is not None:
                fns.extend(s._intersect_terms)
            else:
                fns.append(s._sdf_fn)

        def sdf_fn(x, y, z):  # type: ignore[no-untyped-def]
            return _balanced(lv.max, [f(x, y, z) for f in fns])

        mn = [max(s.mn[i] for s in shs) for i in range(3)]
        mx = [min(s.mx[i] for s in shs) for i in range(3)]
        if not (all((mn[i] < mx[i] for i in range(3)))):
            raise Bosl2ValueError(f"intersection(): the shapes' bounding boxes don't overlap (got mn={mn}, mx={mx})")
        out = PyShape(sdf_fn, mn, mx, max(s.res for s in shs))
        out._intersect_terms = tuple(fns)
        return out

    @staticmethod
    def difference(shape: PyShape, *tools: PyShape) -> PyShape:
        """`shape` minus the union of every `tool` (max(f, -min(tools))), as one PyShape.

        Prunes tools whose bounding boxes are disjoint from *shape* and flattens
        chained differences / unioned tools into a single balanced O(log N) tool tree
        (SPEC B-11).

        Args:
            shape: The shape to operate on.
        """
        # The base is checked before the type test, so a `CsgSolid` is told it came from the
        # other backend rather than that it "must be a PyShape" -- an internal class name, and a
        # different complaint from the one the caller needs (T138, SPEC E-1, E-3).
        _require_same_backend("difference", "sdf", shape)
        if not (isinstance(shape, PyShape)):
            raise Bosl2ValueError(f"difference() base must be a PyShape, got {type(shape).__name__}")
        if not tools:
            return shape
        tls = _as_shape_list(tools, call="difference")
        # Prune strictly disjoint cutters so libfive never evaluates dead subtrees (SPEC B-11).
        active = [
            t for t in tls if all(t.mx[i] >= shape.mn[i] - 1e-9 and t.mn[i] <= shape.mx[i] + 1e-9 for i in range(3))
        ]
        if not active:
            return shape

        if shape._diff_terms is not None:
            fa, prior_tools = shape._diff_terms
            fns: list[Callable[..., Any]] = list(prior_tools)
        else:
            fa = shape._sdf_fn
            fns = []
        for t in active:
            if t._union_terms is not None:
                fns.extend(t._union_terms)
            else:
                fns.append(t._sdf_fn)

        def sdf_fn(x, y, z):  # type: ignore[no-untyped-def]
            return lv.max(fa(x, y, z), -_balanced(lv.min, [f(x, y, z) for f in fns]))

        mn, mx = _box_after_cutting(shape, active)
        out = PyShape(sdf_fn, mn, mx, shape.res)
        out._diff_terms = (fa, tuple(fns))
        # The base's own extent is the result's and is checked directly; what only this call knows
        # is how small the cutters were (SPEC E-8).
        out._finest_part = _finer_part(shape._finest_part, _finest_part_of(active, "a cutter in this difference"))
        return out

    # ---- cuboid-only edge treatments ----

    def _edge_treat(self, amount: float, edges: Any, except_edges: Any, mode: EdgeMode) -> PyShape:
        if not (self.cuboid_size is not None):
            raise Bosl2ValueError(f"{mode}() requires a cuboid-shaped PyShape (from pybosl2.sdf.cuboid())")
        if not (self.cuboid_edge_amounts is not None):  # pragma: no cover
            # defensive: cuboid() is the only place cuboid_size is set and it
            # always sets the amount/mode matrices with it, and every wrap carries the three
            # together, so a shape with a size but no edge state cannot exist.
            raise Bosl2ValueError(
                f"{mode}() requires the cuboid's per-edge treatment state (lost by rotate()/scale()/booleans)"
            )
        if not (self.cuboid_edge_modes is not None):  # pragma: no cover
            # defensive: cuboid() is the only place cuboid_size is set and it
            # always sets the amount/mode matrices with it, and every wrap carries the three
            # together, so a shape with a size but no edge state cannot exist.
            raise Bosl2ValueError(
                f"{mode}() requires the cuboid's per-edge treatment state (lost by rotate()/scale()/booleans)"
            )
        edge_set = resolve_edges(edges, except_edges or [])
        amounts = [row[:] for row in self.cuboid_edge_amounts]
        modes = [row[:] for row in self.cuboid_edge_modes]
        for a in range(3):
            for i in range(4):
                if edge_set[a][i]:
                    amounts[a][i] = amount
                    modes[a][i] = mode
        cx, cy, cz = self.cuboid_center
        size = self.cuboid_size
        # Rebuild ONE single-pass SDF from the merged state rather than max()-wrapping the
        # current SDF -- stacked coincident zero sets make libfive's mesher explode.
        new_fn = lambda x, y, z: _cuboid_edge_sdf(x - cx, y - cy, z - cz, size, amounts, modes)  # noqa: E731
        return self._wrap(
            new_fn,
            list(self.mn),
            list(self.mx),
            self.cuboid_size,
            self.cuboid_center,
            amounts,
            modes,
        )

    def round(
        self, radius: float, edges: EdgeAtom | list[EdgeAtom] = Anchor.ALL, except_edges: list[EdgeAtom] | None = None
    ) -> PyShape:
        """Round the selected edges by `radius`, in addition to any existing edge treatment.

        Args:
            radius: The radius.
            edges: Edges to treat.
            except_edges: Edges to spare.
        """
        return self._edge_treat(radius, edges, except_edges, EdgeMode.ROUND)

    def chamfer(
        self, size: float, edges: EdgeAtom | list[EdgeAtom] = Anchor.ALL, except_edges: list[EdgeAtom] | None = None
    ) -> PyShape:
        """Chamfer the selected edges by `size`, in addition to any existing edge treatment.

        Args:
            size: The size, one number or one per axis.
            edges: Edges to treat.
            except_edges: Edges to spare.
        """
        return self._edge_treat(size, edges, except_edges, EdgeMode.CHAMFER)

    # -- hull / projection: the counterparts of Bosl2Solid's, on the SDF side ------------------

    def hull(self, *others: Any, directions: int = 64, res: int | None = None) -> PyShape:
        """Return the convex hull of this shape, optionally together with *others*.

        See pybosl2.shapes3d.hull() for the equivalent BOSL2 hull().

        Args:
            directions: How many sample directions the hull is built from; more is smoother and slower.
            res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value
                applies.
                Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

        """
        # A `CsgSolid` is not a `PyShape`, so it fell to the point-set branch below and died in
        # `np.asarray(a, dtype=float)` -- "float() argument must be a string or a real number, not
        # 'CsgSolid'", which names neither the call nor the conversion. Point sets are still
        # welcome here; only a shape built by the other backend is not (T138, SPEC E-3).
        _require_same_backend("hull", "sdf", *others)
        args = list(self) + list(others) if isinstance(self, (list, tuple)) else [self] + list(others)

        if len(args) == 1 and isinstance(args[0], (list, tuple)) and args[0] and isinstance(args[0][0], PyShape):
            args = list(args[0])
        if not args:  # pragma: no cover - defensive: `self` is always in args, so this cannot fire
            # from the method form; kept for the day hull() also exists as a free function.
            raise Bosl2ValueError("hull() needs at least one shape or point set")

        entries: list[tuple[str, Any]] = []
        mn = [math.inf] * 3
        mx = [-math.inf] * 3
        child_res: list[Any] = []
        for a in args:
            if isinstance(a, PyShape):
                entries.append(("shape", a))
                child_res.append(a.res)
                for i in range(3):
                    mn[i] = min(mn[i], a.mn[i])
                    mx[i] = max(mx[i], a.mx[i])
            else:
                pts = np.asarray(a, dtype=float)
                if pts.ndim == 1:
                    pts = pts.reshape(1, -1)
                if not (pts.ndim == 2):
                    raise Bosl2ValueError(f"hull(): point arguments must be Nx3 array-likes, got shape {pts.shape}")
                if not (pts.shape[1] == 3):
                    raise Bosl2ValueError(f"hull(): point arguments must be Nx3 array-likes, got shape {pts.shape}")
                entries.append(("points", pts))
                for i in range(3):
                    mn[i] = min(mn[i], float(pts[:, i].min()))
                    mx[i] = max(mx[i], float(pts[:, i].max()))

        state: dict = {}  # type: ignore[type-arg]

        def planes() -> list[tuple[float, float, float, float]]:
            if "planes" not in state:
                pools = []
                for kind, v in entries:
                    if kind == "points":
                        pools.append(v)
                    else:
                        verts, _faces = v.mesh().mesh()
                        if not (verts):
                            raise Bosl2ValueError("hull(): a child shape meshed to nothing (empty geometry)")
                        pools.append(np.asarray(verts, dtype=float))
                sup = _support_points(np.concatenate(pools), directions)
                state["planes"] = _hull_planes([[float(c) for c in p] for p in sup])
            return state["planes"]  # type: ignore[no-any-return]

        def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
            terms = [nx * x + ny * y + nz * z - off for nx, ny, nz, off in planes()]
            return _balanced(lv.max, terms)

        return PyShape(
            sdf_fn,
            mn,
            mx,
            res if res is not None else (max(child_res) if child_res else 10),
        )

    def half_of(
        self,
        v: "Any" = Anchor.TOP,
        *,
        center: "bool | float | Sequence[float] | None" = None,
        s: float | None = None,
        cut_path: "Any" = None,
        cut_angle: float = 0,
        offset: float = 0,
    ) -> PyShape:
        """Keep the half of this solid on the positive side of the plane through *center* with normal *v*.

        The mask size *s* defaults to the solid's own bounding box diagonal plus margin.

        The signature matches the CSG `half_of()` exactly, defaults included (SPEC PAR-4, PAR-5):
        the two used to disagree on what a bare `half_of()` meant -- ``Anchor.TOP`` here against
        ``(1, 0, 0)`` there -- so the same code kept a different half depending on the backend,
        which is precisely what PAR-5 exists to prevent. The three profiled-cut parameters are
        CSG-only and refuse by name rather than being silently absent (SPEC B-9).

        Args:
            v: Plane normal direction (default: ``Anchor.TOP``, keeps the z >= 0 half).
            center: A point the plane passes through, or a scalar distance to shift the plane
                along *v* -- the same two forms the CSG `half_of()` takes. The scalar form used to
                raise `TypeError: 'float' object is not subscriptable` here, so a call that worked
                on one backend crashed on the other.
            s: Half of the mask's side length (auto-sized from bounds if None).
            cut_path: CSG only -- a profiled cut needs a path swept through the solid, which a
                distance field cannot express.
            cut_angle: CSG only, as *cut_path*.
            offset: CSG only, as *cut_path*.

        Returns:
            A new :class:`PyShape` representing the kept half.

        Raises:
            UnsupportedByBackendError: If a profiled-cut parameter is given.
        """
        for name, value, default in (("cut_path", cut_path, None), ("cut_angle", cut_angle, 0), ("offset", offset, 0)):
            if value != default:
                self._refuse(f"half_of({name}=)")
        v = resolve_anchor(v) if not isinstance(v, (list, tuple)) else v
        center = (0.0, 0.0, 0.0) if center is None else center
        if s is None:
            diag = [self.mx[i] - self.mn[i] for i in range(3)]
            s = 2.2 * math.sqrt(sum(d * d for d in diag)) + 2.0

        # A cube sitting entirely on the +Z side of the origin plane: rotating +Z onto *v* then
        # moving it to *center* gives the half-space that keeps the side *v* points to. (Shifting
        # it on all three axes instead, as this used to, leaves an octant -- so every half-cut
        # kept an eighth of the solid, and `right_half()` and `back_half()` kept the same one.)
        half_mask = cuboid([s] * 3).translate([0.0, 0.0, s / 2])
        # Align mask normal with the plane
        v3 = np.asarray(v, dtype=float)
        vn = float(np.linalg.norm(v3))
        if vn > 0:
            v3 = v3 / vn
            z_axis = np.array([0.0, 0.0, 1.0])
            if abs(float(np.dot(v3, z_axis))) > 0.9999:
                axis = np.array([1.0, 0.0, 0.0])
            else:
                axis = np.cross(z_axis, v3)
                axis = axis / float(np.linalg.norm(axis))
            angle = math.degrees(math.acos(float(np.dot(z_axis, v3))))
            half_mask = half_mask.rotate(angle, axis.tolist())
        # named `shift` rather than `offset`: `offset` is a parameter now (the CSG-only one), and
        # a local of the same name would shadow the value the refusal above checks
        if isinstance(center, (int, float)) and not isinstance(center, bool):
            shift = (float(center) * v3).tolist() if vn > 0 else [0.0, 0.0, 0.0]
        else:
            shift = [float(value) for value in cast("Sequence[float]", center)]
        half_mask = half_mask.translate(shift)
        return self & half_mask

    def left_half(self, x: float = 0, s: float | None = None) -> PyShape:
        """Keep the half of this solid where x ≤ *x* (negative-X half).

        Args:
            x: X-coordinate of the cutting plane.
            s: Half of the mask's side length (auto-sized from bounds if None).

        Returns:
            A new :class:`PyShape`.
        """
        return self.half_of([-1.0, 0.0, 0.0], center=[float(x), 0.0, 0.0], s=s)

    def right_half(self, x: float = 0, s: float | None = None) -> PyShape:
        """Keep the half of this solid where x ≥ *x* (positive-X half).

        Args:
            x: X-coordinate of the cutting plane.
            s: Half of the mask's side length (auto-sized from bounds if None).

        Returns:
            A new :class:`PyShape`.
        """
        return self.half_of([1.0, 0.0, 0.0], center=[float(x), 0.0, 0.0], s=s)

    def front_half(self, y: float = 0, s: float | None = None) -> PyShape:
        """Keep the half of this solid where y ≤ *y* (negative-Y half).

        Args:
            y: Y-coordinate of the cutting plane.
            s: Half of the mask's side length (auto-sized from bounds if None).

        Returns:
            A new :class:`PyShape`.
        """
        return self.half_of([0.0, -1.0, 0.0], center=[0.0, float(y), 0.0], s=s)

    def back_half(self, y: float = 0, s: float | None = None) -> PyShape:
        """Keep the half of this solid where y ≥ *y* (positive-Y half).

        Args:
            y: Y-coordinate of the cutting plane.
            s: Half of the mask's side length (auto-sized from bounds if None).

        Returns:
            A new :class:`PyShape`.
        """
        return self.half_of([0.0, 1.0, 0.0], center=[0.0, float(y), 0.0], s=s)

    def bottom_half(self, z: float = 0, s: float | None = None) -> PyShape:
        """Keep the half of this solid where z ≤ *z* (negative-Z half).

        Args:
            z: Z-coordinate of the cutting plane.
            s: Half of the mask's side length (auto-sized from bounds if None).

        Returns:
            A new :class:`PyShape`.
        """
        return self.half_of([0.0, 0.0, -1.0], center=[0.0, 0.0, float(z)], s=s)

    def top_half(self, z: float = 0, s: float | None = None) -> PyShape:
        """Keep the half of this solid where z ≥ *z* (positive-Z half).

        Args:
            z: Z-coordinate of the cutting plane.
            s: Half of the mask's side length (auto-sized from bounds if None).

        Returns:
            A new :class:`PyShape`.
        """
        return self.half_of([0.0, 0.0, 1.0], center=[0.0, 0.0, float(z)], s=s)

    # ---- native CSG passthrough methods (delegate via to_csg()) ----

    def minkowski(self, *others: PyShape) -> PyShape:
        """Minkowski sum with *others*.

        Dilating by a ball of radius *r* is exactly ``f(p) - r`` on a distance field, so each of
        *others* is read as the ball its bounding box inscribes -- half the **smallest** extent --
        and applied with :meth:`offset3d`.

        It took half the bounding box's *diagonal* until T135: the circumscribed ball, which reads
        1.73r for the sphere this is almost always called with and dilates by 73% too much. The two
        directions then disagreed with each other, since :meth:`minkowski_difference` has used the
        inscribed ball since T133 -- one solid eroded and re-dilated by the same sphere did not come
        back to itself. The inscribed ball is exact for a sphere, and smaller than the truth for
        anything else, which errs the same way in both directions.

        Args:
            *others: Additional shapes to compute the Minkowski sum with.

        Returns:
            A new :class:`PyShape`.
        """
        # `o.bounds()` is all this reads, and a `CsgSolid` answers it -- so a foreign solid was
        # silently accepted and this dilated by *its* inscribed ball, returning an `SdfSolid` that
        # looked right. The base class's `_check_operand` never ran, because this overrides it
        # (T138, SPEC A-6, E-3).
        _require_same_backend("minkowski", "sdf", *others)
        result = self
        for o in others:
            result = result.offset3d(min(o.bounds().size) / 2)
        return result

    def repair(self) -> PyShape:
        """Return self -- there is no mesh here to repair (SPEC A-6, B-5).

        `repair()` heals *mesh* topology: gaps, non-manifold edges, flipped winding. A distance
        field has no topology to heal. Its surface is wherever ``f(p) == 0``, every query point is
        unambiguously inside or outside, and the triangles only exist once something meshes it --
        after which they are the field's own zero set. So the honest answer is the one
        :meth:`render` already gives three methods down, and for the same reason.

        This read ``self.to_csg().repair()`` until T135: it meshed the field (B-5's lossy
        conversion) to repair a mesh that had just been generated from an exact surface, and handed
        back a `CsgSolid` from inside ``use_backend("sdf")`` -- so the next SDF boolean on the
        result raised `TypeError: invalid argument left to operator` from inside PythonSCAD, naming
        nothing the caller had written. Repairing the *meshed* solid is still available, said out
        loud: ``shape.to_csg().repair()``.

        Returns:
            This :class:`PyShape` unchanged.
        """
        return self

    def render(self) -> PyShape:
        """Return self — the SDF representation is already exact (no mesh simplification needed).

        Returns:
            This :class:`PyShape` unchanged.
        """
        return self

    def resize(self, newsize: Sequence[float]) -> PyShape:
        """Scale this solid so its bounding box matches *newsize* in each axis.

        A zero component leaves that axis unchanged.

        Args:
            newsize: Target size ``[sx, sy, sz]``.  Zero entries leave the
                corresponding axis untouched.

        Returns:
            A new :class:`PyShape` scaled to the target dimensions.

        Example:

            .. code-block:: python

                from pybosl2.solid import cuboid, use_backend

                with use_backend("sdf"):
                    shape = cuboid([10, 20, 30]).resize([50, 0, 60])
                    # shape.bounds() → size=[50, 20, 60]
        """
        size = self.bounds().size
        scale_factors: list[float] = []
        for i in range(3):
            n = float(newsize[i])
            s = size[i]
            scale_factors.append(n / s if n > 0 and s > 0 else 1.0)
        return self.scale(scale_factors)

    def separate(self) -> list[PyShape]:
        """Refuse: finding the connected lumps is a question about mesh topology (SPEC A-6, B-5).

        A field answers "is this point inside?" and nothing else. Which lumps the inside falls into
        is a question about *connectivity*, which a closed-form distance function does not carry --
        answering it means meshing, walking the shared edges, and grouping. Meshing is a one-way
        door (``to_sdf`` refuses on a CSG solid outright), so the pieces could not come back as
        fields even in principle.

        It meshed and returned `CsgSolid` pieces until T135, from inside ``use_backend("sdf")``.

        Raises:
            UnsupportedByBackendError: always, naming the explicit route.
        """
        raise _one_way_trip(
            "separate()",
            because="a distance field carries no connectivity, so which lumps the inside falls "
            "into is not a question it can answer.",
        )

    def wrap(self, radius: float, *, fn: int | None = None) -> PyShape:
        """Refuse: the native bend moves mesh vertices, which a field does not have (A-6, B-5).

        Returned a `CsgSolid` from inside ``use_backend("sdf")`` until T135. ``fn`` is the giveaway:
        it sets how many facets the bend is approximated with, and a field has no facets to set
        (SPEC B-9). Bending the *meshed* solid is still available, said out loud --
        ``shape.oversample(4).to_csg().wrap(20)``.

        Args:
            radius: Radius of the cylinder to wrap around. Named for the signature it shares.
            fn: Facet count for the bend, as above. Omitted, the ambient ``use_defaults(fn=...)``
                value applies; ``fn=0`` opts back out to fa/fs.

        Raises:
            UnsupportedByBackendError: always, naming the explicit route.
        """
        _ = (radius, fn)
        raise _one_way_trip(
            "wrap()",
            because="the native wrap bends mesh vertices, and a field has none; the bend has a "
            "closed form as a domain warp, but nobody has measured which convention PythonSCAD's "
            "wrap uses, so writing one here would be a guess rather than the same geometry.",
        )

    def pull(self, direction: Sequence[float], distance: float) -> PyShape:
        """Refuse: the native stretch moves mesh vertices (SPEC A-6, B-5).

        Returned a `CsgSolid` from inside ``use_backend("sdf")`` until T135. A field *does* have a
        closed form for this -- elongating along an axis is a clamp applied to the query point
        before evaluating -- but which plane the native call splits the solid at, and how it treats
        the material it stretches, has not been measured against the app; implementing it from the
        name would be a different solid wearing the same one.

        Args:
            direction: Direction vector ``[dx, dy, dz]`` to pull towards.
            distance: Amount to pull by.

        Raises:
            UnsupportedByBackendError: always, naming the explicit route.
        """
        _ = (direction, distance)
        raise _one_way_trip(
            "pull()",
            because="the native pull moves mesh vertices, and a field has none; its closed form "
            "is an axis clamp, but the native call's split plane has not been measured, so one "
            "written here would not be the same solid.",
        )

    def minkowski_difference(self, *diffs: PyShape, size: float = 1000) -> PyShape:
        """Erode this solid by each of *diffs*, which is what carving them out of its surface is.

        OpenSCAD builds this as ``box - minkowski(box - self, d)``: dilate the *outside* by *d* and
        keep what is left. Dilating the complement is eroding the solid, so on a distance field it
        is a negative offset: eroding by a ball of radius *r* is exactly ``f(p) + r``.

        A single offset can only stand for a diff that is a ball, so the radius is read as half the
        *smallest* bounding-box extent -- the inscribed ball, which is **exact** for the sphere
        this is almost always called with, and erodes by less than the truth for anything else, so
        the answer contains the real difference rather than cutting inside it. :meth:`minkowski`
        takes half the bounding box's *diagonal* instead, which is the circumscribed ball and reads
        1.73r for that same sphere; the two conventions disagree and this one is the one that is
        right where it is checkable.

        This read ``self.to_csg().minkowski_difference(*diffs, size=size)`` until T133, which
        converted the receiver and left the diffs as SDF shapes -- so the CSG implementation got a
        `PyShape` where it wanted a native solid and raised `TypeError: invalid argument left to
        operator`, from inside, naming nothing the caller had written. A conversion applied to one
        operand and not the other is the shape of defect T58 found in `debug_bezier_patches`.

        Args:
            *diffs: Shapes to erode this solid by.
            size: Accepted for the CSG spelling's signature; a field needs no bounding box.

        Returns:
            A new :class:`PyShape`, this solid eroded by each of *diffs*.

        """
        _ = size
        # As in :meth:`minkowski`, all this reads is `diff.bounds()` -- which a `CsgSolid` answers
        # -- so a foreign solid was accepted and eroded this field by *its* inscribed ball,
        # returning an `SdfSolid` that looked right (T138, SPEC A-6, E-3).
        _require_same_backend("minkowski_difference", "sdf", *diffs)
        result = self
        for diff in diffs:
            result = result.offset3d(-min(diff.bounds().size) / 2)
        return result

    def oversample(self, sides: int) -> PyShape:
        """Return self -- a field has no facets to subdivide, so this is a render hint (SPEC B-9).

        `oversample()` splits every triangle *sides*-fold, which is how the CSG backend gets a
        smooth :meth:`wrap` out of a coarse mesh. A field has no triangles until it is meshed, and
        how finely it is meshed is set then, by ``res``/``fn`` -- so the count is a statement about
        rendering and not about the surface. B-9 is explicit that such an argument may be accepted
        and ignored; what may not be ignored is one that changes the geometry, and this does not.

        It meshed and returned a `CsgSolid` from inside ``use_backend("sdf")`` until T135 -- which
        made it the one call where asking for a *smoother* result silently coarsened everything
        after it, by swapping an exact surface for a fixed set of triangles.

        Args:
            sides: Facets per facet. Accepted for the signature both backends share, and ignored.

        Returns:
            This :class:`PyShape` unchanged.
        """
        _ = sides
        return self

    def partition(
        self,
        spread: float = 10,
        cutsize: "float | Sequence[float]" = 10,
        cutpath: "str | Path2D" = "jigsaw",
        gap: float = 0,
        cutpath_centered: bool = True,
        *,
        spin: float = 0,
        slop: float = 0.0,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
    ) -> tuple[Self, Self]:
        """Split this solid into two interlocking halves -- in the field, exactly (SPEC A-6).

        The same code the CSG backend runs: `pybosl2.partitions.partition_solid`, which needs no
        backend of its own because a split is two intersections with a mask, and the mask is built
        through the 2-D facade by whichever backend is active (A-10). So the pieces that come back
        are fields, composable with everything else here.

        This read ``self.to_csg().partition(...)`` until T135, which meshed the receiver (B-5) and
        handed back two `CsgSolid` pieces from inside ``use_backend("sdf")``. It accepts exactly
        what the CSG spelling accepts, including a per-axis *cutsize* and a `Path2D` *cutpath*:
        T79 declared the narrower `float`/`str` on the evidence that the wider forms raised, and
        T81 recorded that the evidence could not tell "unsupported" from "unmeasurable here"
        because ``to_csg()`` cannot mesh under the numeric test mock. Measured in the app, every
        form worked; what the mock had been reporting was the mock.

        Args:
            spread: Distance between the two halves after splitting.
            cutsize: Size of the mask beyond the part.
            cutpath: Cut pattern; ``"jigsaw"``, ``"dovetail"``, etc.
            gap: Clearance gap between the two halves.
            cutpath_centered: Whether the cut-path is centered on the split plane.
            spin: Spin angle for the cut-path.
            slop: Extra slop for 3-D printed fits.
            fn: Smoothness override. Omitted, the ambient ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back
                out to fa/fs.
            fa: Minimum angle for smoothness. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
            fs: Minimum segment length for smoothness. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

        Returns:
            A ``(left, right)`` tuple of :class:`PyShape` solids.
        """
        from pybosl2.partitions import partition_solid

        parts = partition_solid(
            self,
            spread=spread,
            cutsize=cutsize,
            cutpath=cutpath,
            gap=gap,
            cutpath_centered=cutpath_centered,
            spin=spin,
            slop=slop,
            fn=fn,
            fa=fa,
            fs=fs,
        )
        return cast("tuple[Self, Self]", (parts[0], parts[1]))


# ---------------------------------------------------------------------------
# Section: Named CSG combinators (union / difference / intersection / hull)
# ---------------------------------------------------------------------------


def _as_shape_list(shapes: tuple[Any, ...], call: str = "union") -> list[PyShape]:
    """Return a list of PyShapes from varargs-or-single-iterable input.

    `union(a, b)` and `union([a, b])` both work, matching the two calling conventions the
    box libraries already mix (OpenSCAD-style children vs. pybosl2-style list arguments).

    Args:
        shapes: The varargs tuple as given.
        call: The caller's name, named in a cross-backend refusal (T138).

    """
    if len(shapes) == 1 and isinstance(shapes[0], (list, tuple)):
        shapes = tuple(shapes[0])
    out = list(shapes)
    if not (out):
        raise Bosl2ValueError("need at least one shape")
    # A shape from the other backend is a different complaint from "not a shape at all", and it
    # was reported as the latter: "every argument must be a PyShape, got ['CsgSolid']" named an
    # internal class, listed operands that were fine, and pointed at no conversion (SPEC E-1).
    _require_same_backend(call, "sdf", *out)
    if not all(isinstance(s, PyShape) for s in out):
        raise Bosl2ValueError(f"every argument must be a PyShape, got {[type(s).__name__ for s in out]}")
    return out


def _balanced(op: Callable[[LVTree, LVTree], LVTree], vals: list[Any]) -> LVTree:
    """Reduce `vals` with `op` as a balanced tree (depth log n) rather than a left fold.

    Depth n: same node count either way, but libfive re-evaluates the whole expression
    per sample point and shallow trees keep its interval pruning effective on wide unions.
    """
    while len(vals) > 1:
        vals = [op(vals[i], vals[i + 1]) if i + 1 < len(vals) else vals[i] for i in range(0, len(vals), 2)]
    return vals[0]


def _support_points(points: ArrayLike, n_dirs: int) -> NDArray[np.float64]:
    """Decimate a point cloud to at most `n_dirs + 6` extreme (support) points.

    For each of `n_dirs` directions spread over the sphere (a Fibonacci lattice, plus the 6
    axis directions so bounding-box extremes always survive), keep the farthest point along it.
    The hull of the survivors is an inscribed approximation of the cloud's hull: exact at
    every vertex that is the unique maximizer of some kept direction (a cuboid's 8 corners
    all are, well before n_dirs reaches double digits), with error bounded by the direction
    spacing for smooth clouds.
    """
    pts = np.asarray(points, dtype=float)
    i = np.arange(n_dirs)
    golden = math.pi * (3.0 - math.sqrt(5.0))
    zc = 1.0 - 2.0 * (i + 0.5) / n_dirs
    rad = np.sqrt(np.maximum(0.0, 1.0 - zc * zc))
    dirs = np.stack([np.cos(golden * i) * rad, np.sin(golden * i) * rad, zc], axis=1)
    axes = np.array(
        [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]],
        dtype=float,
    )
    dirs = np.concatenate([dirs, axes])
    idx = np.unique(np.argmax(pts @ dirs.T, axis=0))
    support: NDArray[np.float64] = pts[idx]
    return support


def _hull_planes(pts: list[list[float]]) -> list[tuple[float, float, float, float]]:
    """Return the supporting planes of the convex hull of `pts`.

    As (nx, ny, nz, offset) tuples with unit outward normals -- brute force over point triples
    (every non-degenerate triple whose plane has all points on one side is a hull face plane,
    deduplicated). O(n^4) in the point count, entirely fine for the tens-of-points sets
    convex_polyhedron()/hull() feed it, and it happens once in Python at construction time,
    not per SDF evaluation.
    """
    n = len(pts)
    scale = max(max(abs(v) for v in p) for p in pts) or 1.0
    eps = 1e-9 * scale

    planes: list[tuple[float, float, float, float]] = []
    seen: set = set()  # type: ignore[type-arg]
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                ax, ay, az = pts[i]
                ux, uy, uz = (pts[j][0] - ax, pts[j][1] - ay, pts[j][2] - az)
                vx, vy, vz = (pts[k][0] - ax, pts[k][1] - ay, pts[k][2] - az)
                nx, ny, nz = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
                nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
                if nlen < eps * scale:
                    continue  # collinear triple
                nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
                d = nx * ax + ny * ay + nz * az
                side = [nx * p[0] + ny * p[1] + nz * p[2] - d for p in pts]
                if all(abs(s) <= eps for s in side):
                    raise Bosl2ValueError("hull planes: points are coplanar -- that's a 2-D outline, not a solid")
                if all(s <= eps for s in side):
                    pass  # already outward
                elif all(s >= -eps for s in side):
                    nx, ny, nz, d = -nx, -ny, -nz, -d
                else:
                    continue  # not a supporting plane
                key = (round(nx, 7), round(ny, 7), round(nz, 7), round(d / scale, 7))
                if key in seen:
                    continue
                seen.add(key)
                planes.append((nx, ny, nz, d))
    if not (planes):
        raise Bosl2ValueError("hull planes: no supporting planes found -- are the points coplanar?")
    return planes


def _cuboid_flare_sdf(
    x: LVTree, y: LVTree, z: LVTree, size: list[float], r: float, edge_set: list[list[int]]
) -> LVTree:
    """Return the cuboid SDF with BOSL2's negative-rounding treatment on the selected edges.

    An external cove flare on the selected X/Y-axis edges: the top/bottom face extends outward
    by `r` in the horizontal direction, then a concave quarter-arc sweeps back to the side
    face -- exactly BOSL2's construction (an added edge block with a cylinder of radius `r`,
    centered `r` outward horizontally and `r` inward vertically from the edge, carved out of
    it). Z-axis edges are rejected by cuboid() itself, matching BOSL2's own assert.
    """
    p = [x, y, z]
    b = [s / 2 for s in size]
    base = lv.max(lv.max(lv.abs(x) - b[0], lv.abs(y) - b[1]), lv.abs(z) - b[2])
    d = base
    # EDGE_OFFSETS row order for axis 0 (X) and 1 (Y): the perpendicular signs run
    # [(-,-), (+,-), (-,+), (+,+)] over (horizontal-perp, z).
    for axis in (0, 1):
        hperp = 1 - axis  # the horizontal axis perpendicular to the edge direction
        for i, (sh, sz_) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            if not edge_set[axis][i]:
                continue
            # Block: r wide just outside the side face, r tall just inside the z face.
            block = lv.max(
                lv.max(
                    lv.abs(p[axis]) - b[axis],
                    lv.abs(p[hperp] - sh * (b[hperp] + r / 2)) - r / 2,
                ),
                lv.abs(p[2] - sz_ * (b[2] - r / 2)) - r / 2,
            )
            # Concave arc: carve the cylinder centered r outward / r inward from the edge.
            du = p[hperp] - sh * (b[hperp] + r)
            dv = p[2] - sz_ * (b[2] - r)
            flare = lv.max(block, r - lv.sqrt(du * du + dv * dv))
            d = lv.min(d, flare)
    return d


def _cuboid_at_corner(
    p1: "PointLike",
    p2: "PointLike | None",
    size: "float | Sequence[float] | None",
    rounding: float,
    chamfer: float,
    edges: "EdgeAtom | list[EdgeAtom]",
    except_edges: "list[EdgeAtom] | None",
    res: int,
    spin: float,
    orient: "Anchor | Sequence[float]",
) -> PyShape:
    """Build a cuboid placed by its corner rather than by an anchor -- `cuboid(p1=, p2=)`.

    Two opposing corners give the size and the position together, so *size* is ignored and the
    corner does the anchoring -- as on the CSG side, where `p1=` forces BOTTOM_FRONT_LEFT rather
    than composing with `anchor=`. With *p1* alone, *size* still says how big and *p1* only says
    where.

    Args:
        p1: One corner.
        p2: The opposing corner, or ``None``.
        size: The size as passed, used only when *p2* is ``None``.
        rounding: Rounding radius for the edges.
        chamfer: Chamfer size for the edges.
        edges: Which edges to treat.
        except_edges: Which edges to leave alone.
        res: Sampling resolution.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
        spin: Z-axis rotation in degrees.
        orient: Direction to rotate the top towards.

    Returns:
        The placed cuboid.

    """
    corner = [float(v) for v in p1]
    if p2 is not None:
        low = [min(float(a), float(b)) for a, b in zip(p1, p2, strict=True)]
        high = [max(float(a), float(b)) for a, b in zip(p1, p2, strict=True)]
        size, corner = [high[i] - low[i] for i in range(3)], low
    box = cuboid(
        size=size,
        rounding=rounding,
        chamfer=chamfer,
        edges=edges,
        except_edges=except_edges,
        res=res,
        anchor=FRONT + LEFT + BOTTOM,
        spin=spin,
        orient=orient,
    )
    return box.translate(corner)


def _teardrop_bottom_sdf(
    base: "Callable[[Any, Any, Any], Any]",
    sz: list[float],
    rounding: float,
    chamfer: float,
    edge_set: list[list[int]],
    teardrop: bool | float,
) -> "Callable[[Any, Any, Any], Any]":
    """Wrap a cuboid field so its bottom rounding is clipped flat for printability.

    Below the clip plane every horizontal slice of the clipped solid is the *same* slice, so the
    field below it is the field *at* it: hold `z` at the plane and the cross-section extrudes down
    for free, then intersect with the floor to stop it. No arc is re-derived and no fill solid is
    unioned -- the CSG spelling has to build one, because a mesh has no way to say "this slice,
    continued", and it pays for that with a facet-snapping step this does not need.

    Args:
        base: The cuboid's field, before clipping.
        sz: The cuboid's size, whose Z gives the floor and the clip plane.
        rounding: The rounding radius; without one there is no overhang to clip.
        chamfer: The chamfer size, used only to refuse a combination this does not build.
        edge_set: The resolved edge selection, likewise.
        teardrop: ``True``, an angle, or ``False``.

    Returns:
        The clipped field, or *base* unchanged when nothing is clipped.

    Raises:
        Bosl2NotImplementedError: For a teardrop on a chamfer or on a restricted edge set.

    """
    from pybosl2._edges_lang import EDGES_ALL
    from pybosl2._helpers import teardrop_clip

    if teardrop is False or teardrop is None:
        return base
    if chamfer:
        raise Bosl2NotImplementedError(
            "cuboid(): teardrop= is built for rounding=, not chamfer=. A bottom chamfer already "
            "leans at its chamfer angle, so set that angle rather than clipping it."
        )
    if rounding and edge_set != EDGES_ALL:
        raise Bosl2NotImplementedError(
            "cuboid(): teardrop= is built for the default edge set. On a restricted one the "
            "bottom edges need not be rounded at all, and the slice below the clip is no longer "
            "the cuboid's own cross-section. Round every edge, or clip the overhang yourself."
        )
    drop, _keep = teardrop_clip(rounding, teardrop)
    if drop <= 1e-12:
        return base
    floor = -sz[2] / 2
    plane = floor + drop

    def clipped(x: "Any", y: "Any", z: "Any") -> "Any":
        return lv.max(base(x, y, lv.max(z, plane)), floor - z)

    return clipped


def cuboid(
    size: float | Sequence[float] | None = None,
    p1: "PointLike | None" = None,
    p2: "PointLike | None" = None,
    rounding: float = 0,
    chamfer: float = 0,
    edges: EdgeAtom | list[EdgeAtom] = Anchor.ALL,
    except_edges: list[EdgeAtom] | None = None,
    trimcorners: bool = True,
    teardrop: bool | float = False,
    res: int = 10,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
) -> PyShape:
    """Return a cuboid with optional per-edge rounding or chamfering as a libfive SDF.

    Built as a libfive signed distance function (F-Rep) and returned as a PyShape (meshed
    lazily, via frep(), on first use) -- see pybosl2.shapes3d.cuboid() for the equivalent
    BOSL2-style mesh-CSG version (identical `edges=`/`except_edges=` semantics; both accept
    the same edge selector values, since pybosl2.sdf.edges's edge-set resolver is a
    byte-for-byte copy of pybosl2's own).

    `rounding` and `chamfer` are mutually exclusive in a single call (matching
    pybosl2.shapes3d.cuboid()); to mix both on different edges of the same cuboid, chain
    PyShape.round()/.chamfer() calls instead, e.g.
    `cuboid(size).round(2, edges=Anchor.Z).chamfer(1, edges=[TOP+LEFT])`.

    Args:
        size:         size of the cuboid, a number or length-3 vector
        p1: Place the cuboid's corner here instead of anchoring it. Forces the anchor to
            BOTTOM_FRONT_LEFT.
        p2: With *p1*, the opposing corner -- the two together give the size and the position, so
            *size* is ignored.
        rounding:     edge rounding radius applied to every selected edge (default: no rounding)
        chamfer:      edge chamfer size applied to every selected edge (default: no chamfer)
        edges:        edges to treat -- "ALL"/"NONE"/"X"/"Y"/"Z", a single edge vector (e.g.
                      TOP+LEFT), a list of edge vectors, or a raw 3x4 edge array (default "ALL")
        except_edges: edges to explicitly exclude from `edges` (BOSL2's `except=` synonym;
            `except` is a Python keyword)
        trimcorners: Trim the corners where three treated edges meet (default True). False leaves
            the three treatments meeting at a point, which is BOSL2's "intersection of three
            cylinders". Per-edge amounts are always untrimmed: a corner where three *differently*
            treated edges meet has no single amount to trim it by.
        teardrop: Cap how far the bottom rounding may lean from vertical, for printability --
            ``True`` for 45 degrees, a number for its angle. Unlike the CSG spelling this needs no
            facet snapping: the field is exact, so the clip lands where it is asked to.
        res: libfive meshing resolution passed to frep() (default 10; higher = finer mesh). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
        anchor:       anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.

    Examples:
        .. pythonscad-example::

            import pybosl2.sdf.shapes3d as sdf_s3d
            shape = sdf_s3d.cuboid([20.0, 20.0, 20.0], rounding=4)
            shape.show()

        .. pythonscad-example::

            import pybosl2.sdf.shapes3d as sdf_s3d
            shape = sdf_s3d.cuboid([20.0, 20.0, 20.0], chamfer=4)
            shape.show()

        Rounding only the 4 vertical edges (the per-axis-composition fallback path, not the
        exact-formula ``edges="ALL"`` case above):

        .. pythonscad-example::

            from pybosl2 import Anchor
            import pybosl2.sdf.shapes3d as sdf_s3d
            shape = sdf_s3d.cuboid([20.0, 20.0, 20.0], rounding=4, edges=Anchor.Z)
            shape.show()

    """
    if p1 is not None:
        return _cuboid_at_corner(p1, p2, size, rounding, chamfer, edges, except_edges, res, spin, orient)

    if size is None:
        size = [1, 1, 1]
    if rounding and chamfer:
        raise Bosl2ValueError("Cannot specify nonzero value for both rounding and chamfer")
    sz: list[float] = [float(size)] * 3 if isinstance(size, (int, float)) else [float(v) for v in size]
    edge_set = resolve_edges(edges, except_edges or [])
    half = [s / 2 for s in sz]
    if rounding < 0:
        # BOSL2's negative rounding: an external cove flare on the selected edges (see
        # _cuboid_flare_sdf). Same restriction as BOSL2: no Z-aligned edges.
        if not (edge_set[2] == [0, 0, 0, 0]):
            raise Bosl2ValueError("Cannot use negative rounding with Z aligned edges")
        r = -rounding
        sdf_fn = lambda x, y, z: _cuboid_flare_sdf(x, y, z, sz, r, edge_set)  # noqa: E731
        # The flares stick out horizontally by r on whichever sides have a flared edge --
        # widen the meshing bounds accordingly (cuboid_size stays unset: the flared solid
        # is no longer a plain cuboid, so chained edge treatments would be wrong).
        mn = [-half[0], -half[1], -half[2]]
        mx = [half[0], half[1], half[2]]
        for axis, hperp in ((0, 1), (1, 0)):
            for i, (sh, _sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
                if edge_set[axis][i]:
                    if sh < 0:
                        mn[hperp] = min(mn[hperp], -half[hperp] - r)
                    else:
                        mx[hperp] = max(mx[hperp], half[hperp] + r)
        shape = PyShape(sdf_fn, mn, mx, res)
        offset = _anchor_offset_box3(sz, [int(a) for a in anchor])
        return _place(shape, offset, spin, orient)
    mode = EdgeMode.CHAMFER if chamfer else EdgeMode.ROUND
    amount = chamfer if chamfer else rounding
    amounts, modes = _edge_matrices(amount, edge_set, mode)
    sdf_fn = lambda x, y, z: _cuboid_edge_sdf(x, y, z, sz, amounts, modes, trimcorners)  # noqa: E731
    sdf_fn = _teardrop_bottom_sdf(sdf_fn, sz, rounding, chamfer, edge_set, teardrop)
    shape = PyShape(
        sdf_fn,
        [-half[0], -half[1], -half[2]],
        half,
        res,
        cuboid_size=sz,
        cuboid_edge_amounts=amounts,
        cuboid_edge_modes=modes,
    )
    offset = _anchor_offset_box3(sz, [int(a) for a in anchor])
    return _place(shape, offset, spin, orient)


def cube(
    size: float | Sequence[float] = 1,
    rounding: float = 0,
    chamfer: float = 0,
    edges: "EdgeAtom | list[EdgeAtom]" = Anchor.ALL,
    except_edges: "list[EdgeAtom] | None" = None,
    trimcorners: bool = True,
    teardrop: bool | float = False,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a cube as a libfive SDF -- :func:`cuboid` with one size, and the same edge options.

    Args:
        size: size of the cube, a number or length-3 vector.
        rounding: Rounding radius for the edges, as :func:`cuboid` builds it.
        chamfer: Chamfer size for the edges, as :func:`cuboid` builds it.
        edges: Which edges to treat; the whole edge language :func:`cuboid` accepts.
        except_edges: Which edges to leave alone.
        trimcorners: Trim the corners where three treated edges meet (default True). False leaves
            the three treatments meeting at a point, which is BOSL2's "intersection of three
            cylinders". Per-edge amounts are always untrimmed: a corner where three *differently*
            treated edges meet has no single amount to trim it by.
        teardrop: Cap how far the bottom rounding may lean from vertical, for printability --
            ``True`` for 45 degrees, a number for its angle.
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on FRONT+LEFT+BOTTOM (SPEC B2-3).
        anchor: anchor point (default Anchor.CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=FRONT + LEFT + BOTTOM)
    return cuboid(
        size=size,
        rounding=rounding,
        chamfer=chamfer,
        edges=edges,
        except_edges=except_edges,
        trimcorners=trimcorners,
        teardrop=teardrop,
        anchor=anchor,
        spin=spin,
        orient=orient,
        res=res,
    )


# ---------------------------------------------------------------------------
# Section: Other simple solids without a BOSL2 rounding/chamfer concept
# ---------------------------------------------------------------------------


def octahedron(
    size: float = 1,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return an octahedron with axis-aligned points (`|x|+|y|+|z| <= size/2`), as a libfive SDF.

    Args:
        size: A scalar (circumscribed cube edge) or ``(dx, dy, dz)`` tuple.
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    """
    s = size / 2
    sdf_fn = lambda x, y, z: lv.abs(x) + lv.abs(y) + lv.abs(z) - s  # noqa: E731
    shape = PyShape(sdf_fn, [-s, -s, -s], [s, s, s], res)
    pts = [[s, 0, 0], [-s, 0, 0], [0, s, 0], [0, -s, 0], [0, 0, s], [0, 0, -s]]
    offset = _anchor_offset_hull3(pts, anchor)
    return _place(shape, offset, spin, orient)


def _axis_aligned_box(shape: PyShape) -> "tuple[list[float], list[float]] | None":
    """Return the exact box *shape* fills, or None if it is not a plain axis-aligned box.

    `cuboid_size`/`cuboid_center` are only ever set by `cuboid()` and survive translation alone --
    rotate(), scale() and every boolean drop them -- so a shape that still carries them is
    axis-aligned. An edge treatment rounds the corners away, so a treated cuboid no longer fills
    its box and is excluded.
    """
    if shape.cuboid_size is None:
        return None
    treatments = shape.cuboid_edge_amounts
    if treatments is not None and any(any(amount for amount in row) for row in treatments):
        return None
    half = [float(s) / 2 for s in shape.cuboid_size]
    centre = [float(c) for c in shape.cuboid_center]
    return ([centre[i] - half[i] for i in range(3)], [centre[i] + half[i] for i in range(3)])


def _box_after_cutting(base: PyShape, tools: "list[PyShape]") -> "tuple[list[float], list[float]]":
    """Return the bounds of *base* minus *tools*, tightened where a cut provably trims an end.

    A difference kept the base's box verbatim, which is safe but not exact -- and exact bounds are
    the whole point of this backend (PAR-5). Trimming an *arbitrary* cut is not possible without
    the geometry, but one case is both common and provable: a cut that is a plain axis-aligned box
    spanning the base's full cross-section on two axes and overhanging one end on the third
    removes everything past that end, so the base's extent there ends at the cut's near face.

    This is what a part does to square off a moulding: `TrussClip` trimmed its ends this way and
    kept reporting the untrimmed height, 6mm taller than the CSG twin of the same code.

    Args:
        base: The solid being cut.
        tools: The solids being removed from it.

    Returns:
        The tightened ``(mn, mx)``; the base's own box where nothing could be proved.

    """
    mn, mx = list(base.mn), list(base.mx)
    span = [float(base.mx[i]) - float(base.mn[i]) for i in range(3)]
    epsilon = 1e-9 * (max(span) or 1.0)
    for tool in tools:
        box = _axis_aligned_box(tool)
        if box is None:
            continue
        cut_mn, cut_mx = box
        for axis in range(3):
            across = [i for i in range(3) if i != axis]
            covers_cross_section = all(
                cut_mn[i] <= float(base.mn[i]) + epsilon and cut_mx[i] >= float(base.mx[i]) - epsilon for i in across
            )
            if not covers_cross_section:
                continue
            reaches_low = cut_mn[axis] <= float(base.mn[axis]) + epsilon
            reaches_high = cut_mx[axis] >= float(base.mx[axis]) - epsilon
            if reaches_low and not reaches_high:
                mn[axis] = max(mn[axis], cut_mx[axis])
            elif reaches_high and not reaches_low:
                mx[axis] = min(mx[axis], cut_mn[axis])
    if any(mx[i] - mn[i] <= epsilon for i in range(3)):
        return list(base.mn), list(base.mx)  # the cuts leave nothing to measure; say nothing
    return mn, mx


def rotate_extrude(
    paths: "Path2D | Sequence[Path2D]",
    angle: float = 360.0,
    res: int = 10,
) -> PyShape:
    """Revolve a 2-D profile about the Z axis, as a libfive SDF.

    A revolve is the one 2-D -> 3-D operation that is *natural* in a distance field: the solid's
    field at ``(x, y, z)`` is the profile's own 2-D field read at ``(hypot(x, y), z)``, because
    every point's distance to a surface of revolution is its distance in the half-plane it lies
    in. So this is exact wherever `_polygon_sdf_xy` is, with no meshing and no approximation of
    the revolve itself.

    The profile is taken in the same frame OpenSCAD's ``rotate_extrude()`` uses: X is the radius
    from the Z axis, Y becomes Z. A profile crossing the axis is rejected -- the revolved solid
    would be self-intersecting, which OpenSCAD refuses too.

    Args:
        paths: The profile outline as a `Path2D`, or several disjoint ones (SPEC C-7a).
        angle: Sweep in degrees (default 360, a full revolution).
        res: libfive meshing resolution passed to frep(). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The revolved solid.

    Raises:
        ValueError: If a profile is empty, has fewer than 3 points, or crosses the Z axis.

    """
    if paths is None or len(paths) == 0:
        raise Bosl2ValueError("rotate_extrude(): needs at least one profile outline")
    path_list = as_path_list(paths, "paths", "rotate_extrude")
    if not path_list:  # pragma: no cover - as_path_list never empties a non-empty input
        raise Bosl2ValueError("rotate_extrude(): needs at least one profile outline")
    for outline in path_list:
        points = np.asarray(outline, dtype=float)
        if len(points) < 3:
            raise Bosl2ValueError(f"rotate_extrude(): a profile needs at least 3 points, got {len(points)}")
        if float(points[:, 0].min()) < -1e-9:
            raise Bosl2ValueError(
                "rotate_extrude(): the profile crosses the Z axis (a negative X), so the revolved "
                "solid would intersect itself; keep every profile point at x >= 0."
            )

    swept = angle % 360 if (angle > 360 or angle < 0) else angle
    sin_a, cos_a = math.sin(math.radians(swept)), math.cos(math.radians(swept))

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        radius = _lv_hypot(x, y)
        profile = None
        for outline in path_list:
            d = _polygon_sdf_xy(radius, z, outline)
            profile = d if profile is None else lv.min(profile, d)
        assert profile is not None, "the path list was checked non-empty above"
        if swept <= 0 or swept >= 360:
            return profile
        # The same angular sector pie_slice() cuts: two half-planes, intersected below 180
        # degrees and unioned above it.
        first = -y
        second = y * cos_a - x * sin_a
        sector = lv.max(first, second) if swept <= 180 else lv.min(first, second)
        return lv.max(profile, sector)

    corners = np.vstack([np.asarray(outline, dtype=float) for outline in path_list])
    radius = float(np.abs(corners[:, 0]).max())
    z_low, z_high = float(corners[:, 1].min()), float(corners[:, 1].max())
    xmn, ymn, xmx, ymx = _sector_xy_bounds(radius, swept)
    return PyShape(sdf_fn, [xmn, ymn, z_low], [xmx, ymx, z_high], res)


def tapered_polygon_prism(
    paths: "Path2D | Sequence[Path2D]",
    height: float,
    scale_bottom: float = 1.0,
    scale_top: float = 1.0,
    res: int = 10,
) -> PyShape:
    """Extrude a polygon whose cross-section scales linearly from bottom to top, as an SDF.

    The same construction the box `prismoid()` uses for its taper, with a polygon in place of the
    rectangle: at each height the local scale is interpolated (clamped outside the ends, so no
    per-point branch is needed) and the profile's own 2-D field is read in that scaled frame.
    Dividing the sample point by the scale and multiplying the distance back is the standard rule
    for a uniform scale, so the result is exact on the faces and carries the same documented
    underestimate past edges and vertices that `polygon_prism()` does.

    Sits on z=0, like `polygon_prism()`.

    Args:
        paths: The base outline as a `Path2D`, or several disjoint ones (SPEC C-7a).
        height: Extrusion height along +Z.
        scale_bottom: Cross-section scale at z=0.
        scale_top: Cross-section scale at z=height.
        res: libfive meshing resolution passed to frep(). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The tapered prism.

    Raises:
        ValueError: If a scale is not positive, or the height is not positive.

    """
    if height <= 0:
        raise Bosl2ValueError(f"tapered_polygon_prism(): height must be positive, got {height}")
    if scale_bottom <= 0 or scale_top <= 0:
        raise Bosl2ValueError(f"tapered_polygon_prism(): scales must be positive, got {scale_bottom} and {scale_top}")
    path_list = as_path_list(paths, "paths", "tapered_polygon_prism")
    if not path_list:
        raise Bosl2ValueError("tapered_polygon_prism(): needs at least one outline")

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        t = lv.min(lv.max(z / height, 0), 1)
        scale = scale_bottom + (scale_top - scale_bottom) * t
        profile = None
        for outline in path_list:
            d = _polygon_sdf_xy(x / scale, y / scale, outline) * scale
            profile = d if profile is None else lv.min(profile, d)
        assert profile is not None, "the path list was checked non-empty above"
        return lv.max(profile, lv.max(z - height, -z))

    widest = max(scale_bottom, scale_top)
    outline_points = np.vstack([np.asarray(outline, dtype=float) for outline in path_list])
    corners = outline_points * widest
    prism = PyShape(
        sdf_fn,
        [float(corners[:, 0].min()), float(corners[:, 1].min()), 0.0],
        [float(corners[:, 0].max()), float(corners[:, 1].max()), height],
        res,
    )
    # As `polygon_prism`, with each end's outline at its own scale: the taper is linear, so every
    # cross-section lies in the hull of the two end outlines. The box above is read off the wider
    # end alone, which is the box this hull implies.
    return _claiming(
        prism,
        [[float(p[0]) * scale_bottom, float(p[1]) * scale_bottom, 0.0] for p in outline_points]
        + [[float(p[0]) * scale_top, float(p[1]) * scale_top, height] for p in outline_points],
    )


def spiral_sweep(
    profile: "Path2D",
    height: float,
    radius: float,
    turns: float = 1.0,
    center: bool = True,
    res: int = 10,
) -> PyShape:
    """Sweep a 2-D profile along a helix, as a libfive SDF -- a screw thread or a coil.

    The profile is read in the same frame the meshed `spiral_sweep()` uses: X is the offset
    outward from the helix radius, Y is height. A point at radius `r`, angle `theta` and height
    `z` lies on turn `k` of the helix when the profile contains
    ``(r - radius, z - z0 - pitch * (theta / 2pi + k))``, so the solid is the union of that test
    over every turn the coil has -- which is a plain `min()` over a handful of shifted copies of
    the profile's own 2-D field.

    Two things follow from that and are worth knowing:

    * The **zero set is exact** -- a point is on the surface exactly when the profile says so --
      but the *value* is the profile's 2-D distance, not the true 3-D distance to a helical
      surface, which is shorter as the sweep curves. That is the same trade the rest of this
      module documents.
    * `atan2` has a branch cut at ±pi, and a field built on one turn alone would tear along it.
      Sweeping one extra turn at each end covers the seam, so the neighbours agree across it.

    The ends are cut on flat z-planes rather than on the profile's own plane, which the meshed
    sweep uses. For a thread that makes no difference -- it is intersected with its rod either way
    -- but a bare coil's ends are square here.

    Args:
        profile: The cross-section as a `Path2D`: X outward from the helix, Y up (SPEC C-7a).
        height: Overall height of the coil.
        radius: Helix radius.
        turns: Number of revolutions. Negative sweeps the other way (a left-hand thread).
        center: Centre the coil on the origin, as the meshed sweep does by default.
        res: libfive meshing resolution passed to frep(). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The swept coil.

    Raises:
        ValueError: If the profile has fewer than 3 points, or turns or height is zero.

    """
    points = np.asarray(as_path_list(profile, "profile", "spiral_sweep")[0], dtype=float)
    if len(points) < 3:
        raise Bosl2ValueError(f"spiral_sweep(): the profile needs at least 3 points, got {len(points)}")
    if turns == 0:
        raise Bosl2ValueError("spiral_sweep(): turns must not be zero")
    if height == 0:
        raise Bosl2ValueError("spiral_sweep(): height must not be zero")

    outline = [[float(x), float(y)] for x, y in points]
    pitch = height / turns
    bottom = -height / 2 if center else 0.0
    # One extra turn each side so the atan2 seam is always covered by a neighbour.
    first = int(math.floor(min(0.0, turns))) - 1
    last = int(math.ceil(max(0.0, turns))) + 1

    first_turn, last_turn = min(0.0, turns), max(0.0, turns)
    scale = abs(pitch)  # turns -> millimetres, so the parameter clip is in the field's own units

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        u = _lv_hypot(x, y) - radius
        angle = lv.atan2(y, x) / (2 * math.pi)
        swept = None
        for k in range(first, last + 1):
            t_turn = angle + k
            v = z - (bottom + pitch * t_turn)
            d = _polygon_sdf_xy(u, v, outline)
            # Clip each turn to the sweep's own parameter range rather than to a z slab. A slab
            # would cut the profile's end faces off flat, which is not where the sweep ends: the
            # first and last cross-sections are the profile itself, standing on the helix.
            d = lv.max(d, (first_turn - t_turn) * scale)
            d = lv.max(d, (t_turn - last_turn) * scale)
            swept = d if swept is None else lv.min(swept, d)
        assert swept is not None, "the turn range always has at least one entry"
        return swept

    # The solid is a ring: its box reaches the profile's outermost point, at every angle.
    outer = radius + float(points[:, 0].max())
    ends = [bottom + pitch * first_turn, bottom + pitch * last_turn]
    low = min(ends) + float(points[:, 1].min())
    high = max(ends) + float(points[:, 1].max())
    return PyShape(sdf_fn, [-outer, -outer, low], [outer, outer, high], res)


def convex_polyhedron(points: "Path3D", res: int = 10) -> PyShape:
    """Return the convex hull of `points` as a libfive SDF.

    The max of the hull faces' signed half-space distances -- the 3-D analogue of
    polygon_extrude()'s half-plane form, with the same documented value tradeoff (exact
    perpendicular distance at faces, sign-correct underestimate out past edges/vertices).
    Covers the dice-style solids (tetrahedron, dodecahedron, icosahedron, trapezohedron, ...)
    that shapes3d.py builds, without needing BOSL2's polyhedra.scad or a mesh hull().

    Face planes come from a brute-force hull: every non-degenerate point triple whose plane has
    all points on one side is a supporting plane (deduplicated). That's O(n^4) in the point
    count -- entirely fine for the tens-of-vertices solids this is for, and it happens once in
    Python at construction time, not per SDF evaluation.

    Args:
        points: The points to hull. They must describe a convex solid.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    coords = np.asarray(require_path(points, "points", "convex_polyhedron", Path3D), dtype=float)
    pts = [[float(v) for v in p] for p in coords]
    n = len(pts)
    if not (n >= 4):
        raise Bosl2ValueError(f"convex_polyhedron() needs at least 4 points, got {n}")
    planes = _hull_planes(pts)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        d = None
        for nx, ny, nz, off in planes:
            e = nx * x + ny * y + nz * z - off
            d = e if d is None else lv.max(d, e)
        return d

    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    return PyShape(sdf_fn, mn, mx, res)


def wedge(
    size: Sequence[float] | None = None,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float] | None" = None,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a 3-D triangular wedge with the hypotenuse in the X+Z+ quadrant, as a libfive SDF.

    Args:
        size:   [width, thickness, height]
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on FRONT+LEFT+BOTTOM (SPEC B2-3).
        anchor: anchor point (default FRONT+LEFT+BOTTOM, matching pybosl2.shapes3d.wedge())
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: libfive meshing resolution passed to frep() (default 10). Omitted, the ambient ``use_defaults(res=...)``
            value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=FRONT + LEFT + BOTTOM)
    if size is None:
        size = [1, 1, 1]
    if anchor is None:
        anchor = FRONT + LEFT + BOTTOM
    bx, by, bz = size[0] / 2, size[1] / 2, size[2] / 2
    # The triangular cross-section (right angle at Y-,Z-, hypotenuse from (Y+,Z-) to (Y-,Z+))
    # lies in the (Y, Z) plane; X is the uniform extrusion axis -- verified directly against
    # pybosl2.shapes3d.wedge()'s vertex list (every vertex has a fixed X, so the triangle's
    # actual shape only varies over Y/Z).
    nlen = math.hypot(by, bz)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        box = lv.max(lv.max(lv.abs(x) - bx, lv.abs(y) - by), lv.abs(z) - bz)
        diag = (bz * y + by * z) / nlen
        return lv.max(box, diag)

    shape = PyShape(sdf_fn, [-bx, -by, -bz], [bx, by, bz], res)
    pts = [
        [bx, by, -bz],
        [bx, -by, -bz],
        [bx, -by, bz],
        [-bx, by, -bz],
        [-bx, -by, -bz],
        [-bx, -by, bz],
    ]
    offset = _anchor_offset_hull3(pts, anchor)
    return _place(shape, offset, spin, orient)


def sphere(
    radius: float | None = None,
    diameter: float | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a sphere, as a libfive SDF (`length(p) - r`).

    Args:
        radius: Sphere radius (mutually exclusive with *diameter*).
        diameter: Sphere diameter.
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    Examples:
        .. pythonscad-example::

            import pybosl2.sdf.shapes3d as sdf_s3d
            shape = sdf_s3d.sphere(radius=10)
            shape.show()

    """
    rad = _radius(radius=radius, diameter=diameter, dflt=1)
    sdf_fn = lambda x, y, z: lv.sqrt(x * x + y * y + z * z) - rad  # noqa: E731
    shape = PyShape(sdf_fn, [-rad, -rad, -rad], [rad, rad, rad], res)
    shape = _symmetric(shape, (0.0, 0.0, 0.0))
    offset = _anchor_offset_sphere(rad, anchor)
    return _place(shape, offset, spin, orient)


def spheroid(
    radius: float | None = None,
    diameter: float | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return an approximate sphere as a libfive SDF.

    This pure-libfive port just builds a plain sphere() (matching pybosl2.shapes3d.spheroid()'s
    own choice to ignore style/dual for its pure-Python port).

    Args:
        radius: radius of the spheroid.
        diameter: diameter of the spheroid.
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    return sphere(radius=radius, diameter=diameter, anchor=anchor, spin=spin, orient=orient, res=res)


def torus(
    major_radius: float | None = None,
    minor_radius: float | None = None,
    major_diameter: float | None = None,
    minor_diameter: float | None = None,
    outer_radius: float | None = None,
    inner_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_diameter: float | None = None,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a torus (donut) shape, as a libfive SDF.

    The SDF is `length(vec2(length(p.xy)-major_radius, p.z)) - minor_radius`.

    Note: BOSL2's outer-radius parameter is named `or`, which collides with the Python
    keyword `or`; it is exposed here as `outer_radius` instead. See pybosl2.shapes3d.torus() for
    the full parameter set this mirrors.

    Args:
        major_radius: Distance from the origin to the tube centre.
        minor_radius: Tube radius.
        major_diameter: Overrides *major_radius*.
        minor_diameter: Overrides *minor_radius*.
        outer_radius: outer radius of the torus (BOSL2 `or`) (use with inner_radius or inner_diameter)
        inner_radius: inside radius of the torus (use with outer_radius or outer_diameter)
        outer_diameter: outer diameter of the torus (use with inner_radius or inner_diameter)
        inner_diameter: inside diameter of the torus (use with outer_radius or outer_diameter)
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    Examples:
        .. pythonscad-example::

            import pybosl2.sdf.shapes3d as sdf_s3d
            shape = sdf_s3d.torus(major_radius=15, minor_radius=5)
            shape.show()

    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=BOTTOM)
    _or = _pick_radius(radius=outer_radius, diameter=outer_diameter, dflt=None)
    _ir = _pick_radius(radius=inner_radius, diameter=inner_diameter, dflt=None)
    _r_maj = _pick_radius(radius=major_radius, diameter=major_diameter, dflt=None)
    _r_min = _pick_radius(radius=minor_radius, diameter=minor_diameter, dflt=None)
    if _r_maj is not None:
        maj = _r_maj
    elif _ir is not None and _or is not None:
        maj = (_or + _ir) / 2
    elif _ir is not None and _r_min is not None:
        maj = _ir + _r_min
    elif _or is not None and _r_min is not None:
        maj = _or - _r_min
    else:
        raise Bosl2ValueError(
            "torus(): needs enough radii to fix the major radius -- give major_radius/major_diameter, "
            "or any two of inner_radius/inner_diameter, outer_radius/outer_diameter and "
            "minor_radius/minor_diameter."
        )
    if _r_min is not None:
        minr = _r_min
    elif _ir is not None:
        minr = maj - _ir
    elif _or is not None:
        minr = _or - maj
    else:
        raise Bosl2ValueError(
            "torus(): needs enough radii to fix the minor radius -- give minor_radius/minor_diameter, "
            "inner_radius/inner_diameter or outer_radius/outer_diameter alongside the major radius."
        )

    sdf_fn = lambda x, y, z: _lv_hypot(_lv_hypot(x, y) - maj, z) - minr  # noqa: E731
    outer = maj + minr
    shape = PyShape(sdf_fn, [-outer, -outer, -minr], [outer, outer, minr], res)
    shape = _symmetric(shape, (0.0, 0.0, 1.0))
    offset = _anchor_offset_cyl(outer, outer, minr * 2, anchor)
    return _place(shape, offset, spin, orient)


# ---------------------------------------------------------------------------
# Section: Cylinders
# ---------------------------------------------------------------------------


def _wall_line_sdf(
    rxy: LVTree,
    z: LVTree,
    radius1: float,
    radius2: float,
    hb: float,
) -> LVTree:
    """Return the signed distance to the infinite line for the slanted wall of a cylinder/cone.

    Goes through `(radius1, -hb)` and `(radius2, hb)` in the `(rxy, z)` half-plane -- exact for
    the wall itself; intersecting (max()) with the top/bottom slabs (see _cylinder_sdf()) caps it
    off, with the same corner-region approximation already documented for cuboid()'s per-axis
    composition.

    **This took two per-end insets until T130, and they were a defect dressed as a rule.** T42
    read this library's own CSG profile, found a treated rim's endpoints sitting on the vertical
    line through the nominal radius, and recorded that as BOSL2's: "a chamfered cone's wall is not
    the line through its two nominal corners". It is exactly that line. BOSL2 runs the cut from
    the corner *along* the wall, so on an 8-to-4 cone with a 2mm chamfer its far endpoint is at
    `(7.60777, -8.03884)`, which satisfies `r = 8 - 4 (z + 10) / 20` to the last digit. The insets
    tilted this line to pass through points the rim had vacated, and both backends were then made
    to agree on the tilted cone. A plain cylinder's wall is vertical and an axial inset cannot
    move it, which is why every straight-walled test passed either way (SPEC PAR-5, B2-1).

    Args:
        rxy: The radial coordinate.
        z: The axial coordinate.
        radius1: Radius at the negative end.
        radius2: Radius at the positive end.
        hb: Half the length.

    Returns:
        The signed distance to the wall line.

    """
    dr, dz = radius2 - radius1, 2 * hb
    nlen = math.hypot(dr, dz)
    return ((rxy - radius1) * dz - (z + hb) * dr) / nlen


def _cylinder_sdf(
    x: LVTree, y: LVTree, z: LVTree, h: float, radius1: float, radius2: float, shift: "Sequence[float] | None" = None
) -> LVTree:
    hb = h / 2
    if shift and (shift[0] or shift[1]):
        # Oblique cone (BOSL2 cyl(shift=)): `shift` is the offset of the top section's centre
        # *relative to the bottom's*, and the shear is taken about the mid-plane -- the bottom
        # slides by -shift/2 and the top by +shift/2, which is what the CSG backend's shear
        # matrix (`x' = x + shift_x * z / length`, on a cylinder spanning z = -h/2..h/2) does.
        # Measuring t from the bottom face instead put the whole solid half a shift off from the
        # CSG one for the same call: the relative offset was right and the placement was not
        # (SPEC PAR-5). Same interpolate-per-height construction, and the same
        # not-quite-Euclidean-but-zero-set-correct caveat, as prismoid().
        t = z / h
        x = x - shift[0] * t
        y = y - shift[1] * t
    rxy = _lv_hypot(x, y)
    wall = _wall_line_sdf(rxy, z, radius1, radius2, hb)
    slab = lv.abs(z) - hb
    return lv.max(wall, slab)


#: A chamfer as the caller stated it, not as geometry: ``(amount, angle, from_end)``. It stays
#: unresolved until the wall angle is known, which is why it is a type rather than a pair of legs.
ChamferSpec: TypeAlias = "tuple[float, float | None, bool]"

#: One rim's amount: a rounding radius, or a chamfer's unresolved spec.
RimAmount: TypeAlias = "float | ChamferSpec"


def chamfer_spec(amount: float, angle: float | None, from_end: bool) -> ChamferSpec:
    """Carry a chamfer's three stated values to where the taper is known.

    This used to resolve them here, into the ``(dx, dy)`` of a cut from ``(r - dx, hb)`` to
    ``(r, hb - dy)``. Both of those points are on the vertical line through the *nominal* radius,
    and only the first of them belongs there: BOSL2 runs the cut from the corner **along the
    wall**, so on a taper the far end is somewhere else entirely. Resolving the legs before the
    radii are in hand is what made that impossible to express, so the three values travel intact
    and :func:`pybosl2._helpers.rim_chamfer_legs` turns them into geometry once the wall angle is
    known -- the same function the CSG profile calls, so there is one definition of the rule.

    Args:
        amount: The chamfer size.
        angle: The chamfer angle in degrees, or ``None`` for BOSL2's taper-aware default.
        from_end: Measure the size along the side face rather than inward from the edge.

    Returns:
        The ``(amount, angle, from_end)`` triple, unresolved.

    """
    return amount, angle, from_end


def _rim_size(amount: "RimAmount") -> float:
    """Return how far a rim amount cuts, whether it is a radius or a chamfer spec.

    Args:
        amount: A rounding radius, or the triple :func:`chamfer_spec` returns.

    Returns:
        The chamfer size or the rounding radius. Zero means the rim is untreated.

    """
    return amount[0] if isinstance(amount, tuple) else amount


#: An overall/bottom/top triple as BOSL2 states one: `(chamfer, chamfer1, chamfer2)`. Passing the
#: three as a tuple rather than nine loose arguments is what keeps `cyl` and `_cyl_axis` from
#: transcribing the same twelve names twice (SPEC B-3).
_Triple = tuple[Any, Any, Any]


def _per_end(triple: _Triple, dflt: Any = 0) -> "tuple[Any, Any]":
    """Split an overall/bottom/top triple into the bottom and top values.

    The specific one wins, then the general one, then *dflt* -- the rule every one of these
    triples follows, written once.

    Args:
        triple: ``(overall, bottom, top)`` as passed.
        dflt: What to use when neither was given.

    Returns:
        The ``(bottom, top)`` pair.

    """
    overall, first, second = triple
    fallback = overall if overall is not None else dflt
    return (
        first if first is not None else fallback,
        second if second is not None else fallback,
    )


def _rim_amounts(
    rounding: _Triple,
    chamfer: _Triple,
    chamfer_angle: _Triple,
    from_end: _Triple,
) -> "tuple[EdgeMode, RimAmount, RimAmount]":
    """Resolve the rim triples into a mode and one amount per end.

    Rounding and chamfer are mutually exclusive (SPEC G-7), and a chamfer's amount comes back as
    the unresolved triple :func:`chamfer_spec` carries, which is what lets `chamfer_angle=` and
    `from_end=` cross.

    Args:
        rounding: The rounding radius triple.
        chamfer: The chamfer size triple.
        chamfer_angle: The chamfer angle triple, in degrees.
        from_end: The from-end triple.

    Returns:
        The mode and the two amounts, each a rounding radius or a chamfer spec triple.

    Raises:
        Bosl2ValueError: if a rounding and a chamfer are both asked for.

    """
    r1v, r2v = _per_end(rounding)
    c1v, c2v = _per_end(chamfer)
    if (r1v or r2v) and (c1v or c2v):
        raise Bosl2ValueError("Cannot specify nonzero value for both chamfer and rounding")
    if c1v or c2v:
        a1, a2 = _per_end(chamfer_angle, None)
        e1, e2 = _per_end(from_end, False)
        return EdgeMode.CHAMFER, chamfer_spec(c1v, a1, e1), chamfer_spec(c2v, a2, e2)
    return EdgeMode.ROUND, r1v, r2v


def _with_extra(
    sdf_fn: "Callable[[LVTree, LVTree, LVTree], LVTree]",
    axis: int,
    length: float,
    radius1: float,
    radius2: float,
    extra: _Triple,
    mn: list[float],
    mx: list[float],
) -> "tuple[Callable[[LVTree, LVTree, LVTree], LVTree], list[float], list[float]]":
    """Return *sdf_fn* with a plain stub of each end's radius added past that end.

    BOSL2's `extra=` grows the solid past its ends without changing its length or its anchoring,
    so a difference() cuts cleanly through instead of leaving a skin. The CSG backend unions a
    straight cylinder on; so does this, which is why the two agree exactly rather than nearly.

    Args:
        sdf_fn: The cylinder's own field.
        axis: 0, 1 or 2 -- the coordinate the cylinder runs along.
        length: Length of the cylinder.
        radius1: Radius at the negative end.
        radius2: Radius at the positive end.
        extra: The extra-length triple.
        mn: The box's low corner, widened here to hold the stubs.
        mx: The box's high corner.

    Returns:
        The field with the stubs unioned on, and the widened box.

    """
    extra1, extra2 = (float(v) for v in _per_end(extra, 0.0))
    if extra1 <= 0 and extra2 <= 0:
        return sdf_fn, mn, mx
    mn, mx = list(mn), list(mx)
    mn[axis] -= max(0.0, extra1)
    mx[axis] += max(0.0, extra2)

    def with_extra(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        coords = [x, y, z]
        axial = coords[axis]
        others = [coords[i] for i in range(3) if i != axis]
        radial = _lv_hypot(others[0], others[1])
        field = sdf_fn(x, y, z)
        for sign, radius, amount in ((-1.0, radius1, extra1), (1.0, radius2, extra2)):
            if amount <= 0:
                continue
            near, far = sign * length / 2.0, sign * (length / 2.0 + amount)
            stub = lv.max(radial - radius, lv.abs(axial - (near + far) / 2.0) - amount / 2.0)
            field = lv.min(field, stub)
        return field

    return with_extra, mn, mx


def _clip_fillet(u: LVTree, w: LVTree, a: float, clip: float) -> LVTree:
    """Return the wedge a clipped rounding keeps that a full one cuts away.

    BOSL2 clips a rim's fillet at an angle so the overhang stays printable: the arc runs from the
    wall down to *clip* degrees and then goes **straight** to the end face, instead of curving all
    the way round. That leaves a concave vertex where the arc meets the flat, so the region is not
    convex and cannot be one expression -- it is the full fillet *unioned* with the wedge between
    the chord and the end face, which is the box below.

    Everything closed on this backend before now was an intersection of convex pieces. This is the
    first that is not, which is why it was the last of the parity gaps to look different in kind.

    Args:
        u: The radial coordinate relative to the rim, negative inside.
        w: The axial coordinate relative to the end face, negative inside.
        a: The rounding radius.
        clip: The clip angle in degrees.

    Returns:
        The distance to the wedge.

    """
    inset = a * (1.0 - math.cos(math.radians(clip)))
    depth = a * (1.0 - math.sin(math.radians(clip)))
    return lv.max(u + inset, lv.max(w, -w - depth))


def _rounded_rim_sdf(
    wall: LVTree, radial: LVTree, end: LVTree, centre: float, a: float, band: float, clip: float
) -> LVTree:
    """Return the distance to one *rounded* rim, in the two frames a tapered wall needs.

    The two frames are the whole of this. ``end`` is the end face, negative inside, and ``wall``
    is the *perpendicular* distance to the slanted wall. A rim's **treatment** is stated against
    that end's nominal radius, while the **body** it treats is bounded by the wall, and those
    coincide only when ``radius1 == radius2``. One expression used to do both jobs, so on a taper
    it clamped the whole half to that end's radius and a cone lost its flare -- the bottom half
    cut to `radius1`, the top to `radius2` (T126).

    **The nominal frame was the wrong frame, and `cyl_profile` was the wrong authority for it.**
    T126 read the centre off this library's CSG profile -- ``(r_ref - a, +-(hb - a))``, which on
    an 8-to-4 cone of height 20 with a 2mm rounding is ``(6, -8)``, only 1.568929 from the wall --
    and wrote down that BOSL2's fillet merely *meets* the wall. BOSL2 fits it with
    ``arc(r=, corner=[inner, corner, far end])``, which is tangent to both legs, so its centre is
    the corner's **incentre**: ``(5.560392, -8)`` on that same cone, 0.439608 from where this
    backend and the CSG profile both put it. The caller passes that
    centre in now, computed by :func:`pybosl2._helpers.rim_fillet_centre`, and it reduces to
    ``r_ref - a`` exactly when the wall is vertical -- which is why every straight-walled case
    this file has ever checked is unchanged (T130).

    What that frame cannot carry is how far the solid reaches *between* the rims, so the rounded
    rectangle is unioned with the body, which stops ``a`` short of the end face where the fillet
    takes over. That last ``a`` is the fillet's own **axial band**, and it is why the wall can
    stop being applied globally: BOSL2's profile ends its wall *segment* at the tangent point and
    lets the arc take over, and near that point the arc is vertical, so on a cone that widens away
    from this end an infinite wall line falls inside the arc and shaves it -- 0.51 on an 8-to-20
    cone with a 3mm rounding, 0.88 on 4-to-20 (T127).

    **That band is ``a`` only when the wall is vertical.** The fillet gives way to the wall at its
    tangent point, which sits ``a (1 + sin vang)`` above the end face -- 1.4565 rather than 3 on an
    8-to-20 cone with a 3mm rounding, because the centre slides down the lean. Using ``a`` there
    told the field the fillet owned the first 3mm, so the 1.54mm above the tangent point was
    governed by neither the fillet nor the wall and read **+0.125 at a point 0.077 inside the
    wall** (T130). The caller measures it and passes it in.

    ``min(wall, -qb)`` is the wall relaxed inside that band and nowhere else: as a distance it is
    the union of "inside the wall" and "within the band of the end face". **Dropping the wall term
    instead also fixes the arc and passes every test**, because it changes no zero set -- and
    measured over a 441-point grid it makes the field underestimate depth *inside* a plain
    rounded cylinder by up to the rounding radius, for a shape that had nothing wrong with it.
    Written this way, that same grid reports no change at all on any untapered cylinder.

    Args:
        wall: Perpendicular distance to the wall line, negative inside.
        radial: The radial coordinate.
        end: Distance past this end face, negative inside.
        centre: Radial coordinate of the fillet centre, tangent to both the end face and the wall.
        a: The rounding radius; zero leaves the rim untreated.
        band: How far the fillet reaches up the axis before the wall takes over.
        clip: The angle to clip the fillet at, 90 for none.

    Returns:
        The distance to this rim's treated corner.

    """
    qu, qv = radial - centre, end + a
    qb = end + band
    rounded = lv.min(lv.max(qu, qv), 0) + _lv_hypot(lv.max(qu, 0), lv.max(qv, 0)) - a
    base = lv.max(lv.min(rounded, lv.max(wall, qb)), lv.min(wall, -qb))
    if clip < 90.0 and a:
        # The clip wedge is stated against the fillet's own widest reach, `centre + a`, which is
        # the nominal radius only on a straight wall -- the same correction as the centre itself.
        base = lv.min(base, _clip_fillet(radial - centre - a, end, a, clip))
    return base


def _chamfered_rim_sdf(
    wall: LVTree, radial: LVTree, end: LVTree, r_ref: float, legs: tuple[float, float, float]
) -> LVTree:
    """Return the distance to one *chamfered* rim: the half-plane through the cut's two endpoints.

    The cut runs from ``(-dx, 0)`` -- inward along the end face from the corner -- to the point
    ``(wr, -wz)``, which is **on the cone wall**. The line through those two has normal
    ``(wz, wr + dx)``, and offsetting so the first point reads zero gives the signed distance
    below. When ``wr == 0`` it collapses to ``(qu * dy + qv * dx + dx * dy) / hypot(dx, dy)``, the
    form this was written as, and with ``dx == dy`` to ``(qu + qv + c) / sqrt(2)``, the 45-degree
    form it started as -- so a straight wall is unchanged at every angle.

    **``wr == 0`` is exactly the assumption that was wrong.** It says the cut's far end sits on
    the vertical line through this end's nominal radius, which is where `cyl_profile` put it and
    therefore where T42 and T126 matched it; BOSL2 runs the cut from the corner *along the wall*,
    so on an 8-to-4 cone with a 2mm chamfer the far end belongs 0.39mm inside that line, and at 60
    degrees 1.03mm. Measuring the cut from the *wall distance* was tried for T126 and rightly
    rejected -- that moves the whole plane; what moves is one of its two endpoints (T130).

    Args:
        wall: Perpendicular distance to the wall line, negative inside.
        radial: The radial coordinate.
        r_ref: This end's nominal radius.
        end: Distance past this end face, negative inside.
        legs: The ``(radial, wall_radial, wall_axial)`` triple
            :func:`pybosl2._helpers.rim_chamfer_legs` returns for this end.

    Returns:
        The distance to this rim's treated corner.

    """
    dx, wr, wz = legs[0], legs[1], abs(legs[2])
    norm = math.hypot(wz, wr + dx) or 1.0
    cut = ((radial - r_ref) * wz + end * (wr + dx) + dx * wz) / norm
    return lv.max(lv.max(wall, end), cut)


def _treated_maxr(
    length: float, radius1: float, radius2: float, amt1: "RimAmount", amt2: "RimAmount", mode: EdgeMode
) -> float:
    """The widest radius a cylinder with treated rims actually reaches.

    ``max(radius1, radius2)`` is the answer only while the rim treatment keeps a point on the
    nominal radius, which is what the superseded fillet rule did and BOSL2's does not: the fillet
    is tangent to the wall, so on a tapered cone its widest point is inside the nominal radius.
    See :func:`pybosl2._helpers.rim_widest_radius` for the figures and for how T130 came to leave
    this 1.032 too wide.

    Args:
        length: Length along the axis.
        radius1: Radius at the bottom end.
        radius2: Radius at the top end.
        amt1: The bottom rim's amount, as :func:`_rim_amounts` returns it.
        amt2: The top rim's amount.
        mode: Whether the rims are rounded or chamfered.

    Returns:
        The largest radial coordinate the solid reaches.

    """
    vang = rim_wall_angle(radius1, radius2, length)
    widest = 0.0
    for amt, top in ((amt1, False), (amt2, True)):
        size = _rim_size(amt)
        legs = None
        if size and mode == EdgeMode.CHAMFER:
            spec = amt if isinstance(amt, tuple) else (size, None, False)
            legs = rim_chamfer_legs(spec[0], spec[1], spec[2], vang, top=top)
        widest = max(widest, rim_widest_radius(radius1, radius2, length, size, top=top, chamfer=legs))
    return widest


def _cyl_edge_sdf(
    axial: LVTree,
    radial: LVTree,
    h: float,
    radius1: float,
    radius2: float,
    amt1: "RimAmount",
    amt2: "RimAmount",
    mode: EdgeMode,
    clip: float = 90.0,
) -> LVTree:
    """Return _cylinder_sdf() plus independent rounding/chamfer treatment of the bottom and top rims.

    Uses the same per-candidate-quadrant masking technique as pybosl2.shapes3d.cuboid() (but
    only 2 candidates -- top/bottom -- since the radial coordinate has no sign ambiguity to
    select between, unlike a rectangle's 4 corners).

    Each candidate carries the wall itself -- see :func:`_rounded_rim_sdf` and
    :func:`_chamfered_rim_sdf`, which is where the reasoning about the two frames lives -- so
    there is no global `max(wall, rim)` here to clip a fillet the profile puts legitimately
    outside the wall line.

    Both treatments are stated against the **wall**, which is why the taper reaches this far in
    rather than being resolved by the caller: a fillet's centre and a chamfer's far endpoint both
    depend on how the wall leans, and `radius1`, `radius2` and `h` are first all in scope here.
    """
    hb = h / 2
    vang = rim_wall_angle(radius1, radius2, h)
    # A bare float is `tube`'s spelling of a chamfer -- the default angle, not from the end -- so
    # it resolves through the same rule rather than keeping the straight-wall shortcut, which is
    # what let a *tapered* tube's chamfer stay where `cyl`'s had just stopped being.
    specs = tuple(a if isinstance(a, tuple) else (a, None, False) for a in (amt1, amt2))
    legs = tuple(
        rim_chamfer_legs(spec[0], spec[1], spec[2], vang, top=top) if mode == EdgeMode.CHAMFER else None
        for spec, top in ((specs[0], False), (specs[1], True))
    )
    wall = _wall_line_sdf(radial, axial, radius1, radius2, hb)
    end = lv.abs(axial) - hb
    candidates = []
    for sz, r_ref, a, leg, top in ((-1, radius1, amt1, legs[0], False), (1, radius2, amt2, legs[1], True)):
        if mode == EdgeMode.ROUND:
            assert not isinstance(a, tuple), "a rounding has one radius, not a chamfer spec"
            centre = rim_fillet_centre(radius1, radius2, h, a, top=top)[0]
            lean = math.sin(math.radians(-vang if top else vang))
            base = _rounded_rim_sdf(wall, radial, end, centre, a, a * (1.0 + lean), clip)
        else:
            assert mode == EdgeMode.CHAMFER, "only rounded and chamfered rims reach this builder"
            assert leg is not None, "a chamfered rim resolves its legs above"
            base = _chamfered_rim_sdf(wall, radial, end, r_ref, leg)
        candidates.append(base + _PENALTY * lv.max(0, -sz * axial))
    return lv.min(candidates[0], candidates[1])


def cylinder(
    height: float | None = None,
    radius1: float | None = None,
    radius2: float | None = None,
    center: bool | None = None,
    length: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    diameter1: float | None = None,
    diameter2: float | None = None,
    chamfer: float | None = None,
    chamfer1: float | None = None,
    chamfer2: float | None = None,
    rounding: float | None = None,
    rounding1: float | None = None,
    rounding2: float | None = None,
    chamfer_angle: float | None = None,
    chamfer_angle1: float | None = None,
    chamfer_angle2: float | None = None,
    from_end: bool = False,
    from_end1: bool | None = None,
    from_end2: bool | None = None,
    extra: float = 0.0,
    extra1: float | None = None,
    extra2: float | None = None,
    teardrop: float | bool = False,
    clip_angle: float = 90.0,
    shift: Sequence[float] | None = None,
    texture: "str | TextureType | TextureData | None" = None,
    tex_size: "float | Sequence[float] | None" = None,
    tex_reps: "int | Sequence[int] | None" = None,
    tex_depth: float = 1.0,
    tex_inset: float | bool = False,
    anchor: "Anchor | Sequence[float] | None" = None,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a cylinder or cone as a libfive SDF -- OpenSCAD's spelling of :func:`cyl`.

    This is an alias, exactly as it is on the CSG backend, where `cylinder()` forwards every
    argument to `cyl()` and adds nothing. It had its own field here until T40, which is why it
    silently lacked the rim treatments `cyl` has built all along: `cylinder(rounding=1)` came back
    "the sdf backend cannot do this" while `cyl(rounding=1)` built it. A second implementation of
    one shape is a second place for the two backends to drift (SPEC PAR-4, B-3).

    Args:
        height: length of the cylinder along its axis (default 1)
        radius1: radius of the negative end of the cylinder.
        radius2: radius of the positive end of the cylinder.
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        length: length of the cylinder along its axis (default 1)
        radius: radius of the cylinder (default 1)
        diameter: diameter of the cylinder.
        diameter1: diameter of the negative end of the cylinder.
        diameter2: diameter of the positive end of the cylinder.
        chamfer: Chamfer size on the end rims (overall/negative/positive)
        chamfer1: Chamfer size on the end rims (overall/negative/positive)
        chamfer2: Chamfer size on the end rims (overall/negative/positive)
        rounding: Rounding radius on the end rims (overall/negative/positive)
        rounding1: Rounding radius on the end rims (overall/negative/positive)
        rounding2: Rounding radius on the end rims (overall/negative/positive)
        chamfer_angle: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle1: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle2: Chamfer angle in degrees (overall/negative/positive), default 45.
        from_end: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end1: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end2: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        extra: Extra length past the end (overall/negative/positive), so a difference cuts clean
            through. It changes neither the length nor the anchoring.
        extra1: Extra length past the end (overall/negative/positive).
        extra2: Extra length past the end (overall/negative/positive).
        teardrop: Clip the rim's rounding flat so it prints without support -- True for the
            default 45 degrees, or the angle itself.
        clip_angle: The angle to clip the rim's rounding at, 90 for none. The tighter of this and
            *teardrop* wins.
        shift: [X,Y] offset of the top section's centre, making an oblique cone.
        texture: A texture name, a height field, or a VNF tile, displacing the side.
        tex_size: Size of one tile as ``[around, along]`` in millimetres, or one number for both.
        tex_reps: Repeat counts as ``[around, along]``, or one number for both.
        tex_depth: How far the texture displaces the surface. Negative sinks it in.
        tex_inset: How far the surface is sunk before the texture is added, so the valleys sit
            flush rather than proud. ``True`` means one full *tex_depth*.
        anchor: anchor point (default BOTTOM if center=False, otherwise CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    """
    return cyl(
        height=height,
        radius=radius,
        center=center,
        length=length,
        radius1=radius1,
        radius2=radius2,
        diameter=diameter,
        diameter1=diameter1,
        diameter2=diameter2,
        chamfer=chamfer,
        chamfer1=chamfer1,
        chamfer2=chamfer2,
        rounding=rounding,
        rounding1=rounding1,
        rounding2=rounding2,
        chamfer_angle=chamfer_angle,
        chamfer_angle1=chamfer_angle1,
        chamfer_angle2=chamfer_angle2,
        from_end=from_end,
        from_end1=from_end1,
        from_end2=from_end2,
        extra=extra,
        extra1=extra1,
        extra2=extra2,
        teardrop=teardrop,
        clip_angle=clip_angle,
        shift=shift,
        texture=texture,
        tex_size=tex_size,
        tex_reps=tex_reps,
        tex_depth=tex_depth,
        tex_inset=tex_inset,
        anchor=anchor,
        spin=spin,
        orient=orient,
        res=res,
    )


def _textured_cyl_sdf(
    length: float,
    rad1: float,
    rad2: float,
    tex: "str | TextureType | TextureData",
    tex_size: "float | Sequence[float] | None",
    tex_reps: "int | Sequence[int] | None",
    tex_depth: float,
    tex_inset: float | bool,
) -> "Callable[[LVTree, LVTree, LVTree], LVTree]":
    """Return the field of a textured cylinder, resolving the texture arguments as CSG does.

    The resolution is shared with the CSG backend down to the tile and the repeat counts
    (`pybosl2.textures`), so the same call describes the same surface on either backend and the two
    agree exactly at the sample points the mesh is built from (SPEC PAR-4, PAR-5).

    Args:
        length: Height of the cylinder.
        rad1: Radius at the bottom.
        rad2: Radius at the top.
        tex: The texture, by name or already built.
        tex_size: Size of one tile in millimetres.
        tex_reps: Repeat counts, instead of *tex_size*.
        tex_depth: How far the texture displaces the surface.
        tex_inset: How far the surface is sunk before the texture is added.

    Returns:
        The SDF closure.

    """
    from pybosl2.sdf.textures import textured_cyl_sdf
    from pybosl2.textures import _repeat_counts, default_tex_reps, height_field

    if tex_size is None and tex_reps is None:
        tex_reps = default_tex_reps(length, rad1, rad2)

    field = height_field(tex)
    around, along = _repeat_counts(length, max(rad1, rad2), tex_size, tex_reps)
    inset = float(tex_depth) if tex_inset is True else float(tex_inset)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        return textured_cyl_sdf(x, y, z, length, rad1, rad2, field, around, along, float(tex_depth), inset)

    return sdf_fn


def cyl(
    height: float | None = None,
    radius: float | None = None,
    center: bool | None = None,
    length: float | None = None,
    radius1: float | None = None,
    radius2: float | None = None,
    diameter: float | None = None,
    diameter1: float | None = None,
    diameter2: float | None = None,
    chamfer: float | None = None,
    chamfer1: float | None = None,
    chamfer2: float | None = None,
    rounding: float | None = None,
    rounding1: float | None = None,
    rounding2: float | None = None,
    chamfer_angle: float | None = None,
    chamfer_angle1: float | None = None,
    chamfer_angle2: float | None = None,
    from_end: bool = False,
    from_end1: bool | None = None,
    from_end2: bool | None = None,
    extra: float = 0.0,
    extra1: float | None = None,
    extra2: float | None = None,
    teardrop: float | bool = False,
    clip_angle: float = 90.0,
    shift: Sequence[float] | None = None,
    texture: "str | TextureType | TextureData | None" = None,
    tex_size: "float | Sequence[float] | None" = None,
    tex_reps: "int | Sequence[int] | None" = None,
    tex_depth: float = 1.0,
    tex_inset: float | bool = False,
    anchor: "Anchor | Sequence[float] | None" = None,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a cylinder/cone with optional rounding or chamfering of its end rims, as a libfive SDF.

    See pybosl2.shapes3d.cyl() for the full BOSL2-style version this mirrors (circum=/realign=
    aren't supported here; shift= is, for oblique cones, but not combined with rounding/chamfer,
    and neither is texture=).

    `rounding`/`chamfer` (and their `1`/`2` bottom/top variants) are mutually exclusive, same
    as pybosl2.shapes3d.cyl().

    Args:
        height: length of the cylinder along its axis (default 1)
        radius: radius of the cylinder (default 1)
        center: if given, overrides anchor (True -> CENTER, False -> BOTTOM)
        length: length of the cylinder along its axis (default 1)
        radius1: radius of the negative end of the cylinder.
        radius2: radius of the positive end of the cylinder.
        diameter: diameter of the cylinder.
        diameter1: diameter of the negative end of the cylinder.
        diameter2: diameter of the positive end of the cylinder.
        chamfer: chamfer size on the end rims (overall/negative/positive)
        chamfer1: chamfer size on the end rims (overall/negative/positive)
        chamfer2: chamfer size on the end rims (overall/negative/positive)
        rounding: rounding radius on the end rims (overall/negative/positive)
        rounding1: rounding radius on the end rims (overall/negative/positive)
        rounding2: rounding radius on the end rims (overall/negative/positive)
        chamfer_angle: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle1: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle2: Chamfer angle in degrees (overall/negative/positive), default 45.
        from_end: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end1: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end2: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        extra: Extra length past the end (overall/negative/positive), so a difference cuts clean
            through. It changes neither the length nor the anchoring.
        extra1: Extra length past the end (overall/negative/positive).
        extra2: Extra length past the end (overall/negative/positive).
        teardrop: Clip the rim's rounding flat so it prints without support -- True for the
            default 45 degrees, or the angle itself.
        clip_angle: The angle to clip the rim's rounding at, 90 for none. The tighter of this and
            *teardrop* wins.
        shift: X/Y offset for the positive end (shear) (default [0,0])
        texture: A texture name, a height field, or a VNF tile, displacing the side.
        tex_size: Size of one tile as ``[around, along]`` in millimetres, or one number for both.
        tex_reps: Repeat counts as ``[around, along]``, or one number for both.
        tex_depth: How far the texture displaces the surface. Negative sinks it in.
        tex_inset: How far the surface is sunk before the texture is added, so the valleys sit
            flush rather than proud. ``True`` means one full *tex_depth*.
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    Examples:
        .. pythonscad-example::

            import pybosl2.sdf.shapes3d as sdf_s3d
            shape = sdf_s3d.cyl(height=20, radius=8, rounding=2)
            shape.show()

    """
    length = length if length is not None else (height if height is not None else 1)
    rad1 = _radius(radius1=radius1, diameter1=diameter1, radius=radius, diameter=diameter, dflt=1)
    rad2 = _radius(radius2=radius2, diameter2=diameter2, radius=radius, diameter=diameter, dflt=1)
    use_anchor = anchor
    if use_anchor is None:
        use_anchor = CENTER if center is None or center else BOTTOM

    mode, amt1, amt2 = _rim_amounts(
        (rounding, rounding1, rounding2),
        (chamfer, chamfer1, chamfer2),
        (chamfer_angle, chamfer_angle1, chamfer_angle2),
        (from_end, from_end1, from_end2),
    )

    if texture is not None and texture != "none":
        sdf_fn = _textured_cyl_sdf(length, rad1, rad2, texture, tex_size, tex_reps, tex_depth, tex_inset)
    elif shift is not None and (shift[0] or shift[1]):
        if any(_rim_size(amt) for amt in (amt1, amt2)):
            raise Bosl2ValueError("shift= cannot be combined with rounding/chamfer")
        sdf_fn = lambda x, y, z: _cylinder_sdf(x, y, z, length, rad1, rad2, shift)  # noqa: E731
    else:
        clip = effective_clip(clip_angle, teardrop)
        sdf_fn = lambda x, y, z: _cyl_edge_sdf(z, _lv_hypot(x, y), length, rad1, rad2, amt1, amt2, mode, clip)  # noqa: E731
    maxr, mn, mx = _cyl_box(length, rad1, rad2, amt1, amt2, mode, shift, (texture, tex_depth, tex_inset))
    field, mn, mx = _with_extra(sdf_fn, 2, length, rad1, rad2, (extra, extra1, extra2), mn, mx)
    upright = not (shift and (shift[0] or shift[1])) and texture is None
    shape = _symmetric(PyShape(field, mn, mx, res), (0.0, 0.0, 1.0), upright)
    shape = _cyl_hull(shape, shift, maxr, mn[2], mx[2])
    offset = _anchor_offset_cyl(rad1, rad2, length, use_anchor)
    return _place(shape, offset, spin, orient)


def _cyl_box(
    length: float,
    rad1: float,
    rad2: float,
    amt1: "RimAmount",
    amt2: "RimAmount",
    mode: EdgeMode,
    shift: "Sequence[float] | None",
    texture_spec: "tuple[Any, float, bool | float]",
) -> "tuple[float, list[float], list[float]]":
    """The widest radius a cyl reaches, and the box that follows from it.

    Args:
        length: The cylinder's height along its own axis.
        rad1: Bottom radius.
        rad2: Top radius.
        amt1: Bottom rim treatment, resolved.
        amt2: Top rim treatment, resolved.
        mode: Whether the treatments are roundings or chamfers.
        shift: The top section's centre relative to the bottom's, or None.
        texture_spec: ``(texture, tex_depth, tex_inset)`` as the caller gave them.

    Returns:
        ``(maxr, mn, mx)`` -- the widest radius, and the box before `extra=` extends it.

    """
    texture, tex_depth, tex_inset = texture_spec
    maxr = _treated_maxr(length, rad1, rad2, amt1, amt2, mode)
    if texture is not None and texture != "none":
        # The texture pushes the surface out by at most `tex_depth` past the plain radius (and an
        # inset pulls it in first). A bound that ignored it would clip the peaks off.
        inset = float(tex_depth) if tex_inset is True else float(tex_inset)
        maxr += max(0.0, float(tex_depth) - inset)
    mn = [-maxr, -maxr, -length / 2]
    mx = [maxr, maxr, length / 2]
    if shift is not None and (shift[0] or shift[1]):
        # The two end discs slide to -shift/2 and +shift/2, and they have their own radii: the
        # box is the union of the two, not the plain box widened by the whole shift at both ends.
        # Widening both ends by `shift` reported a 13-wide box for a solid 10 wide -- a bound, not
        # the geometry, but a bound wide enough to matter to anything that reads one.
        for i in (0, 1):
            mn[i] = min(-shift[i] / 2 - rad1, shift[i] / 2 - rad2)
            mx[i] = max(-shift[i] / 2 + rad1, shift[i] / 2 + rad2)
    return maxr, mn, mx


def _cyl_hull(shape: PyShape, shift: "Sequence[float] | None", maxr: float, z_low: float, z_high: float) -> PyShape:
    """Claim the cylinder's axis segment, grown by its widest radius, as the shape's `Hull`.

    A round cross-section has no finite extreme set, so the claim needs the ball: every point of
    the solid is within *maxr* of the axis in XY and inside the box in Z, hence within *maxr* of
    the segment. *maxr* already carries the rim treatment and a texture's depth, and the Z range is
    the one `extra=` has already extended, so nothing escapes it.

    The ball over-reports the *height* by *maxr*, which never reaches the answer -- `rotate` keeps
    whichever of this box and the rotated corner box is tighter on each axis. For a spin it is
    exact, which is the case the corner box was 37% wide on: a cylinder off its own axis turned 30
    degrees reported 16.39 across for a solid 12.00 wide (T136).

    Args:
        shape: The cylinder, modified in place.
        shift: The top section's centre relative to the bottom's, or None.
        maxr: The widest radius the solid reaches.
        z_low: The box's low Z.
        z_high: The box's high Z.

    Returns:
        *shape*.

    """
    lean = [0.0, 0.0] if not shift else [float(shift[0]) / 2, float(shift[1]) / 2]
    return _claiming(shape, [[-lean[0], -lean[1], z_low], [lean[0], lean[1], z_high]], maxr)


#: How `shift=` maps onto the two non-axial coordinates, per axis. `shift` is stated in the
#: cylinder's *own* frame -- BOSL2's `xcyl` builds a `cyl` and turns it -- so the pair has to be
#: carried through that turn: `xcyl` is a 90-degree rotation about Y (local x,y,z -> world z,y,-x)
#: and `ycyl` is -90 about X (local x,y,z -> world x,z,-y). Each entry gives, for `others[0]` and
#: `others[1]`, which member of `shift` applies and with what sign -- the signed displacement of
#: the *far end's section centre* along that coordinate. Written down once, and checked against
#: the CSG backend with an asymmetric shift on each axis: a sign wrong here is invisible in a
#: symmetric case, and the first version had every one of them inverted.
_AXIS_LEAN: dict[int, tuple[tuple[int, float], tuple[int, float]]] = {
    0: ((1, 1.0), (0, -1.0)),
    1: ((0, 1.0), (1, -1.0)),
    2: ((0, 1.0), (1, 1.0)),
}


def _axis_local_xy(axis: int, others: "list[LVTree]") -> "tuple[LVTree, LVTree]":
    """Return the cylinder's own ``(x, y)`` from the two non-axial world coordinates.

    `_AXIS_LEAN` says which local coordinate each `others[k]` *is*, and with what sign -- that is
    what made it able to carry `shift` through the turn. Read backwards it does the other job a
    turned cylinder needs: putting a texture's angle in the cylinder's own frame, so `xcyl` and
    `cyl` wear the same pattern the same way round. One table, read forwards for `shift=` and
    backwards for `texture=`, rather than two derivations of one rotation.

    Args:
        axis: 0, 1 or 2 -- the coordinate the cylinder runs along.
        others: The two non-axial coordinates, in world order.

    Returns:
        The pair ``(local_x, local_y)``.

    """
    local: list[LVTree] = [0.0, 0.0]
    for k, (index, sign) in enumerate(_AXIS_LEAN[axis]):
        local[index] = sign * others[k]
    return local[0], local[1]


def _axis_shift(axis: int, shift: "Sequence[float] | None") -> "list[float] | None":
    """Return `shift` resolved into the two non-axial coordinates, or None if there is no lean.

    Args:
        axis: 0, 1 or 2 -- the coordinate the cylinder runs along.
        shift: The ``[X, Y]`` offset of the far end in the cylinder's own frame, or ``None``.

    Returns:
        The displacement to apply to ``others[0]`` and ``others[1]``, or ``None`` when the
        cylinder is upright.

    """
    if shift is None or not (shift[0] or shift[1]):
        return None
    return [sign * float(shift[idx]) for idx, sign in _AXIS_LEAN[axis]]


def _cyl_axis(
    axis: int,
    height: float | None,
    radius: float | None,
    length: float | None,
    radius1: float | None,
    radius2: float | None,
    diameter: float | None,
    diameter1: float | None,
    diameter2: float | None,
    chamfer: float | None,
    chamfer1: float | None,
    chamfer2: float | None,
    rounding: float | None,
    rounding1: float | None,
    rounding2: float | None,
    anchor: "Anchor | Sequence[float]",
    res: int,
    chamfer_angle: float | None = None,
    chamfer_angle1: float | None = None,
    chamfer_angle2: float | None = None,
    from_end: bool = False,
    from_end1: bool | None = None,
    from_end2: bool | None = None,
    extra: float = 0.0,
    extra1: float | None = None,
    extra2: float | None = None,
    teardrop: float | bool = False,
    clip_angle: float = 90.0,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    shift: "Sequence[float] | None" = None,
    texture: "str | TextureType | TextureData | None" = None,
    tex_size: "float | Sequence[float] | None" = None,
    tex_reps: "int | Sequence[int] | None" = None,
    tex_depth: float = 1.0,
    tex_inset: float | bool = False,
) -> PyShape:
    length = length if length is not None else (height if height is not None else 1)
    rad1 = _radius(radius1=radius1, diameter1=diameter1, radius=radius, diameter=diameter, dflt=1)
    rad2 = _radius(radius2=radius2, diameter2=diameter2, radius=radius, diameter=diameter, dflt=1)
    mode, amt1, amt2 = _rim_amounts(
        (rounding, rounding1, rounding2),
        (chamfer, chamfer1, chamfer2),
        (chamfer_angle, chamfer_angle1, chamfer_angle2),
        (from_end, from_end1, from_end2),
    )

    clip = effective_clip(clip_angle, teardrop)
    lean = _axis_shift(axis, shift)
    if lean is not None and any(_rim_size(amt) for amt in (amt1, amt2)):
        raise Bosl2ValueError("shift= cannot be combined with rounding/chamfer")

    textured = None
    if texture is not None and texture != "none":
        textured = _textured_cyl_sdf(length, rad1, rad2, texture, tex_size, tex_reps, tex_depth, tex_inset)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        coords = [x, y, z]
        axial = coords[axis]
        others = [coords[i] for i in range(3) if i != axis]
        if lean is not None:
            t = axial / length
            others = [o - m * t for o, m in zip(others, lean, strict=True)]
        if textured is not None:
            local_x, local_y = _axis_local_xy(axis, others)
            return textured(local_x, local_y, axial)
        radial = _lv_hypot(others[0], others[1])
        return _cyl_edge_sdf(axial, radial, length, rad1, rad2, amt1, amt2, mode, clip)

    maxr = _treated_maxr(length, rad1, rad2, amt1, amt2, mode)
    if textured is not None:
        inset = float(tex_depth) if tex_inset is True else float(tex_inset)
        maxr += max(0.0, float(tex_depth) - inset)
    mn, mx = [-maxr, -maxr, -maxr], [maxr, maxr, maxr]
    mn[axis], mx[axis] = -length / 2, length / 2
    if lean is not None:
        # Each end disc slides to its own half of the lean and carries its own radius, exactly as
        # in `cyl` -- the box is the union of the two, not the upright box widened by the whole
        # shift at both ends.
        for k, i in enumerate(i for i in range(3) if i != axis):
            mn[i] = min(-lean[k] / 2 - rad1, lean[k] / 2 - rad2)
            mx[i] = max(-lean[k] / 2 + rad1, lean[k] / 2 + rad2)
    field, mn, mx = _with_extra(sdf_fn, axis, length, rad1, rad2, (extra, extra1, extra2), mn, mx)
    axis_line = (float(axis == 0), float(axis == 1), float(axis == 2))
    shape = _symmetric(PyShape(field, mn, mx, res), axis_line, not lean and texture is None)
    offset = _anchor_offset_cyl(rad1, rad2, length, anchor, axis=axis)
    return _place(shape, offset, spin, orient)


def xcyl(
    height: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    radius1: float | None = None,
    radius2: float | None = None,
    diameter1: float | None = None,
    diameter2: float | None = None,
    length: float | None = None,
    chamfer: float | None = None,
    chamfer1: float | None = None,
    chamfer2: float | None = None,
    rounding: float | None = None,
    rounding1: float | None = None,
    rounding2: float | None = None,
    chamfer_angle: float | None = None,
    chamfer_angle1: float | None = None,
    chamfer_angle2: float | None = None,
    from_end: bool = False,
    from_end1: bool | None = None,
    from_end2: bool | None = None,
    extra: float = 0.0,
    extra1: float | None = None,
    extra2: float | None = None,
    teardrop: float | bool = False,
    clip_angle: float = 90.0,
    shift: Sequence[float] | None = None,
    texture: "str | TextureType | TextureData | None" = None,
    tex_size: "float | Sequence[float] | None" = None,
    tex_reps: "int | Sequence[int] | None" = None,
    tex_depth: float = 1.0,
    tex_inset: float | bool = False,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a cylinder oriented along the X axis. See cyl() for argument details.

    Args:
        height: Length of the cylinder along its axis (default 1)
        radius: Radius of the cylinder (default 1)
        diameter: Diameter of the cylinder.
        radius1: Radius of the negative end of the cylinder.
        radius2: Radius of the positive end of the cylinder.
        diameter1: Diameter of the negative end of the cylinder.
        diameter2: Diameter of the positive end of the cylinder.
        length: Length of the cylinder along its axis (default 1)
        chamfer: Chamfer size on the end rims (overall/negative/positive)
        chamfer1: Chamfer size on the end rims (overall/negative/positive)
        chamfer2: Chamfer size on the end rims (overall/negative/positive)
        rounding: Rounding radius on the end rims (overall/negative/positive)
        rounding1: Rounding radius on the end rims (overall/negative/positive)
        rounding2: Rounding radius on the end rims (overall/negative/positive)
        chamfer_angle: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle1: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle2: Chamfer angle in degrees (overall/negative/positive), default 45.
        from_end: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end1: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end2: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        extra: Extra length past the end (overall/negative/positive), so a difference cuts clean
            through. It changes neither the length nor the anchoring.
        extra1: Extra length past the end (overall/negative/positive).
        extra2: Extra length past the end (overall/negative/positive).
        teardrop: Clip the rim's rounding flat so it prints without support -- True for the
            default 45 degrees, or the angle itself.
        clip_angle: The angle to clip the rim's rounding at, 90 for none. The tighter of this and
            *teardrop* wins.
        shift: [X,Y] offset of the far end's centre, in the cylinder's own frame.
        texture: A texture name, a height field, or a VNF tile, displacing the side.
        tex_size: Size of one tile as ``[around, along]`` in millimetres, or one number for both.
        tex_reps: Repeat counts as ``[around, along]``, or one number for both.
        tex_depth: How far the texture displaces the surface. Negative sinks it in.
        tex_inset: How far the surface is sunk before the texture is added, so the valleys sit
            flush rather than proud. ``True`` means one full *tex_depth*.
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor: Anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=BOTTOM)
    return _cyl_axis(
        0,
        height,
        radius,
        length,
        radius1,
        radius2,
        diameter,
        diameter1,
        diameter2,
        chamfer,
        chamfer1,
        chamfer2,
        rounding,
        rounding1,
        rounding2,
        anchor,
        res,
        spin=spin,
        orient=orient,
        chamfer_angle=chamfer_angle,
        chamfer_angle1=chamfer_angle1,
        chamfer_angle2=chamfer_angle2,
        from_end=from_end,
        from_end1=from_end1,
        from_end2=from_end2,
        extra=extra,
        extra1=extra1,
        extra2=extra2,
        teardrop=teardrop,
        clip_angle=clip_angle,
        shift=shift,
        texture=texture,
        tex_size=tex_size,
        tex_reps=tex_reps,
        tex_depth=tex_depth,
        tex_inset=tex_inset,
    )


def ycyl(
    height: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    radius1: float | None = None,
    radius2: float | None = None,
    diameter1: float | None = None,
    diameter2: float | None = None,
    length: float | None = None,
    chamfer: float | None = None,
    chamfer1: float | None = None,
    chamfer2: float | None = None,
    rounding: float | None = None,
    rounding1: float | None = None,
    rounding2: float | None = None,
    chamfer_angle: float | None = None,
    chamfer_angle1: float | None = None,
    chamfer_angle2: float | None = None,
    from_end: bool = False,
    from_end1: bool | None = None,
    from_end2: bool | None = None,
    extra: float = 0.0,
    extra1: float | None = None,
    extra2: float | None = None,
    teardrop: float | bool = False,
    clip_angle: float = 90.0,
    shift: Sequence[float] | None = None,
    texture: "str | TextureType | TextureData | None" = None,
    tex_size: "float | Sequence[float] | None" = None,
    tex_reps: "int | Sequence[int] | None" = None,
    tex_depth: float = 1.0,
    tex_inset: float | bool = False,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a cylinder oriented along the Y axis. See cyl() for argument details.

    Args:
        height: Length of the cylinder along its axis (default 1)
        radius: Radius of the cylinder (default 1)
        diameter: Diameter of the cylinder.
        radius1: Radius of the negative end of the cylinder.
        radius2: Radius of the positive end of the cylinder.
        diameter1: Diameter of the negative end of the cylinder.
        diameter2: Diameter of the positive end of the cylinder.
        length: Length of the cylinder along its axis (default 1)
        chamfer: Chamfer size on the end rims (overall/negative/positive)
        chamfer1: Chamfer size on the end rims (overall/negative/positive)
        chamfer2: Chamfer size on the end rims (overall/negative/positive)
        rounding: Rounding radius on the end rims (overall/negative/positive)
        rounding1: Rounding radius on the end rims (overall/negative/positive)
        rounding2: Rounding radius on the end rims (overall/negative/positive)
        chamfer_angle: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle1: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle2: Chamfer angle in degrees (overall/negative/positive), default 45.
        from_end: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end1: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end2: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        extra: Extra length past the end (overall/negative/positive), so a difference cuts clean
            through. It changes neither the length nor the anchoring.
        extra1: Extra length past the end (overall/negative/positive).
        extra2: Extra length past the end (overall/negative/positive).
        teardrop: Clip the rim's rounding flat so it prints without support -- True for the
            default 45 degrees, or the angle itself.
        clip_angle: The angle to clip the rim's rounding at, 90 for none. The tighter of this and
            *teardrop* wins.
        shift: [X,Y] offset of the far end's centre, in the cylinder's own frame.
        texture: A texture name, a height field, or a VNF tile, displacing the side.
        tex_size: Size of one tile as ``[around, along]`` in millimetres, or one number for both.
        tex_reps: Repeat counts as ``[around, along]``, or one number for both.
        tex_depth: How far the texture displaces the surface. Negative sinks it in.
        tex_inset: How far the surface is sunk before the texture is added, so the valleys sit
            flush rather than proud. ``True`` means one full *tex_depth*.
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor: Anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=BOTTOM)
    return _cyl_axis(
        1,
        height,
        radius,
        length,
        radius1,
        radius2,
        diameter,
        diameter1,
        diameter2,
        chamfer,
        chamfer1,
        chamfer2,
        rounding,
        rounding1,
        rounding2,
        anchor,
        res,
        spin=spin,
        orient=orient,
        chamfer_angle=chamfer_angle,
        chamfer_angle1=chamfer_angle1,
        chamfer_angle2=chamfer_angle2,
        from_end=from_end,
        from_end1=from_end1,
        from_end2=from_end2,
        extra=extra,
        extra1=extra1,
        extra2=extra2,
        teardrop=teardrop,
        clip_angle=clip_angle,
        shift=shift,
        texture=texture,
        tex_size=tex_size,
        tex_reps=tex_reps,
        tex_depth=tex_depth,
        tex_inset=tex_inset,
    )


def zcyl(
    height: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    radius1: float | None = None,
    radius2: float | None = None,
    diameter1: float | None = None,
    diameter2: float | None = None,
    length: float | None = None,
    chamfer: float | None = None,
    chamfer1: float | None = None,
    chamfer2: float | None = None,
    rounding: float | None = None,
    rounding1: float | None = None,
    rounding2: float | None = None,
    chamfer_angle: float | None = None,
    chamfer_angle1: float | None = None,
    chamfer_angle2: float | None = None,
    from_end: bool = False,
    from_end1: bool | None = None,
    from_end2: bool | None = None,
    extra: float = 0.0,
    extra1: float | None = None,
    extra2: float | None = None,
    teardrop: float | bool = False,
    clip_angle: float = 90.0,
    shift: Sequence[float] | None = None,
    texture: "str | TextureType | TextureData | None" = None,
    tex_size: "float | Sequence[float] | None" = None,
    tex_reps: "int | Sequence[int] | None" = None,
    tex_depth: float = 1.0,
    tex_inset: float | bool = False,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float] | None" = None,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a cylinder oriented along the Z axis -- an alias for :func:`cyl`, as on CSG.

    Args:
        height: Length of the cylinder along its axis (default 1)
        radius: Radius of the cylinder (default 1)
        diameter: Diameter of the cylinder.
        radius1: Radius of the negative end of the cylinder.
        radius2: Radius of the positive end of the cylinder.
        diameter1: Diameter of the negative end of the cylinder.
        diameter2: Diameter of the positive end of the cylinder.
        length: Length of the cylinder along its axis (default 1)
        chamfer: Chamfer size on the end rims (overall/negative/positive)
        chamfer1: Chamfer size on the end rims (overall/negative/positive)
        chamfer2: Chamfer size on the end rims (overall/negative/positive)
        rounding: Rounding radius on the end rims (overall/negative/positive)
        rounding1: Rounding radius on the end rims (overall/negative/positive)
        rounding2: Rounding radius on the end rims (overall/negative/positive)
        chamfer_angle: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle1: Chamfer angle in degrees (overall/negative/positive), default 45.
        chamfer_angle2: Chamfer angle in degrees (overall/negative/positive), default 45.
        from_end: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end1: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        from_end2: Measure the chamfer along the end face rather than up the side
            (overall/negative/positive).
        extra: Extra length past the end (overall/negative/positive), so a difference cuts clean
            through. It changes neither the length nor the anchoring.
        extra1: Extra length past the end (overall/negative/positive).
        extra2: Extra length past the end (overall/negative/positive).
        teardrop: Clip the rim's rounding flat so it prints without support -- True for the
            default 45 degrees, or the angle itself.
        clip_angle: The angle to clip the rim's rounding at, 90 for none. The tighter of this and
            *teardrop* wins.
        shift: [X,Y] offset of the top section's centre, making an oblique cone.
        texture: A texture name, a height field, or a VNF tile, displacing the side.
        tex_size: Size of one tile as ``[around, along]`` in millimetres, or one number for both.
        tex_reps: Repeat counts as ``[around, along]``, or one number for both.
        tex_depth: How far the texture displaces the surface. Negative sinks it in.
        tex_inset: How far the surface is sunk before the texture is added, so the valleys sit
            flush rather than proud. ``True`` means one full *tex_depth*.
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor: Anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    """
    return cyl(
        height=height,
        radius=radius,
        center=center,
        length=length,
        radius1=radius1,
        radius2=radius2,
        diameter=diameter,
        diameter1=diameter1,
        diameter2=diameter2,
        chamfer=chamfer,
        chamfer1=chamfer1,
        chamfer2=chamfer2,
        rounding=rounding,
        rounding1=rounding1,
        rounding2=rounding2,
        chamfer_angle=chamfer_angle,
        chamfer_angle1=chamfer_angle1,
        chamfer_angle2=chamfer_angle2,
        from_end=from_end,
        from_end1=from_end1,
        from_end2=from_end2,
        extra=extra,
        extra1=extra1,
        extra2=extra2,
        teardrop=teardrop,
        clip_angle=clip_angle,
        shift=shift,
        texture=texture,
        tex_size=tex_size,
        tex_reps=tex_reps,
        tex_depth=tex_depth,
        tex_inset=tex_inset,
        anchor=anchor,
        spin=spin,
        orient=orient,
        res=res,
    )


def tube(
    height: float | None = None,
    outer_radius: float | None = None,
    inner_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_diameter: float | None = None,
    wall: float | None = None,
    outer_r1: float | None = None,
    outer_r2: float | None = None,
    od1: float | None = None,
    od2: float | None = None,
    ir1: float | None = None,
    ir2: float | None = None,
    id1: float | None = None,
    id2: float | None = None,
    rounding: float | None = None,
    rounding1: float | None = None,
    rounding2: float | None = None,
    chamfer: float | None = None,
    chamfer1: float | None = None,
    chamfer2: float | None = None,
    length: float | None = None,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a hollow cylindrical tube (outer cylinder minus inner cylinder), as a libfive SDF.

    Note: BOSL2's outer-radius parameters are named `or`/`or1`/`or2`; exposed here as
    `outer_radius`/`outer_r1`/`outer_r2` since `or` is a Python keyword.

    Args:
        height: height of the tube (default 1)
        outer_radius: outer radius of the tube (BOSL2 ``or``) (default 1)
        inner_radius: inner radius of the tube.
        outer_diameter: outer diameter of the tube.
        inner_diameter: inner diameter of the tube.
        wall: horizontal wall thickness (default 1)
        outer_r1: Outer radius at the bottom (BOSL2's ``or1``).
        outer_r2: Outer radius at the top (BOSL2's ``or2``).
        od1: Outer diameter at the bottom.
        od2: Outer diameter at the top.
        ir1: Inner radius at the bottom.
        ir2: Inner radius at the top.
        id1: Inner diameter at the bottom.
        id2: Inner diameter at the top.
        rounding: rounding radius on end rims (overall/bottom/top)
        rounding1: rounding radius on end rims (overall/bottom/top)
        rounding2: rounding radius on end rims (overall/bottom/top)
        chamfer: chamfer size on end rims (overall/bottom/top)
        chamfer1: chamfer size on end rims (overall/bottom/top)
        chamfer2: chamfer size on end rims (overall/bottom/top)
        length: height of the tube (default 1)
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=BOTTOM)
    length = length if length is not None else (height if height is not None else 1)
    orr1 = _pick_radius(radius1=outer_r1, diameter1=od1, radius=outer_radius, diameter=outer_diameter, dflt=None)
    orr2 = _pick_radius(radius1=outer_r2, diameter1=od2, radius=outer_radius, diameter=outer_diameter, dflt=None)
    irr1 = _pick_radius(radius1=ir1, diameter1=id1, radius=inner_radius, diameter=inner_diameter, dflt=None)
    irr2 = _pick_radius(radius1=ir2, diameter1=id2, radius=inner_radius, diameter=inner_diameter, dflt=None)
    wall_v = wall if wall is not None else 1
    rad1 = orr1 if orr1 is not None else (irr1 + wall_v if irr1 is not None else None)
    rad2 = orr2 if orr2 is not None else (irr2 + wall_v if irr2 is not None else None)
    irad1 = irr1 if irr1 is not None else (orr1 - wall_v if orr1 is not None else None)
    irad2 = irr2 if irr2 is not None else (orr2 - wall_v if orr2 is not None else None)
    if rad1 is None or rad2 is None or irad1 is None or irad2 is None:
        raise Bosl2ValueError(
            "tube(): needs two of the three sizes -- an inner radius/diameter, an outer "
            "radius/diameter, and a wall thickness."
        )

    r1v = rounding1 if rounding1 is not None else (rounding if rounding is not None else 0.0)
    r2v = rounding2 if rounding2 is not None else (rounding if rounding is not None else 0.0)
    c1v = chamfer1 if chamfer1 is not None else (chamfer if chamfer is not None else 0.0)
    c2v = chamfer2 if chamfer2 is not None else (chamfer if chamfer is not None else 0.0)
    if (r1v or r2v) and (c1v or c2v):
        raise Bosl2ValueError("Cannot specify nonzero value for both chamfer and rounding")
    mode, amt1, amt2 = (EdgeMode.CHAMFER, c1v, c2v) if (c1v or c2v) else (EdgeMode.ROUND, r1v, r2v)

    def outer_sdf(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        return _cyl_edge_sdf(z, _lv_hypot(x, y), length, rad1, rad2, amt1, amt2, mode)

    def inner_sdf(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        return _cylinder_sdf(x, y, z, length, irad1, irad2)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        return lv.max(outer_sdf(x, y, z), -inner_sdf(x, y, z))

    maxr = _treated_maxr(length, rad1, rad2, amt1, amt2, mode)
    shape = PyShape(sdf_fn, [-maxr, -maxr, -length / 2], [maxr, maxr, length / 2], res)
    shape = _symmetric(shape, (0.0, 0.0, 1.0))
    offset = _anchor_offset_cyl(rad1, rad2, length, anchor)
    return _place(shape, offset, spin, orient)


def _sector_xy_bounds(radius: float, angle: float) -> tuple[float, float, float, float]:
    """Exact ``(xmin, ymin, xmax, ymax)`` of the circular sector sweeping 0..*angle* degrees.

    The sector is the arc plus the apex at the origin, so its extremes are the origin, the two arc
    endpoints, and whichever of the four axis directions the sweep passes through. Taking the whole
    disc's box instead is what PAR-5 was about: at 30 degrees that over-reports by four times the
    area, on the backend whose selling point is exact bounds.
    """
    if angle <= 0 or angle >= 360:
        return (-radius, -radius, radius, radius)
    end_x = radius * math.cos(math.radians(angle))
    end_y = radius * math.sin(math.radians(angle))
    xs = [0.0, radius, end_x]  # 0 degrees is always swept, so +X always reaches the radius
    ys = [0.0, 0.0, end_y]
    if angle >= 90:
        ys.append(radius)
    if angle >= 180:
        xs.append(-radius)
    if angle >= 270:
        ys.append(-radius)
    return (min(xs), min(ys), max(xs), max(ys))


def pie_slice(
    height: float | None = None,
    radius: float | None = None,
    angle: float = 30,
    radius1: float | None = None,
    radius2: float | None = None,
    diameter: float | None = None,
    diameter1: float | None = None,
    diameter2: float | None = None,
    length: float | None = None,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a pie slice (wedge of a cylinder/cone), as a libfive SDF.

    A cylinder intersected with an angular sector (built from 1-2 half-planes -- `angle` is a
    plain Python float fixed at construction time, so choosing intersection vs union of the two
    half-planes based on `angle <= 180` is an ordinary Python conditional, not a per-point SDF
    branch).

    Args:
        height: height of the pie slice.
        radius: radius of the pie slice.
        angle: pie slice angle in degrees (default 30)
        radius1: bottom radius of the pie slice.
        radius2: top radius of the pie slice.
        diameter: diameter of the pie slice.
        diameter1: diameter of the bottom.
        diameter2: diameter of the top.
        length: height of the pie slice.
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=BOTTOM)
    length = length if length is not None else (height if height is not None else 1)
    rad1 = _radius(radius1=radius1, diameter1=diameter1, radius=radius, diameter=diameter, dflt=10)
    rad2 = _radius(radius2=radius2, diameter2=diameter2, radius=radius, diameter=diameter, dflt=10)
    ang_v = angle % 360 if (angle > 360 or angle < 0) else angle
    ang_rad = math.radians(ang_v)
    sin_a, cos_a = math.sin(ang_rad), math.cos(ang_rad)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        body = _cylinder_sdf(x, y, z, length, rad1, rad2)
        if ang_v <= 0 or ang_v >= 360:
            return body
        sdf1 = -y
        sdf2 = y * cos_a - x * sin_a
        sector = lv.max(sdf1, sdf2) if ang_v <= 180 else lv.min(sdf1, sdf2)
        return lv.max(body, sector)

    # The wedge's own box, not the disc's (PAR-5). Every cross-section is the same sector scaled
    # about the apex, so the widest one -- at max(rad1, rad2) -- sets the box for the whole solid.
    xmn, ymn, xmx, ymx = _sector_xy_bounds(max(rad1, rad2), ang_v)
    shape = PyShape(sdf_fn, [xmn, ymn, -length / 2], [xmx, ymx, length / 2], res)
    # Anchoring stays on the full cylinder, as the CSG pie_slice does: `anchor` names a point on
    # the cylinder the slice was cut from, so the two backends place an anchored slice alike.
    offset = _anchor_offset_cyl(rad1, rad2, length, anchor)
    return _place(shape, offset, spin, orient)


# ---------------------------------------------------------------------------
# Section: Cuboids, Prismoids and Tubes
# ---------------------------------------------------------------------------


def _uniform(values: "float | Sequence[float]", what: str) -> float:
    """Return a per-corner treatment as one number, refusing a genuinely per-corner one.

    The cross-section here is built from one amount, so four different corner amounts have no
    expression to go into. A caller who asks for them is told which argument and what to do
    instead, rather than getting the first corner's value applied to all four (SPEC B-9, E-5).

    Args:
        values: A number, or one per corner.
        what: The argument's name, for the message.

    Returns:
        The single amount.

    Raises:
        Bosl2ValueError: if the four corners do not agree.

    """
    if isinstance(values, (int, float)):
        return float(values)
    corners = [float(v) for v in values]
    if len(set(corners)) > 1:
        raise Bosl2ValueError(
            f"{what}=: this backend rounds or chamfers all four corners alike, and {corners} asks "
            f"for four different ones. Pass a single number, or build it inside "
            f'`with use_backend("csg")`.'
        )
    return corners[0] if corners else 0.0


def _prismoid_corners(
    half1: list[float], half2: list[float], shift: "Sequence[float]", height: float
) -> list[list[float]]:
    """Return the eight corners of a prismoid's two end cross-sections.

    A rounding or a chamfer takes material out of a corner without moving the flats, so the box
    these span is the box the solid fills either way -- which is why the CSG backend measures its
    anchor against the same eight points regardless of the treatment.

    Args:
        half1: Half-size of the bottom cross-section.
        half2: Half-size of the top cross-section.
        shift: ``[X, Y]`` offset of the top section's centre.
        height: Height of the prismoid.

    Returns:
        The corner points.

    """
    hb = height / 2
    return [
        [sx * half[0] + dx, sy * half[1] + dy, z]
        for half, (dx, dy), z in (
            (half1, (0.0, 0.0), -hb),
            (half2, (float(shift[0]), float(shift[1])), hb),
        )
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]


def _prismoid_field(
    half1: list[float],
    half2: list[float],
    shift: list[float],
    height: float,
    rounding: "tuple[float, float]",
    chamfer: "tuple[float, float]",
) -> "Callable[[LVTree, LVTree, LVTree], LVTree]":
    """Return the field of a prismoid: the hull of two rounded or chamfered rectangles.

    A hull's slice at height *t* is the Minkowski blend `(1-t)A + tB` of its two ends, and for
    these shapes that blend is the same shape with its half-size and its corner amount each
    interpolated -- see :func:`prismoid` for why. Shared with `rect_tube`, which is an outer
    prismoid with an inner one taken out of it on both backends.

    Args:
        half1: Half-size of the bottom cross-section.
        half2: Half-size of the top cross-section.
        shift: ``[X, Y]`` offset of the top section's centre.
        height: Height of the prismoid.
        rounding: Corner rounding at the bottom and the top.
        chamfer: Corner chamfer at the bottom and the top.

    Returns:
        The SDF closure.

    """
    (bx1, by1), (bx2, by2) = half1, half2
    (r1, r2), (c1, c2) = rounding, chamfer
    hb = height / 2

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        t = lv.min(lv.max((z + hb) / height, 0), 1)
        bx = bx1 + (bx2 - bx1) * t
        by = by1 + (by2 - by1) * t
        qx = lv.abs(x - shift[0] * t)
        qy = lv.abs(y - shift[1] * t)
        if c1 or c2:
            cut = c1 + (c2 - c1) * t
            d2d = lv.max(lv.max(qx - bx, qy - by), (qx - bx + qy - by + cut) / _SQRT2)
        else:
            radius = r1 + (r2 - r1) * t
            ex, ey = qx - (bx - radius), qy - (by - radius)
            d2d = lv.min(lv.max(ex, ey), 0) + _lv_hypot(lv.max(ex, 0), lv.max(ey, 0)) - radius
        return lv.max(d2d, lv.abs(z) - hb)

    return sdf_fn


def prismoid(
    size1: Sequence[float],
    size2: Sequence[float],
    height: float | None = None,
    shift: Sequence[float] | None = None,
    rounding: float | Sequence[float] | None = None,
    rounding1: float | Sequence[float] | None = None,
    rounding2: float | Sequence[float] | None = None,
    chamfer: float | Sequence[float] | None = None,
    chamfer1: float | Sequence[float] | None = None,
    chamfer2: float | Sequence[float] | None = None,
    length: float | None = None,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = BOTTOM,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a rectangular prismoid (truncated pyramid), as a libfive SDF.

    The vertical edges take a rounding or a chamfer, which this backend refused until T43 on the
    grounds that "deriving an exact SDF for a *tapered* box's independently-radiused vertical
    edges was out of scope". It needed no derivation, because the CSG backend does not derive one
    either: it builds the two end cross-sections and takes their **convex hull**, and the hull of
    two convex sets in parallel planes has cross-section `(1-t)A + tB` -- the Minkowski
    combination -- at every height between them.

    For these shapes that combination is the same shape again. A rounded rectangle is
    `box + disc`, and Minkowski addition distributes, so the blend is a rounded rectangle whose
    half-size and whose corner radius are each linearly interpolated. A chamfered rectangle is an
    octagon whose support function is linear in the size and the chamfer, so its blend is a
    chamfered rectangle with both interpolated. **So the cross-section is exact**, and the only
    approximation left is the one this function already carried: measuring across a taper is not
    the Euclidean distance to it, though the zero set is right (SPEC B-5's line about not
    approximating what the other backend does not).

    Args:
        size1:  [width, length] of the bottom end
        size2:  [width, length] of the top end
        height:    height of the prism
        shift:  [X,Y] shift of the top center relative to the bottom center
        rounding: Rounding radius of the vertical edges (overall/bottom/top).
        rounding1: Rounding radius of the vertical edges (overall/bottom/top).
        rounding2: Rounding radius of the vertical edges (overall/bottom/top).
        chamfer: Chamfer size of the vertical edges (overall/bottom/top).
        chamfer1: Chamfer size of the vertical edges (overall/bottom/top).
        chamfer2: Chamfer size of the vertical edges (overall/bottom/top).
        length:    height of the prism
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor: anchor point (default BOTTOM)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: libfive meshing resolution passed to frep() (default 10). Omitted, the ambient ``use_defaults(res=...)``
            value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Raises:
        Bosl2ValueError: if a rounding and a chamfer are both asked for (SPEC G-7).

    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=BOTTOM)
    if shift is None:
        shift = [0, 0]
    height = height if height is not None else (length if length is not None else 1)
    bx1, by1 = size1[0] / 2, size1[1] / 2
    bx2, by2 = size2[0] / 2, size2[1] / 2

    r1, r2 = _per_end((rounding, rounding1, rounding2))
    c1, c2 = _per_end((chamfer, chamfer1, chamfer2))
    if (r1 or r2) and (c1 or c2):
        raise Bosl2ValueError("Cannot specify nonzero value for both chamfer and rounding")

    sdf_fn = _prismoid_field([bx1, by1], [bx2, by2], list(shift), height, (r1, r2), (c1, c2))

    # A sheared prismoid's box is not centred on the origin, so it is measured from the corners
    # rather than written out beside the field. Two earlier attempts at that formula were wrong in
    # two different ways -- the first added the whole shift to the *bottom* half-size (28 wide for
    # a solid 20 wide), the second got the width right and kept the box symmetric, which is only
    # true when one end dominates in both directions. Both are the class of defect S-2b records:
    # a bound is a claim, and one written by hand beside a field is a claim nothing checked.
    corners = _prismoid_corners([bx1, by1], [bx2, by2], shift, height)
    mn = [min(c[i] for c in corners) for i in range(3)]
    mx = [max(c[i] for c in corners) for i in range(3)]
    shape = PyShape(sdf_fn, mn, mx, res)
    return _place(shape, _anchor_offset_hull3(corners, anchor), spin, orient)


def _tube_wall_field(
    box: "RectTube",
    half: list[list[float]],
    shift: "Sequence[float]",
    length: float,
) -> "Callable[[LVTree, LVTree, LVTree], LVTree]":
    """Return the field of an outer prismoid with an inner one taken out of it.

    Args:
        box: The resolved sizes and per-corner treatments.
        half: The outer half-sizes at the two ends.
        shift: ``[X, Y]`` offset of the top section's centre.
        length: Height of the tube.

    Returns:
        The SDF closure.

    Raises:
        Bosl2ValueError: if a treatment differs corner to corner.

    """
    treat = {
        name: _uniform(getattr(box, name), name)
        for name in (
            "rounding1",
            "rounding2",
            "chamfer1",
            "chamfer2",
            "inner_rounding1",
            "inner_rounding2",
            "inner_chamfer1",
            "inner_chamfer2",
        )
    }
    ihalf = [[v / 2 for v in box.isize1], [v / 2 for v in box.isize2]]
    outer = _prismoid_field(
        half[0],
        half[1],
        list(shift),
        length,
        (treat["rounding1"], treat["rounding2"]),
        (treat["chamfer1"], treat["chamfer2"]),
    )
    # The bore is built a little taller so its ends do not coincide with the outer ones, as the
    # CSG backend does for the same reason: a difference between coincident faces is undefined.
    inner = _prismoid_field(
        ihalf[0],
        ihalf[1],
        list(shift),
        length + 0.02,
        (treat["inner_rounding1"], treat["inner_rounding2"]),
        (treat["inner_chamfer1"], treat["inner_chamfer2"]),
    )

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        return lv.max(outer(x, y, z), -inner(x, y, z))

    return sdf_fn


def rect_tube(
    height: float | None = None,
    size: "float | Sequence[float] | None" = None,
    isize: "float | Sequence[float] | None" = None,
    wall: float | None = None,
    shift: "Sequence[float]" = (0, 0),
    size1: "float | Sequence[float] | None" = None,
    size2: "float | Sequence[float] | None" = None,
    isize1: "float | Sequence[float] | None" = None,
    isize2: "float | Sequence[float] | None" = None,
    rounding: "float | Sequence[float]" = 0,
    rounding1: "float | Sequence[float] | None" = None,
    rounding2: "float | Sequence[float] | None" = None,
    inner_rounding: "float | Sequence[float]" = 0,
    inner_rounding1: "float | Sequence[float] | None" = None,
    inner_rounding2: "float | Sequence[float] | None" = None,
    chamfer: "float | Sequence[float]" = 0,
    chamfer1: "float | Sequence[float] | None" = None,
    chamfer2: "float | Sequence[float] | None" = None,
    inner_chamfer: "float | Sequence[float]" = 0,
    inner_chamfer1: "float | Sequence[float] | None" = None,
    inner_chamfer2: "float | Sequence[float] | None" = None,
    length: float | None = None,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = BOTTOM,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a rectangular tube -- an outer prismoid with an inner one taken out of it.

    That is what it is on the CSG backend too, and once `prismoid` here could taper, shear and
    treat its edges (T43) this became the same two calls. It had been the straight, untapered,
    rounding-only case: fifteen of its arguments were refused, all of them arguments of the two
    prismoids it is made of.

    Getting from these twenty-odd arguments to those two shapes is eighty lines of rule, and it
    lives in `pybosl2._helpers.resolve_rect_tube` rather than here, because both backends need
    every line of it and neither owns it (SPEC C-21).

    Args:
        height: Height of the tube.
        size: Outer [X,Y] size for both ends.
        isize: Bore [X,Y] size for both ends.
        wall: Wall thickness, deriving whichever of the outer size and the bore was not given.
        shift: [X,Y] offset of the top section's centre.
        size1: Outer size at the bottom.
        size2: Outer size at the top.
        isize1: Bore size at the bottom.
        isize2: Bore size at the top.
        rounding: Outer vertical-edge rounding (overall/bottom/top).
        rounding1: Outer vertical-edge rounding (overall/bottom/top).
        rounding2: Outer vertical-edge rounding (overall/bottom/top).
        inner_rounding: Bore vertical-edge rounding (overall/bottom/top); derived from the outer
            one set back by the wall when not given.
        inner_rounding1: Bore vertical-edge rounding (overall/bottom/top).
        inner_rounding2: Bore vertical-edge rounding (overall/bottom/top).
        chamfer: Outer vertical-edge chamfer (overall/bottom/top).
        chamfer1: Outer vertical-edge chamfer (overall/bottom/top).
        chamfer2: Outer vertical-edge chamfer (overall/bottom/top).
        inner_chamfer: Bore vertical-edge chamfer (overall/bottom/top).
        inner_chamfer1: Bore vertical-edge chamfer (overall/bottom/top).
        inner_chamfer2: Bore vertical-edge chamfer (overall/bottom/top).
        length: Height of the tube.
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor: anchor point (default BOTTOM)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: libfive meshing resolution passed to frep() (default 10). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Raises:
        Bosl2ValueError: if the sizes cannot be resolved, or a treatment differs corner to corner.

    """
    from pybosl2._helpers import resolve_rect_tube

    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=BOTTOM)
    length = height if height is not None else (length if length is not None else 1)
    box = resolve_rect_tube(
        size,
        isize,
        wall,
        size1,
        size2,
        isize1,
        isize2,
        rounding,
        rounding1,
        rounding2,
        inner_rounding,
        inner_rounding1,
        inner_rounding2,
        chamfer,
        chamfer1,
        chamfer2,
        inner_chamfer,
        inner_chamfer1,
        inner_chamfer2,
    )
    half = [[v / 2 for v in box.size1], [v / 2 for v in box.size2]]
    sdf_fn = _tube_wall_field(box, half, shift, length)
    corners = _prismoid_corners(half[0], half[1], shift, length)
    mn = [min(c[i] for c in corners) for i in range(3)]
    mx = [max(c[i] for c in corners) for i in range(3)]
    shape = PyShape(sdf_fn, mn, mx, res)
    return _place(shape, _anchor_offset_hull3(corners, anchor), spin, orient)


# ---------------------------------------------------------------------------
# Section: Miscellaneous
# ---------------------------------------------------------------------------


def interior_fillet(
    length: float = 1.0,
    radius: float | None = None,
    angle: float = 90,
    diameter: float | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return an interior-fillet cutter for a corner between two faces meeting at `angle` degrees.

    As a libfive SDF: the wedge between the two faces, minus a cylindrical arc of radius `radius`
    positioned so it's tangent to both. Extruded along Y for length `length`.

    CAVEAT: simplified relative to pybosl2.shapes3d.interior_fillet() -- no `overlap=` flap (an
    SDF union is already watertight without one) and no independent anchor-face alignment;
    the wedge's first face lies along the local +X/Z=0 half-plane. See
    pybosl2.shapes3d.interior_fillet() for the exact BOSL2-compatible anchor/orientation.

    Args:
        length: length of the edge to fillet (default 1.0)
        radius: radius of the fillet.
        angle: Angle in degrees between the two faces the fillet sits in.
        diameter: diameter of the fillet.
        anchor: anchor point (default FRONT+LEFT)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    rad = _radius(radius=radius, diameter=diameter, dflt=1)
    half = math.radians(angle / 2)
    dist = rad / math.sin(half)
    cx, cz = dist * math.cos(half), dist * math.sin(half)
    ang_rad = math.radians(angle)
    sin_a, cos_a = math.sin(ang_rad), math.cos(ang_rad)
    hb = length / 2

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        sdf1 = -z
        sdf2 = z * cos_a - x * sin_a
        wedge_sdf = lv.max(sdf1, sdf2)
        circle = _lv_hypot(x - cx, z - cz) - rad
        fillet2d = lv.max(wedge_sdf, -circle)
        slab = lv.abs(y) - hb
        return lv.max(fillet2d, slab)

    shape = PyShape(sdf_fn, [-rad * 2, -hb, -rad * 2], [rad * 2, hb, rad * 2], res)
    offset = [-a * b for a, b in zip(anchor, [rad * 2, hb, rad * 2], strict=False)] if any(anchor) else [0.0, 0.0, 0.0]
    return _place(shape, offset, spin, orient)


def rounding_edge_mask(
    length: float | None = None,
    height: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    excess: float = 0.1,
    res: int = 10,
) -> PyShape:
    """Return a standalone 3-D edge-rounding CUTTER of length `length`, as a libfive SDF.

    For subtracting from another PyShape to round over a sharp 90-degree edge that isn't part of a cuboid()'s
    own edge/corner treatment -- e.g. an edge exposed by an earlier cut, or any other edge you'diameter
    otherwise position by hand. Matches pybosl2.masking.rounding_edge_mask()'s local-frame
    convention exactly (same `.rotate(...).translate(...)` call sites work unchanged): origin at
    the sharp edge, +X/+Y extending into the material (with a small `excess` skirt past 0 on
    each so the cutter fully bridges the material being cut), centered along its own Z axis over
    length `length`, with a quarter-circle bite of radius `radius` taken out of the far corner.

    Built the same way interior_fillet() builds its wedge-minus-circle cutter: a square corner
    (`box`) minus a circle tangent to both its flat sides.

    CAVEAT: simplified relative to pybosl2.masking.rounding_edge_mask() -- one radius for the
    whole length (no radius1/radius2 taper).

    Args:
        length: Length of the cutter along its axis (default 1).
        height: Length of the cutter along its axis (default 1).
        radius: Rounding radius (both ends).
        diameter: Rounding diameter (both ends).
        excess: Extra length added at each end, so the cutter reaches past the solid it trims.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    length = length if length is not None else (height if height is not None else 1)
    rad = _radius(radius=radius, diameter=diameter, dflt=1)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        box = lv.max(lv.max(x - rad, -x - excess), lv.max(y - rad, -y - excess))
        circle = _lv_hypot(x - rad, y - rad) - rad
        cutter2d = lv.max(box, -circle)
        slab = lv.abs(z) - length / 2
        return lv.max(cutter2d, slab)

    return PyShape(sdf_fn, [-excess, -excess, -length / 2], [rad, rad, length / 2], res)


def polygon_extrude(pts: "Path2D", length: float, res: int = 10) -> PyShape:
    """Return a linear extrusion of a CONVEX 2-D polygon as a 3-D libfive SDF.

    Extrudes `pts` along Z by `length`, centered -- for a custom edge-profile cutter with no
    pybosl2.shapes3d.Bosl2Solid.edge_profile_asym()'s `children=` path, but swept here by hand
    with an explicit rotate()/translate() rather than an automatic per-edge sweep).

    As a libfive SDF, this is the max() of each edge's signed half-plane distance -- exact at
    and near any face, but (like every other per-axis/per-plane-composed shape in this module --
    see the module docstring) underestimates the true Euclidean distance near a vertex, away
    from the surface; the sign is still correct everywhere a convex polygon's supporting
    half-planes actually bound it.

    CAVEAT: `pts` must describe a CONVEX polygon. A concave vertex's half-plane doesn't bound
    the shape there, so both the sign and the surface would come out wrong.

    Args:
        pts: The convex outline to extrude.
        length: Height to extrude to.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    coords = as_points(require_path(pts, "pts", "polygon_extrude", Path2D))
    area2 = sum(
        coords[i][0] * coords[(i + 1) % len(coords)][1] - coords[(i + 1) % len(coords)][0] * coords[i][1]
        for i in range(len(coords))
    )
    ordered = coords if area2 > 0 else list(reversed(coords))
    n = len(ordered)
    edges = []
    for i in range(n):
        x0, y0 = ordered[i]
        x1, y1 = ordered[(i + 1) % n]
        ex, ey = x1 - x0, y1 - y0
        elen = math.hypot(ex, ey)
        edges.append((ey / elen, -ex / elen, x0, y0))

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        d = None
        for nx, ny, x0, y0 in edges:
            e = nx * (x - x0) + ny * (y - y0)
            d = e if d is None else lv.max(d, e)
        slab = lv.abs(z) - length / 2
        return lv.max(d, slab)

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return PyShape(sdf_fn, [min(xs), min(ys), -length / 2], [max(xs), max(ys), length / 2], res)


def polygon_prism(
    paths: "Path2D | Sequence[Path2D]",
    height: float,
    rounding_top: float = 0,
    rounding_bottom: float = 0,
    chamfer_top: float = 0,
    chamfer_bottom: float = 0,
    res: int = 10,
) -> PyShape:
    """Extrude an arbitrary SIMPLE polygon as a 3-D libfive SDF.

    The polygon (convex or concave) uses _polygon_sdf_xy() for exact 2-D SDF, unlike
    polygon_extrude()'s convex-only half-planes. Extrudes from z=0 up to z=height,
    with optional circular/flat treatments on each end rim -- the same job as real BOSL2's
    offset_sweep(path, height=height, bottom=os_circle(b), top=os_circle(t)), and the same sign
    convention for the radii: positive is a convex roundover eased into the rim, negative is an
    outward flare, 0 leaves that rim square. Sits on z=0 (not centered), matching offset_sweep.

    `paths` is one polygon (a list of [x, y] points) or a list of NON-OVERLAPPING polygons (a
    "region" of disjoint islands, min/union-combined). Holes aren't supported.

    Roundover rims use the same exact inset-then-offset construction as _rounded_box_sdf(), in
    (d2d, z) cross-section coordinates: q = (d2d + r, (z - height) + r) for the top rim, then
    `min(max(q), 0) + hypot(max(q, 0)) - r` -- which reduces exactly to the plain side/end
    distance away from its own rim, so both rims plus the sharp prism combine with max().
    Flares union on an extra quarter-circle ring of material outside the wall (the same
    box-minus-tangent-circle style as interior_fillet()/rounding_edge_mask(), swept here along
    the polygon via the 2-D SDF instead of along a straight edge).

    Args:
        paths:           one `Path2D` outline, or a sequence of disjoint ones (SPEC C-7a)
        height:               extrusion height (z from 0 to height)
        rounding_top:    top-rim treatment: >0 roundover radius, <0 flare, 0 square (default 0)
        rounding_bottom: bottom-rim treatment, same convention (default 0)
        chamfer_top:     top-rim chamfer size (default 0)
        chamfer_bottom:  bottom-rim chamfer size (default 0)
        res: libfive meshing resolution passed to frep() (default 10). Omitted, the ambient ``use_defaults(res=...)``
            value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    if not (len(paths) >= 1):
        raise Bosl2ValueError("polygon_prism(): paths must not be empty")
    path_list = as_path_list(paths, "paths", "polygon_prism")
    for p in path_list:
        if not (len(p) >= 3):
            raise Bosl2ValueError(f"polygon_prism(): every path needs >= 3 points, got {len(p)}")
    if not (height > 0):
        raise Bosl2ValueError(f"polygon_prism(): height must be > 0, height={height}")
    if not (abs(rounding_top) < height):
        raise Bosl2ValueError("polygon_prism(): rim treatments must be smaller than height")
    if not (abs(rounding_bottom) < height):
        raise Bosl2ValueError("polygon_prism(): rim treatments must be smaller than height")
    if not (chamfer_top < height):
        raise Bosl2ValueError("polygon_prism(): rim treatments must be smaller than height")
    if not (chamfer_bottom < height):
        raise Bosl2ValueError("polygon_prism(): rim treatments must be smaller than height")

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        d2d = None
        for p in path_list:
            d = _polygon_sdf_xy(x, y, p)
            d2d = d if d2d is None else lv.min(d2d, d)
        if not (d2d is not None):  # pragma: no cover
            # defensive: polygon_prism() rejects an empty path list before it
            # ever builds this callback, so the loop above always sets d2d.
            raise Bosl2ValueError("polygon_prism(): no paths")

        # Sharp prism, then max() in each roundover rim (each reduces to the sharp distance
        # away from its own rim -- see docstring).
        out = lv.max(d2d, lv.max(z - height, -z))
        if rounding_top > 0:
            rt = rounding_top
            q1, q2 = d2d + rt, (z - height) + rt
            out = lv.max(
                out,
                lv.min(lv.max(q1, q2), 0) + _lv_hypot(lv.max(q1, 0), lv.max(q2, 0)) - rt,
            )
        elif chamfer_top > 0:
            out = lv.max(out, (d2d + (z - height) + chamfer_top) / _SQRT2)

        if rounding_bottom > 0:
            rb = rounding_bottom
            q1, q2 = d2d + rb, -z + rb
            out = lv.max(
                out,
                lv.min(lv.max(q1, q2), 0) + _lv_hypot(lv.max(q1, 0), lv.max(q2, 0)) - rb,
            )
        elif chamfer_bottom > 0:
            out = lv.max(out, (d2d + (-z) + chamfer_bottom) / _SQRT2)

        # Flares union on a ring of added material curving from tangent-to-the-wall out to the
        # rim plane along a quarter circle. The ring is deliberately built on the UNSIGNED
        # outline distance (min-over-segments, no atan2), not the signed d2d: it therefore also
        # fires on the mirrored band just INSIDE the wall, which the union with the prism
        # swallows invisibly -- and in exchange it stays completely clear of the winding form's
        # atan2 branch cuts, which libfive's evaluator turned into spike/collapse artifacts
        # whenever a flared concave prism built on a dense round_corners() outline was
        # subtracted from another shape (sharp low-point-count outlines rendered fine; the
        # densified ones degenerated).
        u_d = None
        if rounding_top < 0 or rounding_bottom < 0:
            u2 = None
            for p in path_list:
                diameter2 = _polygon_dist2_xy(x, y, p)
                u2 = diameter2 if u2 is None else lv.min(u2, diameter2)
            u_d = lv.sqrt(u2)
        if rounding_top < 0:
            assert u_d is not None
            f = -rounding_top
            du = lv.min(u_d, f + 1)
            ring = lv.max(f - _lv_hypot(du - f, z - (height - f)), lv.max(z - height, (height - f) - z))
            ring = lv.max(ring, u_d - f)
            out = lv.min(out, ring)
        if rounding_bottom < 0:
            assert u_d is not None
            f = -rounding_bottom
            du = lv.min(u_d, f + 1)
            ring = lv.max(f - _lv_hypot(du - f, z - f), lv.max(-z, z - f))
            ring = lv.max(ring, u_d - f)
            out = lv.min(out, ring)
        return out

    xs = [p[0] for path in path_list for p in path]
    ys = [p[1] for path in path_list for p in path]
    flare = max(0.0, -rounding_top, -rounding_bottom)
    prism = PyShape(
        sdf_fn,
        [min(xs) - flare, min(ys) - flare, 0],
        [max(xs) + flare, max(ys) + flare, height],
        res,
    )
    if flare:
        # A flare adds material *outside* the outline, so the outline's points no longer bound the
        # solid and claiming them would under-report the box. The ball the `Hull` carries is no use
        # either: the flare grows the walls and not the ends, and a ball grows both.
        return prism
    # The outline's own points, at both ends. The maximum of a linear function over a polygon is
    # attained at a vertex -- concave outlines included, since a reflex vertex only ever loses --
    # so this is the exact extreme set in every direction, and `rotate` can read a tight box off it
    # instead of transforming the corners of this one. A roundover or chamfer only removes material,
    # so the claim stays true and the box above stays the one it implies.
    return _claiming(prism, [[p[0], p[1], z] for path in path_list for p in path for z in (0.0, height)])


def _piecewise(t: LVTree, stations: "list[tuple[float, float]]") -> LVTree:
    """Return a piecewise-linear function of *t* through *stations*, as an expression.

    Written as a running sum of clamped ramps -- `v0 + sum((v[i+1] - v[i]) * clamp01(...))` -- so
    it needs no comparison operator, which libfive does not have. Exact at and between every
    station, and flat outside the first and last.

    Args:
        t: The coordinate.
        stations: ``(at, value)`` pairs in increasing order of *at*.

    Returns:
        The interpolated value.

    """
    total: LVTree = stations[0][1]
    for (at0, v0), (at1, v1) in zip(stations, stations[1:], strict=False):
        if at1 <= at0 or v1 == v0:
            continue
        total = total + (v1 - v0) * lv.min(lv.max((t - at0) / (at1 - at0), 0), 1)
    return total


def teardrop(
    height: float | None = None,
    radius: float | None = None,
    angle: float = 45,
    cap_height: float | None = None,
    radius1: float | None = None,
    radius2: float | None = None,
    diameter: float | None = None,
    diameter1: float | None = None,
    diameter2: float | None = None,
    cap_h1: float | None = None,
    cap_h2: float | None = None,
    chamfer: float = 0,
    chamfer1: float = 0,
    chamfer2: float = 0,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a teardrop shape (useful for 3-D-printable horizontal holes), as a libfive SDF: the.

    union of a circle and a "roof" of two planes meeting at the apex, tangent to the circle,
    extruded along Y for thickness `h`.

    The section's radius and its truncation height both run **piecewise-linearly** along the
    axis, which is what a chamfered end is: the CSG backend hulls a chain of cross-sections, and a
    hull's slice is the linear blend of the two it lies between. A teardrop section is convex and
    each of its three features -- the disc, the two roof planes, the cap -- has a support function
    linear in the radius and the cap height, so the blend of two of them is another one with both
    interpolated. `circum=` and `realign=` are still CSG-only: both are about *facet placement* on
    a polygon, and this backend's section is the exact curve rather than a polygon (SPEC B-9).

    Args:
        height: thickness of the teardrop (default 1)
        radius: radius of the circular part (default 1)
        angle: angle of the hat walls from the Z axis in degrees (default 45)
        cap_height: height above center to truncate the shape (default: no truncation)
        radius1: radius of the circular portion of the front end.
        radius2: radius of the circular portion of the back end.
        diameter: diameter of the circular portion.
        diameter1: diameter of the front end.
        diameter2: diameter of the back end.
        cap_h1: Truncation height at the front end, falling back to *cap_height*.
        cap_h2: Truncation height at the back end, falling back to *cap_height*.
        chamfer: Chamfer at the ends (overall/front/back): the end face is set in by this much and
            the section shrinks by it, so the end is a bevel rather than a square edge.
        chamfer1: Chamfer at the ends (overall/front/back).
        chamfer2: Chamfer at the ends (overall/front/back).
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    Examples:
        .. pythonscad-example::

            import pybosl2.sdf.shapes3d as sdf_s3d
            shape = sdf_s3d.teardrop(height=10, radius=8)
            shape.show()

    """
    length = height if height is not None else 1
    rad1 = _radius(radius1=radius1, diameter1=diameter1, radius=radius, diameter=diameter, dflt=1)
    rad2 = _radius(radius2=radius2, diameter2=diameter2, radius=radius, diameter=diameter, dflt=1)
    ang_rad = math.radians(angle)
    sin_a, cos_a = math.sin(ang_rad), math.cos(ang_rad)
    hb = length / 2
    from pybosl2._helpers import teardrop_stations

    stations = teardrop_stations(
        length,
        rad1,
        rad2,
        cap_h1 if cap_h1 is not None else cap_height,
        cap_h2 if cap_h2 is not None else cap_height,
        chamfer1 or chamfer,
        chamfer2 or chamfer,
        sin_a,
    )

    def profile_sdf(u: LVTree, v: LVTree, radius: LVTree, cap: LVTree) -> LVTree:
        circle = _lv_hypot(u, v) - radius
        right = u * sin_a + v * cos_a - radius
        left = -u * sin_a + v * cos_a - radius
        # The roof planes are only tangent to (and so only a valid boundary of) the circle
        # at v >= radius*cos_a (their tangent height); below that they cut into the disk, so
        # mask them out there and let the circle govern instead.
        roof = lv.max(right, left) + _PENALTY * lv.max(0, radius * cos_a - v)
        return lv.max(lv.min(circle, roof), v - cap)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        rad = _piecewise(y, [(at, r) for at, r, _ in stations])
        cap = _piecewise(y, [(at, c) for at, _, c in stations])
        return lv.max(profile_sdf(x, z, rad, cap), lv.abs(y) - hb)

    maxr = max(r for _, r, _ in stations)
    maxheight = max(min(c, r / sin_a) for _, r, c in stations)
    shape = PyShape(sdf_fn, [-maxr, -hb, -maxr], [maxr, hb, maxheight], res)
    offset = (
        [
            -anchor[0] * maxr,
            -anchor[1] * hb,
            -anchor[2] * maxheight if anchor[2] > 0 else -anchor[2] * maxr,
        ]
        if any(anchor)
        else [0.0, 0.0, 0.0]
    )
    return _place(shape, offset, spin, orient)


def onion(
    radius: float | None = None,
    angle: float = 45,
    cap_height: float | None = None,
    diameter: float | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return an onion-dome shape (a sphere with a conical cap), as a libfive SDF: the union of a.

    sphere and a cone tangent to it, revolved around Z.

    CAVEAT: simplified relative to pybosl2.shapes3d.onion() -- no `circum=`/`realign=` support.

    Args:
        radius: radius of the spherical portion of the bottom (default 1)
        angle: angle of the cone from vertical in degrees (default 45)
        cap_height: height above the sphere center to truncate the shape (default: no truncation)
        diameter: diameter of the spherical portion of the bottom.
        anchor: anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: Sampling resolution; ambient default when omitted (SDF backend). Omitted, the ambient
            ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    rad = _radius(radius=radius, diameter=diameter, dflt=1)
    ang_rad = math.radians(angle)
    sin_a, cos_a = math.sin(ang_rad), math.cos(ang_rad)
    v_tangent = rad * cos_a

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        rxy = _lv_hypot(x, y)
        sphere_sdf = _lv_hypot(rxy, z) - rad
        roof = rxy * sin_a + z * cos_a - rad
        roof = roof + _PENALTY * lv.max(0, v_tangent - z)
        d = lv.min(sphere_sdf, roof)
        if cap_height is not None:
            d = lv.max(d, z - cap_height)
        return d

    maxheight = rad / sin_a if cap_height is None else min(cap_height, rad / sin_a)
    shape = PyShape(sdf_fn, [-rad, -rad, -rad], [rad, rad, maxheight], res)
    shape = _symmetric(shape, (0.0, 0.0, 1.0))
    offset = (
        [
            -anchor[0] * rad,
            -anchor[1] * rad,
            -anchor[2] * maxheight if anchor[2] > 0 else -anchor[2] * rad,
        ]
        if any(anchor)
        else [0.0, 0.0, 0.0]
    )
    return _place(shape, offset, spin, orient)


def heightfield(
    data: Callable[[Any, Any], Any],
    size: Sequence[float] | None = None,
    bottom: float = -20,
    maxz: float = 99,
    res: int = 10,
) -> PyShape:
    """Return a 3-D surface from a height function, as a libfive SDF.

    CAVEAT: unlike pybosl2.shapes3d.heightfield(), `data` must be a *callable* `f(x, y) -> z`
    built from ordinary arithmetic/libfive-supported math (it gets called directly with
    libfive coordinate trees, so it becomes part of the symbolic expression) -- a 2-D array of
    height samples isn't supported, since there's no closed-form way to "look up" an arbitrary
    grid of numbers inside a libfive expression (no gather/index primitive is exposed). Use
    pybosl2.shapes3d.heightfield() for array data. `xrange=`/`yrange=`/`style=` aren't
    applicable here since there's no discrete grid to sample.

    Args:
        data:   callable (x, y) -> height, evaluated symbolically
        size:   [X,Y] size of the surface (default [100,100])
        bottom: Z coordinate for the bottom of the object (default -20)
        maxz:   maximum height to model, taller values are clamped (default 99)
        res: libfive meshing resolution passed to frep() (default 10). Omitted, the ambient ``use_defaults(res=...)``
            value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    if size is None:
        size = [100, 100]
    if not (callable(data)):
        raise Bosl2ValueError(
            "pybosl2.sdf.shapes3d.heightfield() only supports callable data -- see the CAVEAT in its docstring."
        )
    bx, by = size[0] / 2, size[1] / 2

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        height = lv.min(lv.max(data(x, y), bottom), maxz)
        top = z - height
        slab = lv.max(lv.abs(x) - bx, lv.abs(y) - by)
        return lv.max(lv.max(top, bottom - z), slab)

    shape = PyShape(sdf_fn, [-bx, -by, bottom], [bx, by, maxz], res)
    return shape


# ---------------------------------------------------------------------------
#  text
# ---------------------------------------------------------------------------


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
    orient: "Anchor | Sequence[float]" = TOP,
    em: float | None = None,
    thickness: float | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int = 10,
) -> PyShape:
    """Return 3-D extruded text as a field, with anchor/spin/orient support (SPEC PAR-1, B-10).

    The same construction as the CSG backend's `text3d`, because the part neither backend can
    derive is shared: the glyph outlines come from PythonSCAD's font engine either way (B-10),
    :func:`~pybosl2.sdf.shapes2d.text2d` assembles them into a 2-D field with each counter taken
    out of its glyph, and the field is extruded to *height* and placed. The extrusion and the
    glyphs' union are the field's own, so the result combines with surrounding SDF geometry
    instead of refusing -- which is the whole of what was missing, and why the two backends
    measure the same box to the last digit rather than to a tolerance.

    It needs `pythonscad` as much as the CSG side does, and for the same reason: a letter is a
    curve somebody else drew. What it does not need is the CSG *kernel*.

    Args:
        text: The string content.
        height: Extrusion height along Z (default 1).
        size: OpenSCAD's font size -- the em divided by 0.72 (default 10). Give this or *em*, not
            both.
        font: Font family name, resolved by the host's font engine. An unknown name does **not**
            raise: the engine substitutes, silently and differently per machine (SPEC B-10).
        halign: Horizontal alignment: ``"left"``, ``"center"``, ``"right"``; derived from
            *anchor*'s X component when omitted.
        valign: Vertical alignment: ``"top"``, ``"center"``, ``"baseline"``, ``"bottom"``; derived
            from *anchor*'s Y component when omitted.
        spacing: Relative spacing multiplier between characters (default 1.0).
        direction: Text direction: ``"ltr"``, ``"rtl"``, ``"ttb"``, ``"btt"``.
        language: Language the text is in (default ``"en"``).
        script: Script the text is in (default ``"latin"``).
        atype: What a y-centred anchor means (BOSL2 ``atype=``) --
            :attr:`~pybosl2.enums.TextAnchorType.BASELINE` sits the letters on the origin,
            :attr:`~pybosl2.enums.TextAnchorType.YCENTER` makes them straddle it. Omitted, it
            follows *center*.
        center: Centre the text on the origin -- ``anchor=CENTER`` and ``atype=YCENTER`` together,
            which is BOSL2's ``center=true`` (T152).
        anchor: Anchor point in the anchor language (default the baseline-left corner,
            ``(-1, 0, -1)``, or the centre when *center* is set). Its X and Y components choose
            *halign*/*valign* when those are not
            given, which is where the typographic half of the placement lives.
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the top towards (default UP).
        thickness: BOSL2's other name for *height*; one depth, two spellings (SPEC C-21).
        em: The em square -- the font's own size, unscaled. ``em=10`` is ``size=7.2`` (BOSL2's
            ``u_mul(em, 0.72)``); giving it beside *size* raises (SPEC D-5). It sets the anchor
            box as well, which is ``size x size x height`` as BOSL2's is.
        fn: Fragment count for the glyph outlines. Omitted, the ambient ``use_defaults(fn=...)``
            value applies.
        fa: Minimum fragment angle for the glyph outlines. Omitted, the ambient
            ``use_defaults(fa=...)`` value applies.
        fs: Minimum fragment size for the glyph outlines. Omitted, the ambient
            ``use_defaults(fs=...)`` value applies.
        res: Sampling resolution for the field. Omitted, the ambient ``use_defaults(res=...)``
            value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The extruded text as a :class:`PyShape`.

    Examples:
        .. pythonscad-example::

            from pybosl2 import text3d, use_backend

            with use_backend("sdf"):
                shape = text3d("BOSL2", size=10, height=3)
            shape.show()

    """
    # `pybosl2.sdf.shapes2d` imports this module for `PyShape`, so the 2-D side is reached from
    # inside the call (PLAN M-5). `text_placement` is the rule the CSG constructor derives its
    # alignment with, shared rather than transcribed (SPEC PAR-4).
    from pybosl2._helpers import text_depth, text_placement, text_size
    from pybosl2.sdf.shapes2d import text2d

    size = text_size(size, em)
    height = text_depth(height, thickness)

    # BOSL2's own two defaults, derived here exactly as the CSG constructor derives them -- the
    # rule is shared through `text_placement`, the two `default()`s are two lines (SPEC PAR-4).
    if atype is None:
        atype = TextAnchorType.YCENTER if center else TextAnchorType.BASELINE
    if anchor is None:
        anchor = CENTER if center else (-1, 0, -1)
    vector, horizontal, vertical = text_placement(anchor, halign, valign, atype)
    flat = text2d(
        text,
        size=size,
        font=font,
        halign=horizontal,
        valign=vertical,
        spacing=spacing,
        direction=direction,
        language=language,
        script=script,
        fn=fn,
        fa=fa,
        fs=fs,
        res=res,
    )
    shape = flat.linear_extrude(height=height, center=True, res=res)
    offset = _anchor_offset_box3([size, size, height], [0, 0, vector[2]])
    return _place(shape, offset, spin, orient)


def lofted_prism(
    sections: "Sequence[Sequence[Sequence[float]]]",
    heights: "Sequence[float]",
    *,
    res: int = 10,
) -> PyShape:
    """Return the solid between stacked 2-D sections as a field (SPEC PAR-1).

    The loft T14 recorded as needing a new primitive: *"a lofted prism whose cross-section is
    interpolated per point from tree-valued vertices"*. A field reads it the way it reads every
    other loft in this module -- recover which station a point belongs to, then undo that station's
    transform -- except that here the sections are related by no transform at all, so what is
    recovered is the **interpolation parameter** and the section itself is rebuilt at it:

    * the station comes from ``z``, clamped to each interval, because the sections are parallel and
      stacked along it;
    * each vertex of the section is the linear interpolation of the two rings' corresponding
      vertices, which makes every coordinate an expression rather than a number;
    * the section's own field is the decomposition `pybosl2.sdf.paths` already uses for a fixed
      outline -- its convex hull minus the pockets between hull and boundary -- emitted against
      those expressions (`_decomposition_plan`), so a concave section is handled exactly and
      without the branch cut a winding-number test would put on the boundary.

    Every vertex must correspond across sections, which is what makes the interpolation meaningful:
    the rings carry equal counts, and a vertex that disappears between two rings is given as a
    duplicate of the one it merges into. That is the ruled surface the CSG side triangulates, so
    the two agree to the digit rather than to a tolerance.

    Args:
        sections: one closed ring of ``[x, y]`` points per station, all the same length, each with
            at least three points.
        heights: each section's ``z``, strictly increasing and the same length as *sections*. The
            solid is built *where those heights put it*, as the rest of the extrusion family is
            (``linear_extrude`` runs from 0 to its height): the sections carry coordinates, so
            moving them under the caller would be answering a question they did not ask.
        res: the sampling resolution. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The lofted solid.

    Raises:
        Bosl2ValueError: If there are fewer than two sections, their vertex counts differ, a
            section has fewer than three points, or the heights do not increase.

    """
    from pybosl2._helpers import plan_lofted_prism

    plan_rings, levels, reference = plan_lofted_prism(sections, heights)
    # The decomposition is decided on the reference section -- the one with the most distinct
    # vertices -- because a ring where vertices have merged understates the shape: a rail's end
    # ring has its two chamfer vertices collapsed, `_is_convex` sees a convex polygon there, and a
    # plan taken from it is the section's convex hull. That fills the V-groove, measured: the notch
    # read 2.44 inside the material and a mesh vertex sat 1.05 outside the field (T154).
    plan = _decomposition_plan(np.asarray(plan_rings[reference]), list(range(len(plan_rings[reference]))))
    floor = 1e-9 * max(1.0, max(abs(c) for ring in plan_rings for point in ring for c in point))

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        chunks: list[LVTree] = []
        for i in range(len(plan_rings) - 1):
            low, high = levels[i], levels[i + 1]
            fraction = lv.min(lv.max((z - low) / (high - low), 0.0), 1.0)
            corners = [
                (
                    a[0] + (b[0] - a[0]) * fraction,
                    a[1] + (b[1] - a[1]) * fraction,
                )
                for a, b in zip(plan_rings[i], plan_rings[i + 1], strict=True)
            ]
            section = _piece_sdf_trees(x, y, corners, plan, floor)
            chunks.append(lv.max(section, lv.max(low - z, z - high)))
        return _balanced(lv.min, chunks)  # SPEC B-11: a balanced fold, not a chain

    xs = [p[0] for ring in plan_rings for p in ring]
    ys = [p[1] for ring in plan_rings for p in ring]
    return PyShape(sdf_fn, [min(xs), min(ys), levels[0]], [max(xs), max(ys), levels[-1]], res)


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
    res: int,
) -> "PyShape2D":
    """Return one character of a `path_text` string as a 2-D field, centred on its pen.

    The alignment is fixed rather than a parameter: `path_text` places every letter itself, from
    the layout `plan_path_text` computed, so a typographic placement must not move it as well. The
    shift by half the advance is what puts the glyph's own centre at the point the layout chose.
    The CSG backend's `_path_glyph` does the same thing to a native (SPEC PAR-4).

    Args:
        place: The character and its advance, from :func:`pybosl2._helpers.plan_path_text`.
        size: The resolved font size.
        font: Font family name, resolved by the host's font engine (SPEC B-10).
        language: Language code handed to the font engine.
        script: Script code handed to the font engine.
        fn: Fragment count for the glyph outlines.
        fa: Minimum fragment angle for the glyph outlines.
        fs: Minimum fragment size for the glyph outlines.
        res: Sampling resolution for the field.

    Returns:
        The glyph as a 2-D field.

    """
    from pybosl2.sdf.shapes2d import text2d

    return text2d(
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
        res=res,
    ).translate([-place.advance / 2.0, 0])


def path_text(
    path: "Path2D | Path3D",
    text: str,
    font: str = "Liberation Sans",
    size: float = 10,
    thickness: float | None = None,
    lettersize: "float | Sequence[float] | None" = None,
    offset: float = 0,
    reverse: bool = False,
    normal: "Sequence[float] | Sequence[Sequence[float]] | None" = None,
    top: "Sequence[float] | Sequence[Sequence[float]] | None" = None,
    *,
    center: bool = False,
    textmetrics: bool = False,
    kern: "float | Sequence[float]" = 0,
    language: str = "en",
    script: str = "latin",
    height: float | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int = 10,
) -> "PyShape | PyShape2D":
    """Place text characters along *path* as a field (SPEC PAR-1, B-10).

    A 3-D *path* gives extruded letters (a :class:`PyShape`); a 2-D *path* gives flat ones (a
    :class:`~pybosl2.sdf.shapes2d.PyShape2D`), matching BOSL2 and matching the CSG constructor,
    where a 2-D path yields 2-D geometry.

    The same construction as the CSG backend's `path_text`, and almost none of it is this
    backend's: where each letter goes is a question about a path, and a path is backend-neutral.
    :func:`pybosl2._helpers.plan_path_text` answers it once for both backends -- cut the path at
    each glyph's running centre, read the tangent and normal there, complete a frame from them --
    and what is left here is making a glyph and extruding it (SPEC PAR-4).

    The letters are the field's own union, so the result combines with surrounding SDF geometry
    instead of refusing. Like every text constructor it needs `pythonscad` for the font, on either
    backend, and both of the questions it asks the engine -- the outline and the advance width --
    go through `pybosl2/sdf/shapes2d.py` (B-10).

    Args:
        path: The path to place the text on: a ``Path2D`` (flat letters), a ``Path3D`` (extruded),
            or the raw points of either.
        text: The string to place.
        font: Font family name, resolved by the host's font engine. An unknown name does **not**
            raise: the engine substitutes, silently and differently per machine (SPEC B-10).
        size: Font size, one number for the whole string (default 10).
        thickness: Letter depth; not allowed with a 2-D path. ``None`` means 1.
        height: BOSL2's other name for *thickness*; one depth, two spellings (SPEC C-21).
        lettersize: One width for every letter, or one per letter. Omitted, *textmetrics* measures
            them from the font, and with neither the call raises naming both ways out.
        offset: Distance to shift the letters "up" towards the reader (3-D paths only).
        reverse: Reverse the letters (3-D paths only).
        normal: Direction(s) pointing towards the reader (3-D paths only).
        top: Direction(s) pointing towards the top of the text.
        center: Centre the text on the path instead of starting at its first point.
        textmetrics: Measure the letter widths from the font when *lettersize* is not given
            (:func:`~pybosl2.sdf.shapes2d.letter_advances`).
        kern: One adjustment between every pair of letters, or one per gap.
        language: Language the text is in (default ``"en"``), handed to the font engine per glyph.
        script: Script the text is in (default ``"latin"``), handed to the font engine per glyph.
        fn: Fragment count for the glyph outlines. Omitted, the ambient ``use_defaults(fn=...)``
            value applies.
        fa: Minimum fragment angle for the glyph outlines. Omitted, the ambient
            ``use_defaults(fa=...)`` value applies.
        fs: Minimum fragment size for the glyph outlines. Omitted, the ambient
            ``use_defaults(fs=...)`` value applies.
        res: Sampling resolution for the field. Omitted, the ambient ``use_defaults(res=...)``
            value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The letters as a :class:`PyShape` for a 3-D path, or a
        :class:`~pybosl2.sdf.shapes2d.PyShape2D` for a 2-D one.

    Examples:
        .. pythonscad-example::

            from pybosl2 import Path3D, path_text, use_backend

            with use_backend("sdf"):
                arc = Path3D([[0, 0, 0], [40, 0, 10], [80, 0, 0]])
                shape = path_text(arc, "BOSL2", size=10, thickness=2, textmetrics=True)
            shape.show()

    """
    # `pybosl2.sdf.shapes2d` imports this module for `PyShape`, so the 2-D side is reached from
    # inside the call (PLAN M-5); `_helpers` imports the shape packages back, so it is the same
    # kind of cycle.
    from pybosl2._helpers import plan_path_text, text_depth
    from pybosl2.sdf.shapes2d import PyShape2D, letter_advances

    # Two names for one depth (SPEC C-21): BOSL2 takes `thickness`, `height` and `h` here and
    # collapses them. `None` is not a default of 1 -- it means "do not extrude", which a 2-D
    # path requires -- so the shared resolver runs only when one of the two was given.
    thickness = None if height is None and thickness is None else text_depth(height, thickness)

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
        advances=(lambda: letter_advances(text, font=font, size=size)) if textmetrics else None,
    )

    glyphs = [
        _path_glyph(place, size=size, font=font, language=language, script=script, fn=fn, fa=fa, fs=fs, res=res)
        for place in placements
    ]
    # The n-ary union rather than a `|` fold: both flatten into a balanced tree, which is what
    # keeps a long string's evaluation depth at log2(n) (SPEC B-11). Branching before the union
    # rather than inside the loop, so each list holds one kind of shape and the dimension of the
    # result is a fact about the code rather than something a reader has to trace.
    if dim == 2:
        return PyShape2D.union(
            [
                glyph.multmatrix(place.matrix).translate(place.point)
                for glyph, place in zip(glyphs, placements, strict=True)
            ]
        )
    return PyShape.union(
        *[
            glyph.linear_extrude(height=depth, res=res)
            .translate([0.0, 0.0, offset - depth / 2.0])
            .multmatrix(place.matrix)
            .translate(place.point)
            for glyph, place in zip(glyphs, placements, strict=True)
        ]
    )


# ---------------------------------------------------------------------------
#  regular-prism family
# ---------------------------------------------------------------------------


def _shear_bounds(
    shape: PyShape, corners: "list[list[float]]", shift: list[float], length: float, treatment: float
) -> PyShape:
    """Return *shape* with a box measured from its sheared silhouette rather than its corner box.

    `multmatrix` recomputes the box as the transform of the *old box*, which for a shear is the
    old box's own corners carried along -- correct for a plain prism, and too wide for one whose
    rims are treated. A rounded prism does not reach its full radius at the end faces, and those
    are exactly the points the shear carries furthest: a 6-sided prism of radius 5 with a 1mm rim
    rounding and `shift=[4, 0]` is 13.2 wide, and the corner box says 14.

    A loose box is safe -- it contains the solid, and an SDF's box is the domain it is meshed over
    -- but PAR-5 asks the two backends to agree on `bounds()`, and 14 against 13.2 is a
    disagreement whatever its direction. The widest ring is at the end of the treatment rather
    than at the end face, so both are offered as candidates and the wider wins.

    Args:
        shape: The sheared prism.
        corners: The unsheared hull points, at both end planes.
        shift: The ``[X, Y]`` offset between the ends.
        length: Length along the axis.
        treatment: The largest rim rounding or chamfer, which is how far the end faces are drawn in.

    Returns:
        The prism with a tighter box. The field is untouched.

    """
    inset = min(abs(treatment), length / 2)
    rings: list[list[float]] = []
    for point in corners:
        z = point[2]
        near = length / 2 - inset if z > 0 else -(length / 2 - inset)
        rings.append([point[0], point[1], near])
        if inset:
            pulled = 1.0 - inset / max(math.hypot(point[0], point[1]), 1e-12)
            rings.append([point[0] * pulled, point[1] * pulled, z])
    sheared = [[p[0] + shift[0] * p[2] / length, p[1] + shift[1] * p[2] / length, p[2]] for p in rings]
    mn = [min(p[i] for p in sheared) for i in range(3)]
    mx = [max(p[i] for p in sheared) for i in range(3)]
    return PyShape(shape._sdf_fn, mn, mx, shape.res)


def regular_prism(
    num_sides: int = 6,
    height: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    outer_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_radius: float | None = None,
    inner_diameter: float | None = None,
    side: float | None = None,
    length: float | None = None,
    radius1: float | None = None,
    radius2: float | None = None,
    rounding: float | None = None,
    rounding1: float | None = None,
    rounding2: float | None = None,
    chamfer: float | None = None,
    chamfer1: float | None = None,
    chamfer2: float | None = None,
    shift: Sequence[float] | None = None,
    realign: bool = False,
    center: bool | None = None,
    anchor: "Anchor | Sequence[float]" = CENTER,
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = TOP,
    res: int = 10,
) -> PyShape:
    """Return a regular num_sides-gon prism (equilateral, equiangular cross-section), as a libfive SDF.

    Built on polygon_prism(). Mirrors pybosl2.shapes3d.regular_prism().

    Size is controlled by one of the radius/diameter/side parameters, in BOSL2 priority order:
    inner_radius/inner_diameter > outer_radius/outer_diameter > r/d > side.  The ``or``/``outer_radius``
    keyword collision with the Python keyword ``or`` is resolved as ``outer_radius`` here.

    Args:
        num_sides:                    number of sides (default 6)
        height:                       prism height (default 1)
        length:                       prism height (default 1)
        radius:                       radius to the vertices
        diameter:                     diameter to the vertices
        outer_radius:                 outer radius (BOSL2 ``or``)
        outer_diameter:               outer diameter
        inner_radius:                 inner radius (apothem to face centres)
        inner_diameter:               inner diameter
        side:                         length of each side
        shift: [X,Y] offset between the two ends, sheared about the mid-plane -- the bottom
            moves by half of it and the top by the other half, as `cyl` does and unlike
            `prismoid`, which moves only its top.
        realign:                      rotate so a face centre (not vertex) faces +X (default False)
        center: If given, overrides ``anchor``: True centres the shape on the origin, False sits
            it on BOTTOM (SPEC B2-3).
        anchor:                       anchor point (default CENTER)
        spin: Z-axis rotation in degrees, applied after anchoring.
        orient: Direction to rotate the shape's top towards, applied last.
        res: meshing resolution (default 10). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
        radius1: Bottom circumradius, for a tapered prism.
        radius2: Top circumradius, for a tapered prism.
        rounding: End rounding radius, applied to both ends.
        rounding1: End rounding radius at the bottom, instead of *rounding*.
        rounding2: End rounding radius at the top, instead of *rounding*.
        chamfer: End chamfer size, applied to both ends.
        chamfer1: End chamfer size at the bottom, instead of *chamfer*.
        chamfer2: End chamfer size at the top, instead of *chamfer*.

    """
    anchor = resolve_center_anchor(center=center, anchor=anchor, centred=CENTER, uncentred=BOTTOM)
    import math as _m

    length = length if length is not None else (height if height is not None else 1)
    sc = 1 / _m.cos(_m.radians(180.0 / num_sides))
    ir_s = inner_radius * sc if inner_radius is not None else None
    id_s = inner_diameter * sc if inner_diameter is not None else None
    side_s = side / 2 / _m.sin(_m.radians(180.0 / num_sides)) if side is not None else None
    rad = _pick_radius(
        radius1=ir_s,
        diameter1=id_s,
        radius2=outer_radius,
        diameter2=outer_diameter,
        radius=radius,
        diameter=diameter,
        dflt=side_s,
    )
    if rad is None and (radius1 is not None or radius2 is not None):
        # A tapered prism is sized by its ends, so the wider one stands in for the overall radius.
        rad = max(v for v in (radius1, radius2) if v is not None)
    if rad is None:
        raise Bosl2ValueError(
            "regular_prism(): need one of r, d, outer_radius, outer_diameter, inner_radius, inner_diameter, or side."
        )

    r1v = rounding1 if rounding1 is not None else (rounding if rounding is not None else 0.0)
    r2v = rounding2 if rounding2 is not None else (rounding if rounding is not None else 0.0)
    c1v = chamfer1 if chamfer1 is not None else (chamfer if chamfer is not None else 0.0)
    c2v = chamfer2 if chamfer2 is not None else (chamfer if chamfer is not None else 0.0)

    pts = [[_m.cos(2 * _m.pi * i / num_sides) * rad, _m.sin(2 * _m.pi * i / num_sides) * rad] for i in range(num_sides)]
    if realign:
        pts = [
            [
                p[0] * _m.cos(-_m.pi / num_sides) - p[1] * _m.sin(-_m.pi / num_sides),
                p[0] * _m.sin(-_m.pi / num_sides) + p[1] * _m.cos(-_m.pi / num_sides),
            ]
            for p in pts
        ]

    if radius1 is not None or radius2 is not None:
        # A tapered prism: the cross-section scales with height, the way the box prismoid tapers.
        bottom = radius1 if radius1 is not None else rad
        top = radius2 if radius2 is not None else rad
        if any(v for v in (r1v, r2v, c1v, c2v)):
            raise Bosl2ValueError(
                "regular_prism(): a tapered prism (radius1=/radius2=) cannot also take rim "
                "rounding or chamfer here; build it on the csg backend for that."
            )
        base = [[p[0] / rad * bottom, p[1] / rad * bottom] for p in pts]
        prism = tapered_polygon_prism(Path2D(base), length, 1.0, top / bottom, res=res)
    else:
        prism = polygon_prism(
            Path2D(pts),
            length,
            rounding_top=r2v,
            rounding_bottom=r1v,
            chamfer_top=c2v,
            chamfer_bottom=c1v,
            res=res,
        )
    # polygon_prism() sits on z=0, but the anchor offset below is computed from a hull centred on
    # it, so the prism has to be centred first. Without this every anchor came out half a height
    # too high -- anchor=CENTER put the prism entirely above the origin, and anchor=TOP put it
    # where CENTER belonged. The CSG twin anchors correctly, so the same call placed the shape
    # differently on the two backends (SPEC B-3).
    prism = prism.translate([0.0, 0.0, -length / 2])
    if shift is not None and (shift[0] or shift[1]):
        # The same 4x4 the CSG backend applies, to a shape in the same frame -- so this is not a
        # port of the shear, it is the shear. `regular_prism` takes it about the **mid-plane**
        # (the bottom moves by -shift/2 and the top by +shift/2), which is `cyl`'s convention and
        # not `prismoid`'s; BOSL2 uses both, and the only way to know which is to read the matrix.
        prism = prism.multmatrix(
            [
                [1, 0, shift[0] / length, 0],
                [0, 1, shift[1] / length, 0],
                [0, 0, 1, 0],
                [0, 0, 0, 1],
            ]
        )
    widest = max(radius1 if radius1 is not None else rad, radius2 if radius2 is not None else rad) / rad
    hull = [[p[0] * widest, p[1] * widest] for p in pts]
    corners = [[p[0], p[1], -length / 2] for p in hull] + [[p[0], p[1], length / 2] for p in hull]
    # Anchored on the **circumscribed cylinder**, not on the polygon, and *unsheared* -- because
    # that is what the CSG backend does: `_anchor_offset_cyl(rad1, rad2, prism_len, use_anchor)`,
    # with the circumradius and no shift in it. This measured the polygon hull until T48, so
    # `regular_prism(sides=6, anchor=BACK)` came out 0.67mm apart on the two backends: a hexagon
    # reaches its circumradius towards a vertex and less towards a face, and BOSL2 anchors a
    # regular prism the way it anchors the cylinder it is cut from (SPEC B2-3, PAR-5).
    offset = _anchor_offset_cyl(
        radius1 if radius1 is not None else rad,
        radius2 if radius2 is not None else rad,
        length,
        anchor,
    )
    if shift is not None and (shift[0] or shift[1]):
        prism = _shear_bounds(prism, corners, list(shift), length, max(r1v, r2v, c1v, c2v))
    return _place(prism, offset, spin, orient)


# ---------------------------------------------------------------------------
# Sweeping a 2-D profile along a 3-D path, as a libfive SDF
# ---------------------------------------------------------------------------


def _swept_outline_box(points: "Sequence[Sequence[float]]", span: float) -> "tuple[list[float], list[float]]":
    """The XY box an outline covers while turning through *span* radians about the origin.

    Not the disc of its circumradius, which would be correct and wasteful: a 20 x 2 blade's
    circumradius is 10.05, so the disc claims 20.10 x 20.10 at every angle while a 30-degree turn
    of it reaches 20.19 x 11.82. (At a quarter turn the two agree, because by then the blade's own
    tip has swept through 90 degrees and the envelope really is square -- which is why the cheap
    answer looks right until a small twist is measured.) Sampled at a quarter of a degree and then
    widened by that sampling error, so the box stays a **superset** -- `frep()`'s octree clips
    anything outside the domain, so under-reporting loses geometry while over-reporting only costs
    resolution.

    Args:
        points: The outline's points.
        span: The signed angle, in radians, the outline turns through.

    Returns:
        The ``([x, y] low, [x, y] high)`` corners.

    """
    corners = np.asarray(points, dtype=float)
    # A turn of more than a full revolution sweeps the same envelope as one revolution, so the
    # sampling is capped there -- a worm turns 917 degrees and would otherwise sample 3,669 angles
    # to describe the circle the first 360 of them have already closed.
    span = math.copysign(min(abs(span), 2 * math.pi), span)
    steps = max(2, int(math.degrees(abs(span)) * 4) + 1)
    turned = np.concatenate(
        [
            np.stack(
                [
                    corners[:, 0] * math.cos(a) - corners[:, 1] * math.sin(a),
                    corners[:, 0] * math.sin(a) + corners[:, 1] * math.cos(a),
                ],
                axis=1,
            )
            for a in np.linspace(0.0, span, steps)
        ]
    )
    slack = float(np.hypot(corners[:, 0], corners[:, 1]).max()) * math.radians(0.25)
    return (
        [float(turned[:, 0].min()) - slack, float(turned[:, 1].min()) - slack],
        [float(turned[:, 0].max()) + slack, float(turned[:, 1].max()) + slack],
    )


def twisted_polygon_prism(
    paths: "Path2D | Sequence[Path2D]",
    height: float,
    twist: float,
    center: bool = False,
    res: int = 10,
) -> PyShape:
    """Extrude SIMPLE polygons while turning them about Z -- `linear_extrude(twist=)` as a field.

    T14 recorded this as the one extrusion option a field could not express: *"a helical gear still
    refuses, on `linear_extrude(twist=)`, which a constant-cross-section prism genuinely cannot
    express"*. The premise is the mistake -- the cross-section does not have to be constant for the
    field to be exact. A twisted prism contains ``(x, y, z)`` exactly when the outline contains the
    point turned **back** by the twist accumulated at that height, so reading the outline's own 2-D
    field at ``(x cos t + y sin t, -x sin t + y cos t)`` with ``t`` linear in ``z`` is the solid
    itself, not an approximation of it. Checked against the meshed extrusion at its own vertices --
    a square and a ten-point star at 90, 180 and 360 degrees of twist -- where every vertex reads
    exactly 0.0, and the opposite sign reads 1.0 to 1.66 outside, so the comparison discriminates
    (T142).

    The sign follows OpenSCAD's: a positive `twist` turns the top face clockwise seen from above,
    which is the convention the meshed extruder and BOSL2 both use.

    As everywhere else in this module the **zero set** is exact while the *value* is the outline's
    2-D distance read in the turned frame, which is shorter than the true 3-D distance to a helical
    surface -- the same trade :func:`spiral_sweep` documents. Rim treatments are not available with
    a twist: a roundover is offset along the surface normal, and the normal of a twisted wall is not
    the outline's.

    Args:
        paths: One outline, or a list of NON-OVERLAPPING outlines (min/union-combined).
        height: Height of the extrusion.
        twist: Total rotation in degrees from the bottom face to the top.
        center: Centre the prism on z=0 rather than standing it on z=0.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The twisted prism.

    Raises:
        ValueError: If height is not positive or an outline has fewer than 3 points.

    """
    if not (height > 0):
        raise Bosl2ValueError(f"twisted_polygon_prism(): height must be positive, got {height}")
    outlines = [
        [[float(x), float(y)] for x, y in as_points(require_path(p, "paths", "twisted_polygon_prism", Path2D))]
        for p in (paths if isinstance(paths, (list, tuple)) else [paths])
    ]
    for outline in outlines:
        if not (len(outline) >= 3):
            raise Bosl2ValueError(f"twisted_polygon_prism(): an outline needs at least 3 points, got {len(outline)}")
    bottom = -height / 2.0 if center else 0.0
    # Negative because OpenSCAD's `twist` turns the top face *clockwise* seen from above, which is
    # the negative direction for every angle elsewhere in this module.
    rate = -math.radians(twist) / height

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        t = rate * (z - bottom)
        ca, sa = lv.cos(t), lv.sin(t)
        # The query point turned *back* by the twist at this height, so the fixed outline is read
        # in the frame the material at `z` was rotated into.
        u, v = ca * x + sa * y, ca * y - sa * x
        d2d = None
        for outline in outlines:
            d = _polygon_sdf_xy(u, v, outline)
            d2d = d if d2d is None else lv.min(d2d, d)
        return lv.max(cast("LVTree", d2d), lv.max(z - (bottom + height), bottom - z))

    low, high = _swept_outline_box([p for outline in outlines for p in outline], rate * height)
    return PyShape(sdf_fn, [*low, bottom], [*high, bottom + height], res)


def _sweep_stations(
    transforms: "Sequence[Sequence[Sequence[float]]]",
) -> list[tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...], tuple[float, ...], float, float]]:
    """Unpack a 4x4 station list into ``(origin, u axis, v axis, tangent, back reach, forward reach)``.

    A station's local x carries the profile's ``u``, its local y carries ``v`` and its local z is
    the direction the sweep runs -- the convention :meth:`Sweepable.path_sweep` places its cross
    sections with, which is where these matrices come from.

    The two reaches are how far each cross-section extends along its own tangent. Interior stations
    reach 0.6 of the way into each neighbouring segment, so consecutive slabs always overlap and
    the union has no gap even where the path curves; the two ends reach 0 on the outward side, so
    the sweep stops exactly at the path's endpoints rather than overshooting.

    Args:
        transforms: One 4x4 matrix per station, as ``path_sweep_transforms()`` returns them.

    Returns:
        One tuple per station.

    Raises:
        ValueError: if the list is not 4x4 matrices, has fewer than two stations, or carries a
            station that is not a rigid motion.

    """
    mats = np.asarray(transforms, dtype=float)
    if mats.ndim != 3 or mats.shape[1:] != (4, 4):
        raise Bosl2ValueError(
            f"sweep stations must be a list of 4x4 matrices, got an array of shape {list(mats.shape)}"
        )
    if len(mats) < 2:
        raise Bosl2ValueError(f"a sweep needs at least 2 stations, got {len(mats)}")
    rot, origin = mats[:, :3, :3], mats[:, :3, 3]
    # The field reads a station by projecting onto its axes, which is the inverse of the station's
    # rotation only while that rotation is orthonormal. A scaled station is not, and would read as
    # a silently distorted cross-section, so it is refused here rather than approximated.
    drift = float(np.abs(np.einsum("nij,nik->njk", rot, rot) - np.eye(3)).max())
    if drift > 1e-9:
        raise Bosl2ValueError(
            f"a sweep station is not a rigid motion -- it departs from orthonormal by {drift:.3g}. "
            f"A scaled cross-section has no closed-form distance field; sweep it on the csg backend."
        )
    seg = np.linalg.norm(np.diff(origin, axis=0), axis=1)
    back = np.concatenate(([0.0], 0.6 * seg))
    fwd = np.concatenate((0.6 * seg, [0.0]))
    return [
        (
            tuple(origin[i]),
            tuple(rot[i, :, 0]),
            tuple(rot[i, :, 1]),
            tuple(rot[i, :, 2]),
            float(back[i]),
            float(fwd[i]),
        )
        for i in range(len(mats))
    ]


def swept_profile(profile: "Path2D", transforms: "Sequence[Sequence[Sequence[float]]]", res: int = 12) -> PyShape:
    """Place a 2-D `profile` at each 4x4 station in `transforms` and union the cross-sections.

    This is the primitive every profile-along-path solid on this backend is built from, and it takes
    the **stations** rather than the path on purpose. The backend used to walk the path and build
    its own rotation-minimizing frames, which is the same algorithm :func:`~pybosl2.skin._path_sweep`
    runs -- and the two nonetheless disagreed, by a 90-degree roll on a straight route and by no
    rigid motion at all on a bent one, because the two walks differ in their end tangents, their
    seed normal, their closing-twist correction and which in-plane axis carries ``u``. Taking the
    stations leaves nothing for them to disagree about: there is one frame implementation in the
    library now, and every vertex of the meshed sweep is a point of a cross-section placed here
    (T142; see `tests/test_the_two_sweeps_agree.py` for what the second implementation cost).

    The solid is the union (``min``) of the oriented cross-sections, each clipped to a slab along
    its own tangent -- see :func:`_sweep_stations` for the reaches. A union of exact fields is
    exact, so this is a true signed-distance field: it can be ``.round()``/``.chamfer()``ed, meshed
    at any resolution, or combined with the other backend's solids via ``.to_csg()``. Denser
    stations give a smoother lateral surface, which is how the sweep converges.

    `profile` may be any SIMPLE polygon -- convex OR concave, through :func:`_polygon_sdf_xy`'s
    convex-deficiency decomposition, the same one :func:`polygon_prism` uses.

    Args:
        profile: The cross-section to sweep, as ``[u, v]`` points.
        transforms: One 4x4 matrix per station, as ``path_sweep_transforms()`` returns them.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The swept solid.

    Raises:
        ValueError: if the profile has fewer than 3 points, or `transforms` is not a usable
            station list (see :func:`_sweep_stations`).

    """
    prof = as_points(require_path(profile, "profile", "swept_profile", Path2D))
    if not (len(prof) >= 3):
        raise Bosl2ValueError("sweep profile needs at least 3 points")
    stations = _sweep_stations(transforms)
    # The concave-safe decomposition depends only on the profile, so its winding is normalised once
    # here rather than re-derived inside _polygon_sdf_xy at every station.
    prof_ccw = _ccw(prof)

    def sdf_fn(x: LVTree, y: LVTree, z: LVTree) -> LVTree:
        total = None
        for (cx, cy, cz), (ux, uy, uz), (vx, vy, vz), (tx, ty, tz), eb, ef in stations:
            dx, dy, dz = x - cx, y - cy, z - cz
            u = ux * dx + uy * dy + uz * dz
            v = vx * dx + vy * dy + vz * dz
            w = tx * dx + ty * dy + tz * dz
            # cross-section SDF in the station's (u, v) plane -- concave-safe decomposition --
            # intersected with the signed distance to the tangent interval [-eb, ef]
            slab = lv.max(_convex_deficiency_sdf(u, v, prof_ccw), lv.max((-eb) - w, w - ef))
            total = slab if total is None else lv.min(total, slab)
        return total

    # Bounds: the profile's bounding-box corners placed in each station's frame and extended along
    # its tangent. Using the bbox corners rather than the exact vertices deliberately leaves a
    # little slack around a convex outline -- frep()'s octree needs the surface strictly *inside*
    # the sampled domain to see a sign change (see PyShape.mesh).
    umin, umax = float(prof[:, 0].min()), float(prof[:, 0].max())
    vmin, vmax = float(prof[:, 1].min()), float(prof[:, 1].max())
    world = []
    for origin, uax, vax, tan, eb, ef in stations:
        for cu in (umin, umax):
            for cv in (vmin, vmax):
                base = np.asarray(origin) + cu * np.asarray(uax) + cv * np.asarray(vax)
                world.append(base + ef * np.asarray(tan))
                world.append(base - eb * np.asarray(tan))
    corners = np.asarray(world)
    return PyShape(sdf_fn, corners.min(axis=0).tolist(), corners.max(axis=0).tolist(), res)


def path_sweep(
    profile: "Path2D",
    path: "Path2D | Path3D",
    res: int = 12,
    twist: float = 0.0,
    closed: bool = False,
) -> PyShape:
    """Sweep a 2-D `profile` along a 3-D `path`, as a libfive SDF.

    The stations come from :meth:`~pybosl2.skin.Sweepable.path_sweep_transforms` -- the same frames
    the meshed sweep places its cross sections with -- and the field is built from them by
    :func:`swept_profile`. So this builds the *same solid* the façade's ``path_sweep`` builds,
    which it did not before T142.

    Args:
        profile: The cross-section to sweep, as ``[u, v]`` points.
        path: The path to sweep it along. A 2-D path is lifted to ``z = 0``.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
        twist: Total twist in degrees applied along the sweep.
        closed: Sweep the path as a loop, joining its two ends.

    Returns:
        The swept solid.

    Raises:
        ValueError: if the profile has fewer than 3 points or the path has fewer than 2.

    """
    from pybosl2.skin import _path_sweep

    stations = _path_sweep(profile, path, twist=twist, closed=closed, transforms=True)
    return swept_profile(profile, cast("Sequence[Sequence[Sequence[float]]]", stations), res=res)


def bezier_sweep(
    profile: "Path2D",
    control_points: "Path2D | Path3D",
    splinesteps: int = 24,
    res: int = 12,
    twist: float = 0.0,
) -> PyShape:
    """Sweep a 2-D `profile` (convex or concave) along a 3-D Bezier curve, as a libfive SDF.

    `control_points` are the Bezier control points (any degree). The curve is generated with
    pybosl2's canonical :class:`pybosl2.beziers.Bezier` (``splinesteps`` segments) and swept by
    :func:`path_sweep`, so bezier generation and the signed-distance sweep compose directly::

        from pybosl2.sdf.shapes3d import bezier_sweep
        circle = [[2 * math.cos(t), 2 * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
        tube = bezier_sweep(circle, [[0, 0, 0], [0, 0, 20], [25, 12, 15], [30, 4, 6]])

    Args:
        profile: The cross-section to sweep.
        control_points: Control points of the bezier the profile follows.
        splinesteps: How many segments the bezier is flattened into.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
        twist: Total twist in degrees applied along the sweep.

    """
    from pybosl2.beziers import Bezier

    curve = Bezier(require_path(control_points, "control_points", "bezier_sweep")).curve(splinesteps=splinesteps)
    return path_sweep(profile, curve, res=res, twist=twist)


def stroke_3d(
    path: "PathLike",
    width: float = 1,
    closed: bool | None = None,
    endcap1: CapSpec | None = None,
    endcap2: CapSpec | None = None,
) -> PyShape:
    """3-D stroke for the SDF backend: a tube along *path* built from native SDF cylinders and spheres.

    Unlike the CSG stroke, this does NOT use ``rotate_extrude`` — it builds each segment as a
    Z-axis cylinder oriented along the path via ``multmatrix``, with spheres at joints and
    (for round caps) at the ends.  Fancy endcaps (arrow, diamond, etc.) are rejected with
    ``UnsupportedByBackendError`` since they require ``rotate_extrude``.

    Args:
        path: A point list or Path3D object.
        width: Tube diameter.
        closed: True to close the path loop.
        endcap1: Cap Spec for the start.
        endcap2: Cap Spec for the end.

    Returns:
        A :class:`PyShape` union of the tube segments.

    """
    import numpy as np

    from pybosl2._helpers import rot_from_to4
    from pybosl2.caps import CapSpec, CapType

    pts = [list(map(float, p)) for p in path]
    if not (len(pts) >= 2):
        raise Bosl2ValueError("stroke_3d: need at least 2 points.")
    is_closed = closed if closed is not None else getattr(path, "closed", False)
    ec1 = endcap1 if endcap1 is not None else CapSpec(cap_type=CapType.ROUND)
    ec2 = endcap2 if endcap2 is not None else CapSpec(cap_type=CapType.ROUND)

    radius = width / 2
    shapes: list[PyShape] = []
    sides = len(pts)

    for i in range(sides) if is_closed else range(sides - 1):
        a = np.asarray(pts[i], dtype=float)
        b = np.asarray(pts[(i + 1) % sides], dtype=float)
        d = b - a
        seg_len = float(np.linalg.norm(d))
        if seg_len < 1e-9:
            continue
        mid = (a + b) / 2
        seg = cylinder(length=seg_len, radius=radius, center=True)
        rot = rot_from_to4([0, 0, 1], d)
        rot[:3, 3] = mid
        shapes.append(seg.multmatrix(rot))

    for i in range(sides) if is_closed else range(1, sides - 1):
        shapes.append(sphere(radius=radius).translate(pts[i]))

    if not is_closed and sides >= 2:
        caps = [(ec1, pts[0], pts[1]), (ec2, pts[-1], pts[-2])]
        for cap, end, _ref in caps:
            if cap.cap_type in (CapType.NONE, CapType.BUTT):
                continue
            if cap.cap_type == CapType.ROUND:
                shapes.append(sphere(radius=radius).translate(end))
                continue
            if cap.cap_type == CapType.DOT:
                shapes.append(sphere(radius=width).translate(end))
                continue
            import warnings

            warnings.warn(
                f"Decorative endcap {cap.cap_type!r} not supported on SDF backend; falling back to ROUND sphere",
                stacklevel=2,
            )
            shapes.append(sphere(radius=radius).translate(end))

    if not (shapes):
        raise Bosl2ValueError("stroke_3d: path has no drawable segments.")
    return SdfSolid.union(*shapes)


PyShape = SdfSolid
