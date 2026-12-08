# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/_helpers.py
#    Shared internal helper functions used across the pybosl2 package. These are
#    consolidated from multiple files that each had their own private copy.
#    Not part of the public API.
#
# FileSummary: Internal helper functions shared across the pybosl2 package.
# FileGroup: BOSL2

from __future__ import annotations

import itertools
import math
import operator
from enum import Enum
from functools import reduce
from typing import TYPE_CHECKING, Any, NamedTuple, TypeVar, cast

from pybosl2._edges_lang import Anchor
from pybosl2.defaults import resolve_facets

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

    from pybosl2.paths import PathLike
    from pybosl2.shapes2d import Bosl2Shape2D
    from pybosl2.shapes3d import Bosl2Solid

import numpy as np

from pybosl2.enums import HAlign, RectAnchorType, TextAnchorType, VAlign
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.vectors import is_vector

# ---------------------------------------------------------------------------
# Scalar/number predicates
# ---------------------------------------------------------------------------


def is_num(value: Any) -> bool:
    """Return True if *value* is a numeric scalar (int, float, or numpy numeric), excluding bool.

    Args:
        value: The value to convert or check.

    """
    return isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, bool)


# ---------------------------------------------------------------------------
# 3-D point/vector padding
# ---------------------------------------------------------------------------


def vec3(vector: Any) -> np.ndarray:
    """Pad *vector* to a list of 3: if 2-D, set z=0; if numeric, repeat to 3.

    Unlike :func:`scalar_vec3`, a scalar becomes ``[vector, vector, vector]`` (matching ``np.asarray``
    broadcast semantics in places where all three coordinates are the same).

    Args:
        vector: The vector.

    """
    array = np.asarray(vector, dtype=float)
    if array.ndim == 0:
        return np.array([float(vector), float(vector), float(vector)])
    if array.shape[0] == 2:
        return np.array([array[0], array[1], 0.0])
    return np.array([float(array[0]), float(array[1]), float(array[2])])


def scalar_vec3(value: Any, fill: float = 0.0) -> np.ndarray:
    """Return ``[value, fill, fill]`` for a scalar; pad a vector to length 3.

    BOSL2's ``scalar_vec3()`` -- used for direction vectors where a single value
    fills a single axis.

    Args:
        value: The value to convert or check.
        fill: Value to pad the remaining components with.

    """
    if is_num(value):
        return np.array([float(value), float(fill), float(fill)])
    arr = list(value)
    return np.array([float(arr[i]) if i < len(arr) else float(fill) for i in range(3)])


# ---------------------------------------------------------------------------
# Vector normalization
# ---------------------------------------------------------------------------


def unit(vector: Any) -> np.ndarray:
    """Normalize *vector* to unit length.  Returns zero vector if zero-length (matching.

    ``pybosl2/transforms.py``'s ``_unit()`` convention).

    Args:
        vector: The vector.

    """
    arr = np.asarray(vector, dtype=float)
    norm = float(np.linalg.norm(arr))
    return arr / norm if norm else arr


# ---------------------------------------------------------------------------
# 4x4 transformation matrix factories
# ---------------------------------------------------------------------------


def zrot4(angle_degrees: float) -> np.ndarray:
    """4x4 rotation matrix of *angle_degrees* degrees about the Z axis.

    Args:
        angle_degrees: The angle in degrees.

    """
    from pybosl2.transforms import axis_angle_matrix

    matrix = np.eye(4)
    matrix[:3, :3] = axis_angle_matrix(angle_degrees, [0, 0, 1])
    return matrix


def xrot4(angle_degrees: float) -> np.ndarray:
    """4x4 rotation matrix of *angle_degrees* degrees about the X axis.

    Args:
        angle_degrees: The angle in degrees.

    """
    rad = math.radians(angle_degrees)
    c, s = math.cos(rad), math.sin(rad)
    m = np.eye(4)
    m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c
    return m


def scale4(s: Sequence[float]) -> np.ndarray:
    """4x4 scale matrix for scaling factors *s* (2-D or 3-D).

    Args:
        s: The scalar.

    """
    m = np.eye(4)
    m[0, 0] = float(s[0])
    m[1, 1] = float(s[1])
    if len(s) > 2:
        m[2, 2] = float(s[2])
    return m


def rot_from_to4(source: Any, target: Any) -> np.ndarray:
    """4x4 rotation matrix rotating direction *source* onto direction *target*.

    Args:
        source: The direction to rotate from.
        target: The direction to rotate to.

    """
    from pybosl2.transforms import axis_angle_matrix, rot_from_to

    angle, axis = rot_from_to(source, target)
    matrix = np.eye(4)
    matrix[:3, :3] = axis_angle_matrix(angle, axis)
    return matrix


def translate4(offset: Any) -> np.ndarray:
    """4x4 translation matrix. *offset* is a 3-D point (or 2-D with z=0).

    Args:
        offset: The offset to apply.

    """
    point = np.asarray(offset, dtype=float).ravel()
    matrix = np.eye(4)
    matrix[:3, 3] = [
        float(point[0]),
        float(point[1]),
        float(point[2]) if len(point) > 2 else 0.0,
    ]
    return matrix


def frame_map4_yz(y_axis: Any, z_axis: Any) -> np.ndarray:
    """Rotation whose local +Y and +Z axes point along *y_axis* and *z_axis* (BOSL2 frame_map(y=, z=)).

    Different from ``frame_map4_xz``: this version takes Y and Z axes (used by
    :mod:`pybosl2.miscellaneous`'s path_extrude2d).

    Args:
        y_axis: The vector to use as the Y axis.
        z_axis: The vector to use as the Z axis.

    """
    y_unit, z_unit = (
        unit(np.asarray(y_axis, dtype=float)),
        unit(np.asarray(z_axis, dtype=float)),
    )
    x_unit = unit(np.cross(y_unit, z_unit))
    y_unit = unit(np.cross(z_unit, x_unit))
    matrix = np.eye(4)
    matrix[:3, 0], matrix[:3, 1], matrix[:3, 2] = x_unit, y_unit, z_unit
    return matrix


# ---------------------------------------------------------------------------
# CSG union helpers
# ---------------------------------------------------------------------------


_Unionable = TypeVar("_Unionable")


def union(shapes: "Iterable[_Unionable]") -> _Unionable:
    """Boolean union of an iterable of shapes (``reduce(operator.or_, shapes)``).

    Generic in the shape type, so unioning solids gives a solid back rather than `Any` -- which
    otherwise spreads through every part that builds by unioning a list of pieces, and hides
    exactly the mistakes the `Solid` contract exists to catch.

    Args:
        shapes: The shapes to combine.

    """
    return reduce(operator.or_, shapes)


# ---------------------------------------------------------------------------
# Bosl2Solid / Bosl2Shape2D unwrapping
# ---------------------------------------------------------------------------


def unwrap(obj: Bosl2Solid | Bosl2Shape2D | Any) -> Any:
    """Extract the native shape from a :class:`~pybosl2.shapes3d.Bosl2Solid` (3-D) or.

    :class:`~pybosl2.shapes2d.Bosl2Shape2D` (2-D) wrapper, or return *obj* as-is.

    Both are plain Python wrappers around a native handle, so anything handing an object
    *directly* to a native function (``hull()``, ``minkowski()``, ...) rather than calling a
    method on it must unwrap first.

    Args:
        obj: The object to inspect.

    """
    from pybosl2.shapes2d import Bosl2Shape2D
    from pybosl2.shapes3d import Bosl2Solid

    if isinstance(obj, (Bosl2Solid, Bosl2Shape2D)):
        return obj.realize().shape
    return obj


# ---------------------------------------------------------------------------
# Consolidated Internal Geometry & Math Helpers (moved from shapes2d/base.py)
# ---------------------------------------------------------------------------


class AnchorType(Enum):
    HULL = "hull"
    BOX = "box"
    INTERSECT = "intersect"


def norm_atype(atype: str | AnchorType) -> AnchorType:
    if isinstance(atype, AnchorType):
        return atype
    try:
        return AnchorType(atype.lower())
    except (ValueError, AttributeError):
        raise Bosl2ValueError(f"Invalid atype: {atype!r}. Expected one of {list(AnchorType)}") from None


def norm_perim_atype(atype: "RectAnchorType | str", *, caller: str) -> RectAnchorType:
    """Return *atype* as a :class:`~pybosl2.enums.RectAnchorType`, rejecting anything else.

    BOSL2 spells ``atype=`` with **two** vocabularies, and this is the second one. `ellipse`,
    `star` and `supershape` take "hull"/"box"/"intersect", which is :func:`norm_atype` above;
    `rect` and `squircle` take "box"/"perim", which is this. The same parameter name carrying two
    meanings is faithful to BOSL2, and keeping them as separate enums is what stops a value from
    one being silently accepted by the other.

    Three callers needed it and two had grown their own copy, each hardcoding ``rect():`` in the
    message -- so `squircle`'s new `atype` would have been a third (T160). The *caller* argument
    is why one function can serve all three.

    Args:
        atype: The value as given, as the enum or its string spelling.
        caller: The constructor's name, for the message.

    Returns:
        The matching enum member.

    Raises:
        Bosl2ValueError: If *atype* is neither ``BOX`` nor ``PERIM``.

    """
    legal = tuple(member.value for member in RectAnchorType)
    if str(atype) not in legal:
        raise Bosl2ValueError(f"{caller}(): atype must be one of {', '.join(repr(a) for a in legal)}, got {atype!r}.")
    return RectAnchorType(str(atype))


def quantup(x: float, y: float) -> float:
    """Ceiling quantization, rounding x up to the next multiple of y.

    Args:
        x: The X coordinate.
        y: The Y coordinate.

    """
    return math.ceil(x / y - 1e-9) * y


def frag_count(
    radius: float,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> int:
    """Return the number of polygon segments to approximate a circle of radius *radius*, mirroring.

    OpenSCAD's $fn/$fa/$fs rules.  Anything the caller left as None falls back to the ambient
    defaults (:func:`pybosl2.defaults.use_defaults`) before OpenSCAD's own $fa=12 / $fs=2.
    An *fn* below 3 means "use fa/fs", so ``fn=0`` is how one call opts out of an ambient
    ``fn`` (SPEC R-5).

    Args:
        radius: The radius.
        fn: Fixed fragment count for curved surfaces. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: Minimum fragment angle in degrees. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Minimum fragment size in millimetres. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    """
    fn, fa, fs = resolve_facets(fn, fa, fs)
    if fn is not None and fn >= 3:
        return int(math.floor(fn))
    fa = fa if fa else 12.0
    fs = fs if fs else 2.0
    return max(5, int(math.ceil(min(360.0 / fa, (2 * math.pi * abs(radius)) / fs))))


def pick_radius(
    radius1: float | None = None,
    diameter1: float | None = None,
    radius2: float | None = None,
    diameter2: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    dflt: float | None = None,
) -> Any:
    """Resolve one radius from the radius/diameter spellings, most specific first.

    Priority is (radius1, diameter1) > (radius2, diameter2) > (radius, diameter) > *dflt*, matching
    BOSL2's get_radius(). Unlike BOSL2, giving BOTH spellings of the same dimension is an error
    rather than a silent win for the radius (SPEC.md D-5): a call that cannot mean what it says
    fails loudly (SPEC.md E-5).

    Args:
        radius1: Radius of the first end.
        diameter1: Diameter of the first end.
        radius2: Radius of the second end.
        diameter2: Diameter of the second end.
        radius: Radius applying to both ends.
        diameter: Diameter applying to both ends.
        dflt: Value to use when nothing was given.

    Returns:
        The resolved radius, or *dflt* when no spelling was supplied.

    Raises:
        ValueError: If a radius and its own diameter are both given.

    """
    for radius_value, diameter_value, radius_name, diameter_name in (
        (radius1, diameter1, "radius1", "diameter1"),
        (radius2, diameter2, "radius2", "diameter2"),
        (radius, diameter, "radius", "diameter"),
    ):
        if radius_value is not None and diameter_value is not None:
            raise Bosl2ValueError(
                f"give {radius_name} or {diameter_name}, not both "
                f"({radius_name}={radius_value}, {diameter_name}={diameter_value})"
            )
    if radius1 is not None:
        return radius1
    if diameter1 is not None:
        return diameter1 / 2
    if radius2 is not None:
        return radius2
    if diameter2 is not None:
        return diameter2 / 2
    if radius is not None:
        return radius
    if diameter is not None:
        return diameter / 2
    return dflt


#: BOSL2's ``u_mul(em, 0.72)``: OpenSCAD's font engine builds ``text(size=s)`` at an em of
#: ``s / 0.72``, so an em of *E* is asked for as ``size = E * 0.72``.
#:
#: The constant was checked rather than copied, against the one metric that is an exact fraction of
#: the em: a monospaced font's advance. On the machine this was written on, ``size = 10 * 0.72``
#: makes every character of ``font="Liberation Mono"`` advance 0.600098 per unit of em, which is
#: the 1229/2048 the shipped font file itself declares -- so 0.72 is exact, not a rule of thumb.
#: It is a measurement of a *host*, not of this library: a font name does not pin a font (T146),
#: so the tests assert the 0.72 *relationship* between two calls and never an absolute extent.
EM_TO_SIZE = 0.72

#: What ``text()`` and ``text3d()`` build when neither *size* nor *em* is given, as BOSL2's
#: ``first_defined([size, u_mul(em,0.72), 10])`` does.
DEFAULT_TEXT_SIZE = 10.0


def text_size(size: float | None, em: float | None, *, dflt: float = DEFAULT_TEXT_SIZE) -> float:
    """Resolve one font size from the *size*/*em* spellings, as BOSL2's text modules do.

    The two are the same dimension in different units. A font's *em* is its own declared size, the
    side of the invisible square the glyphs are designed inside; OpenSCAD's ``size`` is that
    divided by 0.72 -- a long-standing bug upstream documents rather than fixes, which happens to
    land capital letters near the requested height for a typical face. So *em* is the typographer's
    number and *size* is OpenSCAD's, and `em=10` is `size=7.2`.

    Giving both is refused rather than resolved (SPEC D-5, E-4, E-5). **This is deliberately
    stricter than BOSL2 on this host**, which is split: `text3d` asserts ('Cannot give both
    "size" and "em"'), while 2-D `text` echoes a warning to the console and lets `size` win.
    A warning in a log is not an answer to a call that cannot mean what it says, and the two
    dimensions here then disagree about the same pair of arguments.

    Args:
        size: OpenSCAD's font size -- the em divided by 0.72.
        em: The em square, the font's own size, unscaled.
        dflt: The size to use when neither is given.

    Returns:
        The size to hand the font engine.

    Raises:
        Bosl2ValueError: If both *size* and *em* are given.

    Examples:
        Nothing given resolves to 10, ``em=10`` to 7.2, and ``size=12`` to itself. The three are
        asserted in ``tests/test_the_em_square.py`` rather than shown as an unrun doctest.

    """
    if size is not None and em is not None:
        raise Bosl2ValueError(
            f"give size or em, not both (size={size}, em={em}). They are one dimension in two "
            f"units: em is the font's own size and size is that divided by 0.72, so em={em} is "
            f"size={em * EM_TO_SIZE:g}"
        )
    if em is not None:
        return em * EM_TO_SIZE
    return dflt if size is None else size


def text_depth(height: float | None, thickness: float | None, *, dflt: float = 1.0) -> float:
    """Resolve how deep extruded text is from the *height*/*thickness* spellings.

    BOSL2 takes ``h``, ``height`` and ``thickness`` on both `text3d` and `path_text` and collapses
    them with ``one_defined()``. This port took `height` on one and `thickness` on the other and
    neither on both, so the same quantity had two names depending on which constructor you called
    -- which is what SPEC C-21 is about, and it was T163's second recorded leftover. Both take both
    now, resolved here, so the vocabulary does not depend on the spelling of the caller.

    Giving both is refused rather than resolved, for the reason `text_size` gives: unlike *size*
    and *em*, these two are the same number as well as the same dimension, so a call giving two
    different ones cannot mean anything (SPEC E-4).

    Args:
        height: The depth, under this port's usual name for a Z dimension.
        thickness: The same depth, under BOSL2's other name for it.
        dflt: The depth to use when neither is given.

    Returns:
        The extrusion depth.

    Raises:
        Bosl2ValueError: If both *height* and *thickness* are given.

    Examples:
        Nothing given resolves to 1, and either spelling to itself. The cases are asserted in
        ``tests/test_the_arguments_upstream_has.py`` rather than shown as an unrun doctest.

    """
    if height is not None and thickness is not None:
        raise Bosl2ValueError(
            f"give height or thickness, not both (height={height}, thickness={thickness}). They "
            f"are two names for one depth, so there is no call this can mean; drop whichever of "
            f"the two you did not mean"
        )
    if thickness is not None:
        return thickness
    return dflt if height is None else height


def polar_to_xy(radius: float, angle: float) -> list[float]:
    rad = math.radians(angle)
    return [radius * math.cos(rad), radius * math.sin(rad)]


def scale_pair(scale: "float | Sequence[float]") -> list[float]:
    """Return an extrusion *scale* in the ``[x, y]`` form the native ``linear_extrude`` acts on.

    OpenSCAD takes a number or a 2-vector; PythonSCAD only ever acts on the vector, and what it
    does with a scalar has changed under us. Up to 1.1.2 it **dropped it silently**, so a uniform
    taper came out a plain prism -- `rounding_edge_mask(radius1=6, radius2=2)` measured
    6.1 x 6.1 at *both* ends, identical to the untapered mask, and `extrude_from_to(scale=2)`
    (its own docstring example) built the same solid as `scale=1`. From 1.2.0 the same call is a
    `TypeError: Invalid linear_extrude scale parameter`, which is how the silent version was
    finally noticed. Every call that reaches the native extruder goes through here.

    Args:
        scale: A uniform scale factor, or an ``[x, y]`` pair.

    Returns:
        A two-element list of floats.

    Raises:
        ValueError: If a sequence is given that is not two numbers long.

    """
    if isinstance(scale, (int, float)):
        return [float(scale), float(scale)]
    pair = [float(v) for v in scale]
    if len(pair) != 2:
        raise Bosl2ValueError(
            f"scale must be a number or an [x, y] pair, got {len(pair)} values -- "
            f"linear_extrude() scales the top face in X and Y only."
        )
    return pair


def rotate2d(point: Sequence[float], degrees: float) -> list[float]:
    rad = math.radians(degrees)
    c, s = math.cos(rad), math.sin(rad)
    return [point[0] * c - point[1] * s, point[0] * s + point[1] * c]


def circle_pts(radius: float, count: int, start: float = 0.0) -> list[list[float]]:
    return [polar_to_xy(radius, start + 360.0 * i / count) for i in range(count)]


def anchor_vector(anchor: Anchor | Sequence[float]) -> list[float]:
    """Return an anchor's direction vector, rejecting the legacy string form.

    Args:
        anchor: An :class:`~pybosl2._edges_lang.Anchor` member or a direction vector such as ``[1, 0, 0]``.

    Returns:
        The anchor's components as a list of floats.

    Raises:
        ValueError: If *anchor* is a string; pass an :class:`~pybosl2._edges_lang.Anchor` member instead.

    """
    if isinstance(anchor, str):
        raise Bosl2ValueError(f"Legacy string anchor selection is not allowed: {anchor!r}; pass an Anchor member.")
    return [float(v) for v in anchor.vector] if isinstance(anchor, Anchor) else [float(v) for v in anchor]


def anchor_offset_box3(size: Sequence[float], anchor: Anchor | Sequence[float]) -> list[float]:
    """3-D box anchor offset: returns the translation vector for a box of *size* at *anchor*.

    Args:
        size: The size, one number or one per axis.
        anchor: Anchor point.

    """
    a = anchor_vector(anchor)
    return [-a[i] * size[i] / 2 for i in range(3)]


def anchor_offset_hull3(points: PathLike, anchor: Anchor | Sequence[float]) -> list[float]:
    """3-D convex hull anchor offset with centroid tie-breaking.

    Args:
        points: The points to operate on.
        anchor: Anchor point.

    """
    a = anchor_vector(anchor)
    if a[0] == 0 and a[1] == 0 and a[2] == 0:
        return [0.0, 0.0, 0.0]
    projs = [p[0] * a[0] + p[1] * a[1] + p[2] * a[2] for p in points]
    m = max(projs)
    eps = 1e-7 * (1.0 + abs(m))
    tied = [p for p, pr in zip(points, projs, strict=False) if pr >= m - eps]
    sides = len(tied)
    return [-sum(p[i] for p in tied) / sides for i in range(3)]


def anchor_offset_cyl(
    radius1: float,
    radius2: float,
    length: float,
    anchor: Anchor | Sequence[float],
    axis: int = 2,
) -> list[float]:
    """3-D cylinder anchor offset along *axis* (0=X, 1=Y, 2=Z).

    Args:
        radius1: The first radius.
        radius2: The second radius.
        length: The length.
        anchor: Anchor point.
        axis: The axis to rotate about.

    """
    a = anchor_vector(anchor)
    az = a[axis]
    r_at = radius1 if az < 0 else (radius2 if az > 0 else (radius1 + radius2) / 2)
    radial_axes = [i for i in range(3) if i != axis]
    radial = [a[i] for i in radial_axes]
    rn = math.hypot(*radial)
    if rn > 0:
        radial = [x / rn * r_at for x in radial]
    offset = [0.0, 0.0, 0.0]
    offset[axis] = az * length / 2
    for i, ax in enumerate(radial_axes):
        offset[ax] = radial[i]
    return [-x for x in offset]


def anchor_offset_sphere(r: float, anchor: Anchor | Sequence[float]) -> list[float]:
    """3-D sphere anchor offset: project *anchor* direction onto the sphere surface.

    Args:
        r: The radius, in BOSL2's short spelling.
        anchor: Anchor point.

    """
    a = anchor_vector(anchor)
    n = math.hypot(*a)
    if n == 0:
        return [0.0, 0.0, 0.0]
    return [-a[i] / n * r for i in range(3)]


def arc_points(
    count: int,
    radius: float,
    start: float,
    angle: float,
    center: Sequence[float] = (0.0, 0.0),
    endpoint: bool = True,
) -> list[list[float]]:
    """*count* points along an arc of radius *radius* centered at *center*, from angle *start*.

    sweeping *angle* degrees.

    Args:
        count: How many to produce.
        radius: The radius.
        start: Where to begin.
        angle: The angle in degrees.
        center: Centre the shape on the origin.
        endpoint: Include the final value in the result.

    """
    if not endpoint:
        return arc_points(count + 1, radius, start, angle, center, True)[:-1]
    if count <= 1:
        return [
            [
                radius * math.cos(math.radians(start)) + center[0],
                radius * math.sin(math.radians(start)) + center[1],
            ]
        ]
    pts = []
    for i in range(count):
        theta = math.radians(start + i * angle / (count - 1))
        pts.append([radius * math.cos(theta) + center[0], radius * math.sin(theta) + center[1]])
    return pts


def circle_from_3pts(points: PathLike) -> tuple[list[float], float]:
    (x1, y1), (x2, y2), (x3, y3) = np.asarray(points, dtype=float)
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    return [ux, uy], math.hypot(x1 - ux, y1 - uy)


def _segment_lengths_closed(points: "Sequence[Sequence[float]]") -> list[float]:
    """Return the lengths of a closed polygon's edges, last-to-first included.

    Args:
        points: The vertices.

    Returns:
        One length per edge, in vertex order.

    """
    count = len(points)
    return [math.hypot(*(points[(i + 1) % count][j] - points[i][j] for j in (0, 1))) for i in range(count)]


def ellipse_uniform_points(semi_x: float, semi_y: float, sides: int, realign: bool = False) -> list[list[float]]:
    """Return *sides* points on the ellipse whose polygon has edges of **equal length**.

    A direct port of BOSL2's ``_ellipse_refine``/``_ellipse_refine_realign`` (shapes2d.scad): take
    the equal-*angle* points, measure the edges, divide each angular step by that edge's share of
    the mean, renormalise to a full turn, repeat. It converges because lengthening a step
    lengthens its edge; there is no closed form, which is why BOSL2 iterates too.

    This is the ``uniform=`` of :func:`ellipse`, which was declared, documented as "not
    implemented" and silently ignored until T158 -- a polygon with visibly unequal edges came
    back from a call that asked for equal ones, on the backend that has facets at all.

    Args:
        semi_x: The semi-axis along X.
        semi_y: The semi-axis along Y.
        sides: How many vertices the polygon has.
        realign: Put the midpoint of an edge on the X+ axis rather than a vertex.

    Returns:
        The vertices, counterclockwise.

    Raises:
        ValueError: If *sides* is below 3, which is no polygon.

    """
    if sides < 3:
        raise Bosl2ValueError(f"an ellipse needs at least 3 sides to be a polygon, got {sides}")
    turn = 360.0

    def _points_of(thetas: "Sequence[float]") -> list[list[float]]:
        out = [[semi_x * math.cos(math.radians(t)), semi_y * math.sin(math.radians(t))] for t in thetas]
        if realign:
            # The realigned family is solved for the first N-1 angles; the last point is the
            # first one mirrored about the X axis, which is what puts an edge midpoint on X+.
            out.append([semi_x * math.cos(math.radians(thetas[0])), -semi_y * math.sin(math.radians(thetas[0]))])
        return out

    if realign:
        theta = [180.0 / sides + 360.0 * i / sides for i in range(sides - 1)]
    else:
        theta = [turn * i / sides for i in range(sides)]
    for _ in range(200):
        points = _points_of(theta)
        lengths = _segment_lengths_closed(points)
        mean_length = sum(lengths) / len(lengths)
        error = [length / mean_length for length in lengths]
        if max(error) - min(error) <= 1e-12:
            return points
        if realign:
            steps = [
                *(theta[i + 1] - theta[i] for i in range(len(theta) - 1)),
                turn - theta[-1] - theta[0],
                2 * theta[0],
            ]
            adjusted = [step / err for step, err in zip(steps, error, strict=True)]
            scaled = [step / sum(adjusted) * turn for step in adjusted]
            theta = list(itertools.accumulate([scaled[-1] / 2, *scaled[:-2]]))
        else:
            steps = [*(theta[i + 1] - theta[i] for i in range(len(theta) - 1)), turn - theta[-1]]
            adjusted = [step / err for step, err in zip(steps, error, strict=True)]
            scaled = [step / sum(adjusted) * turn for step in adjusted]
            theta = [0.0, *itertools.accumulate(scaled[:-1])]
    return _points_of(theta)


def _rotate_list(items: list[list[float]], steps: int) -> list[list[float]]:
    """Return *items* rotated left by *steps*, which is BOSL2's `list_rotate`.

    Args:
        items: The points to rotate.
        steps: How far to rotate left; negative rotates right.

    Returns:
        A new list, the same length, starting *steps* along.

    """
    steps %= len(items)
    return items[steps:] + items[:steps]


#: A marching solver's half-step at or below this means the polygon folded back on itself rather
#: than closing, which is BOSL2's own rejection (`min(column(tpts,1)) <= 1e-7 ? undef`).
_CIRCUM_DEGENERATE = 1e-7

#: How far a marching solver's closing condition may miss, in degrees, and still count as solved.
#: Bisecting to a collapsed interval leaves under 1e-10 on a real root, so this rejects only the
#: case where the bracket spans a *discontinuity* in the march instead of a root.
_CIRCUM_RESIDUAL = 1e-6


def _bisect_root(func: "Callable[[float], float]", lo: float, hi: float) -> float | None:
    """Return the root of *func* bracketed by ``[lo, hi]``, or None if there is no root in it.

    BOSL2 reaches the same root with `root_find`, which is Brent's method. What the polygon is
    made of is the root, not the path taken to it, so this bisects: it cannot diverge, needs no
    derivative, and over every case measured in T162 BOSL2's own bracket already contains the
    sign change, so there is nothing for a faster method to buy.

    Args:
        func: The residual to zero.
        lo: The low end of the bracket.
        hi: The high end of the bracket.

    Returns:
        The root, or None if the bracket holds no sign change or spans a discontinuity.

    """
    low_value, high_value = func(lo), func(hi)
    if low_value * high_value > 0:
        return None
    middle = 0.5 * (lo + hi)
    for _ in range(200):
        middle = 0.5 * (lo + hi)
        value = func(middle)
        if value == 0.0 or hi - lo <= 1e-15 * max(1.0, abs(middle)):
            break
        if low_value * value <= 0:
            hi = middle
        else:
            lo, low_value = middle, value
    return middle if abs(func(middle)) <= _CIRCUM_RESIDUAL else None


def _circum_march_vertex(semi_x: float, semi_y: float, sides: int, length: float) -> list[tuple[float, float]]:
    """March the tangent points of an equal-sided circumscribed polygon of a given side length.

    BOSL2's `tangents_pts` inside `_ellipse_circum_uniform_vertex`. Each side touches the ellipse
    at parameter ``t`` and is cut there into two pieces of length ``w(t)*tan(d_prev)`` and
    ``w(t)*tan(d)``, where ``w(t) = |P'(t)|`` is the local scale of the affine map that takes the
    unit circle to this ellipse. Equal sides make that sum *length* at every tangent point, which
    is what fixes each half-step from the one before it. The first side is centred on an axis, so
    its two pieces are equal.

    Args:
        semi_x: The semi-axis along X.
        semi_y: The semi-axis along Y.
        sides: The polygon's side count, odd or of the form 4k+2.
        length: The common side length to march with.

    Returns:
        One ``(t, half_step)`` pair per tangent point solved for, in degrees.

    """
    odd = sides % 2 == 1
    solved = (sides + 1) // 2 if odd else (sides + 2) // 4
    theta = 180.0 if odd else 90.0
    half_step = math.degrees(math.atan(length / (2 * (semi_y if odd else semi_x))))
    marched = []
    for _ in range(solved):
        marched.append((theta, half_step))
        theta += 2 * half_step
        scale = math.hypot(semi_x * math.sin(math.radians(theta)), semi_y * math.cos(math.radians(theta)))
        half_step = math.degrees(math.atan(length / scale - math.tan(math.radians(half_step))))
    return marched


def _ellipse_circum_vertex_path(semi_x: float, semi_y: float, sides: int) -> list[list[float]] | None:
    """Return the equal-sided circumscribed polygon with a vertex on X+, or None if there is none.

    BOSL2's `_ellipse_circum_uniform_vertex`, for an odd side count or one of the form 4k+2. The
    free parameter is the side length; the march from the axis-centred side has to arrive exactly
    at the axis at the far end, and that condition is what the root-find solves. Half the polygon
    is solved for and the rest is a reflection.

    Args:
        semi_x: The semi-axis along X.
        semi_y: The semi-axis along Y.
        sides: The polygon's side count, odd or of the form 4k+2.

    Returns:
        The vertices clockwise from X+, or None if the march has no solution at this side count.

    """
    odd = sides % 2 == 1
    solved = (sides + 1) // 2 if odd else (sides + 2) // 4
    finish = 360.0 if odd else 180.0
    perimeter = math.pi * (
        3 * (semi_x + semi_y) - math.sqrt((3 * semi_x + semi_y) * (semi_x + 3 * semi_y))
    )  # Ramanujan, as BOSL2's starting guess

    def closes_at(length: float) -> float:
        theta, half_step = _circum_march_vertex(semi_x, semi_y, sides, length)[-1]
        return theta + half_step - finish

    length = _bisect_root(closes_at, perimeter / sides, (6 if sides == 3 else 3) * perimeter / sides)
    if length is None:
        return None
    marched = _circum_march_vertex(semi_x, semi_y, sides, length)
    if min(half_step for _, half_step in marched) <= _CIRCUM_DEGENERATE:
        return None
    vertices = [
        [
            semi_x * math.cos(math.radians(theta + half_step)) / math.cos(math.radians(half_step)),
            semi_y * math.sin(math.radians(theta + half_step)) / math.cos(math.radians(half_step)),
        ]
        for theta, half_step in marched
    ]
    quarter = [*vertices[:-1], [vertices[-1][0], 0.0]]  # the end vertex is on the X axis
    half = quarter + [[x, -y] for x, y in reversed(quarter[:-1])]
    whole = half if odd else half + [[-x, -y] for x, y in half]
    return _rotate_list(list(reversed(whole)), solved - 1 if odd else sides // 2 - solved)


def _ellipse_circum_4k_path(semi_x: float, semi_y: float, sides: int) -> list[list[float]] | None:
    """Return the equal-sided circumscribed polygon with vertices on all four axes, or None.

    BOSL2's `_ellipse_circum_uniform_4k`, for a side count that is a multiple of four. Here the
    vertices on the axes are forced, which leaves a one-parameter family; BOSL2 fixes it by making
    the half-gap at the minor-axis vertex equal to its neighbour's, and that half-gap is what the
    root-find solves for. One quadrant is solved and the rest is reflection.

    Args:
        semi_x: The semi-axis along X.
        semi_y: The semi-axis along Y.
        sides: The polygon's side count, a multiple of four.

    Returns:
        The vertices clockwise from X+, or None if the march has no solution at this side count.

    """
    quadrant = sides // 4
    major, minor = max(semi_x, semi_y), min(semi_x, semi_y)

    def scale_at(theta: float) -> float:
        return math.hypot(major * math.sin(math.radians(theta)), minor * math.cos(math.radians(theta)))

    def march(gap: float) -> list[tuple[float, float]]:
        length = 2 * math.tan(math.radians(gap)) * scale_at(90.0 - gap)
        theta, half_step = 90.0 - gap, gap
        marched = []
        for _ in range(quadrant):
            marched.append((theta, half_step))
            theta -= 2 * half_step
            half_step = math.degrees(math.atan(length / scale_at(theta) - math.tan(math.radians(half_step))))
        return marched

    def closes_at(gap: float) -> float:
        theta, half_step = march(gap)[-1]
        return theta - half_step

    gap = _bisect_root(closes_at, 0.5 * 180 / sides, 1.01 * 180 / sides)
    if gap is None:
        return None
    marched = march(gap)
    if min(half_step for _, half_step in marched) <= _CIRCUM_DEGENERATE:
        return None
    vertices = [
        [
            major * math.cos(math.radians(theta - half_step)) / math.cos(math.radians(half_step)),
            minor * math.sin(math.radians(theta - half_step)) / math.cos(math.radians(half_step)),
        ]
        for theta, half_step in marched
    ]
    vertices.reverse()
    quarter = [[vertices[0][0], 0.0], *vertices[1:], [0.0, minor / math.cos(math.radians(gap))]]
    if semi_x < semi_y:  # solved with the major axis on X; swap it back
        quarter = list(reversed([[y, x] for x, y in quarter]))
    half = quarter + [[-x, y] for x, y in reversed(quarter[:-1])]
    whole = half[:-1] + [[-x, -y] for x, y in half[:-1]]
    return _rotate_list(list(reversed(whole)), -1)


def ellipse_circum_sides(sides: int, realign: bool, *, circular: bool, fixed_sides: bool) -> int:
    """Return the side count BOSL2 uses for an equal-sided *circumscribed* polygon.

    An equal-sided circumscribed polygon does not exist at every side count, and BOSL2 does not
    leave that to chance: where the caller named no ``fn`` it rounds the resolution-derived count
    *up* to one that works -- a multiple of four, or 4k+2 when a realigned non-circular ellipse
    needs a vertex off the axis. An explicit ``fn`` is obeyed as given, which is how the counts
    with no solution stay reachable (and refused by name).

    Args:
        sides: The count the resolution rules asked for.
        realign: Whether an edge midpoint, rather than a vertex, goes on X+.
        circular: Whether the two semi-axes are equal, where every count has a solution.
        fixed_sides: Whether the caller named the count with ``fn``, which is then used as is.

    Returns:
        The side count to build.

    """
    if fixed_sides:
        return sides
    if realign and not circular:
        return int(quantup(sides - 2, 4)) + 2
    return int(quantup(sides, 4))


def ellipse_circum_uniform_points(
    semi_x: float,
    semi_y: float,
    sides: int,
    realign: bool = False,
) -> list[list[float]]:
    """Return a polygon *circumscribing* the ellipse whose edges are all of **equal length**.

    A port of BOSL2's ``_ellipse_circum_uniform`` and its two marching solvers (shapes2d.scad).
    This is ``ellipse(uniform=True, circumscribe=True)``, which T158 refused by name on the
    grounds that the solution does not always exist. It does not -- but T162 measured which
    counts it exists at, and the count BOSL2 *chooses* is one of them, so the refusal was firing
    on every call rather than on the ones with no answer.

    Three constructions, as upstream: a circle is closed form, a side count that is a multiple of
    four has vertices on all four axes, and anything else has a vertex on X+. The last two are
    marched and root-found, and return no polygon where none exists.

    The order is counterclockwise from the X+ point, matching
    :func:`ellipse_uniform_points`; BOSL2's helper returns the same polygon clockwise. Which way
    round the points come is not geometry, and one constructor handing back both windings
    depending on an argument is a trap for whatever reads them next.

    Args:
        semi_x: The semi-axis along X of the ellipse to enclose.
        semi_y: The semi-axis along Y of the ellipse to enclose.
        sides: How many sides to build, after :func:`ellipse_circum_sides`.
        realign: Put the midpoint of an edge on the X+ axis rather than a vertex.

    Returns:
        The vertices, counterclockwise, each outside the ellipse with every edge tangent to it.

    Raises:
        Bosl2ValueError: If *sides* is below 3, or if no equal-sided circumscribed polygon exists
            with this many sides at this alignment -- naming the two ways out, since both the
            count and the alignment decide it.

    """
    if sides < 3:
        raise Bosl2ValueError(f"an ellipse needs at least 3 sides to be a polygon, got {sides}")
    circular = abs(semi_x - semi_y) < 1e-9
    if circular:
        radius = semi_x / math.cos(math.radians(180.0 / sides))
        offset = 180.0 / sides if realign else 0.0
        # Counterclockwise from the X+ point, or from just below it when realigned, which is
        # where BOSL2's clockwise version starts too.
        angles = [math.radians(-offset + i * 360.0 / sides) for i in range(sides)]
        return [[radius * math.cos(a), radius * math.sin(a)] for a in angles]
    path = _ellipse_circum_path(semi_x, semi_y, sides, realign)
    return [path[0], *reversed(path[1:])]


def _ellipse_circum_path(semi_x: float, semi_y: float, sides: int, realign: bool) -> list[list[float]]:
    """Return BOSL2's clockwise equal-sided circumscribed polygon for a non-circular ellipse.

    Args:
        semi_x: The semi-axis along X.
        semi_y: The semi-axis along Y.
        sides: The side count to build.
        realign: Put the midpoint of an edge on the X+ axis rather than a vertex.

    Returns:
        The vertices, clockwise from the X+ point, exactly as BOSL2 orders them.

    Raises:
        Bosl2ValueError: If no such polygon exists at this side count and alignment.

    """
    advice = (
        f"No equal-sided polygon circumscribing the ellipse r=[{semi_x:g}, {semi_y:g}] exists with "
        f"{sides} sides and realign={realign}. "
    )
    if sides % 4 == 0:
        if realign:
            # BOSL2 asserts here too: with vertices forced onto all four axes there is nowhere
            # left to put the half-step that realign asks for.
            raise Bosl2ValueError(
                advice + "A multiple of four sides puts a vertex on each axis, which is already "
                "aligned; pass realign=False, or a side count that is not a multiple of four."
            )
        found = _ellipse_circum_4k_path(semi_x, semi_y, sides)
        if found is None:
            raise Bosl2ValueError(advice + "Try a different side count, or a rounder ellipse.")
        return found
    odd = sides % 2 == 1
    swap = realign and not odd
    # For 4k+2 the realigned polygon is the solution with the axes swapped, turned a quarter turn.
    found = (
        _ellipse_circum_vertex_path(semi_y, semi_x, sides)
        if swap
        else _ellipse_circum_vertex_path(semi_x, semi_y, sides)
    )
    if found is None:
        raise Bosl2ValueError(
            advice
            + (
                "Try a multiple of four sides with realign=False, or a rounder ellipse."
                if odd
                else "Try changing realign, a multiple of four sides, or a rounder ellipse."
            )
        )
    if not realign:
        return found
    if odd:
        return _rotate_list([[-x, y] for x, y in reversed(found)], -((sides + 1) // 2))
    return _rotate_list([[-y, x] for x, y in found], (sides + 2) // 4)


def circle_fit_2d(
    *,
    points: "PathLike | None" = None,
    corner: "PathLike | None" = None,
    radius: float | None = None,
    diameter: float | None = None,
) -> "tuple[list[float], float] | None":
    """Return the centre and radius a ``points=`` or ``corner=`` circle asks for, or None.

    The two fitted forms of BOSL2's ``circle()``: three points the circle passes through, or a
    corner whose two legs it is tangent to. Both are closed-form arithmetic -- the circumcentre
    and a step along the angle bisector -- and both were written here long before T158, called
    only by :func:`pybosl2.shapes2d.circle.circle`. The field path of `pybosl2.flat.circle`
    accepted the same two parameters and dropped them, so ``circle(points=...)`` came back as a
    unit circle at the origin on the SDF backend and as the fitted circle on the CSG one. Stating
    the choice here rather than in each path is what stops the two drifting again.

    Neither form uses an anchor or a spin: the fit decides the centre, which is what an anchor
    would have decided. That is BOSL2's own behaviour, and both paths follow it.

    Args:
        points: Three points the circle passes through, if that is the form asked for.
        corner: Three points whose middle one is the corner, if that is the form asked for.
        radius: The radius, for the ``corner`` form (the ``points`` form derives its own).
        diameter: The diameter, instead of *radius*.

    Returns:
        ``(centre, radius)``, or None when neither fitted form was asked for.

    Raises:
        ValueError: If both fitted forms are given at once.

    """
    if points is not None and corner is not None:
        raise Bosl2ValueError("circle(): give points= or corner=, not both -- each one fixes the centre.")
    if points is not None:
        return circle_from_3pts(points)
    if corner is not None:
        rad = pick_radius(radius=radius, diameter=diameter, dflt=1)
        return circle_from_corner(corner, rad), rad
    return None


# `regular_ngon`'s outline, down here beside `rect_path` because *both* backends need it: the
# CSG constructor draws it, and the field constructor anchors to it. A rounded n-gon's anchor
# is read off the treated path on either backend, and reading it off the untreated vertex ring
# instead put the field's `anchor=LEFT` 0.309mm away from the CSG one on a hexagon of radius 10
# rounded by 2 -- the inset the rounding pulls the tip in by (T159).
def ngon_treatment_inset(sides: int, radius: float, rounding: float, chamfer: float) -> float:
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


def regular_ngon_path(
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
        path = circle_pts(radius, sides)
    else:
        if rounding and chamfer:  # pragma: no cover
            # defensive: regular_ngon(), the only caller, rejects the combination before it builds
            # the path.
            raise Bosl2ValueError("Cannot set both rounding and chamfer at the same time on an n-gon.")
        half_angle = math.radians((180 - 360.0 / sides) / 2)
        inset: float = ngon_treatment_inset(sides, radius, rounding, chamfer)
        steps = max(1, int(frag_count(radius, fn, fa, fs) // sides))
        path2: list[list[float]] = []
        for i in range(sides):
            a = 360 - i * 360.0 / sides
            p = polar_to_xy(radius - inset, a)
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
                # Corner *i* is reached from the `a + 90` side and left on the `a - 90` side,
                # because `a` counts down: the loop walks the outline clockwise. Appending them the
                # other way round traversed every chamfer face backwards, which tied each corner
                # into a bowtie -- one self-crossing per corner, and a hexagon of radius 10 chamfered
                # by 1 enclosing 149.52mm2 where the shape is 241.51. The point *set* was right, so
                # the bounding box was right and the field sampled on those points agreed; nothing
                # was looking at the order (T159).
                path2.append(c2)
                path2.append(c1)
            else:
                path2.extend(arc_points(steps, rounding, a + 180.0 / sides, -360.0 / sides, p))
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
        path = [rotate2d(p, extra_rot) for p in path]
    return path


def rect_path(
    size: Sequence[float],
    rounding: float | Sequence[float] = 0,
    chamfer: float | Sequence[float] = 0,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> list[list[float]]:
    sx, sy = size
    rounding_l = [float(rounding)] * 4 if isinstance(rounding, (int, float)) else [float(v) for v in rounding]
    chamfer_l = [float(chamfer)] * 4 if isinstance(chamfer, (int, float)) else [float(v) for v in chamfer]
    if all(v == 0 for v in rounding_l) and all(v == 0 for v in chamfer_l):
        return [
            [sx / 2, -sy / 2],
            [-sx / 2, -sy / 2],
            [-sx / 2, sy / 2],
            [sx / 2, sy / 2],
        ]
    quadorder = [3, 2, 1, 0]
    quadpos = [[1, 1], [-1, 1], [-1, -1], [1, -1]]
    eps = 1e-9
    insets = [
        (chamfer_l[i] if abs(chamfer_l[i]) >= eps else (rounding_l[i] if abs(rounding_l[i]) >= eps else 0))
        for i in range(4)
    ]
    insets_x = max(insets[0] + insets[1], insets[2] + insets[3])
    insets_y = max(insets[0] + insets[3], insets[1] + insets[2])
    if not (insets_x <= sx):
        raise Bosl2ValueError(f"Requested roundings and/or chamfers ({insets_x:.3f}) exceed the rect width ({sx:.3f})")
    if not (insets_y <= sy):
        raise Bosl2ValueError(f"Requested roundings and/or chamfers ({insets_y:.3f}) exceed the rect height ({sy:.3f})")
    path = []
    for i in range(4):
        quad = quadorder[i]
        qinset = insets[quad]
        qpos = quadpos[quad]
        qchamf = chamfer_l[quad]
        qround = rounding_l[quad]
        cverts = int(quantup(frag_count(abs(qinset), fn, fa, fs), 4) / 4) if abs(qinset) >= eps else 0
        step = 90.0 / cverts if cverts else 0.0
        center = [(sx / 2 - qinset) * qpos[0], (sy / 2 - abs(qinset)) * qpos[1]]
        if abs(qchamf) >= eps:
            qpts = [[0, abs(qinset)], [qinset, 0]]
        elif abs(qround) >= eps:
            sign = 1 if qinset >= 0 else -1
            qpts = []
            for j in range(cverts + 1):
                a = 90 - j * step
                p = polar_to_xy(abs(qinset), a)
                qpts.append([p[0] * sign, p[1]])
        else:
            qpts = [[0, 0]]
        qfpts = [[p[0] * qpos[0], p[1] * qpos[1]] for p in qpts]
        qrpts = list(reversed(qfpts)) if qpos[0] * qpos[1] < 0 else qfpts
        for p in qrpts:
            path.append([p[0] + center[0], p[1] + center[1]])
    return path


def require_anchor(anchor: object, parameter: str) -> Anchor:
    """Return *anchor* as an :class:`~pybosl2._edges_lang.Anchor`, rejecting anything else clearly.

    `attach()` and `align()` mate a *named face* against another, so unlike `anchor_vector()`
    they need a member rather than a direction vector. They previously reached straight for
    `.vector`, so a wrong argument surfaced as ``AttributeError: 'str' object has no attribute
    'vector'`` -- an internal detail naming neither the parameter at fault nor what to pass,
    while every other anchor in the library rejected the same mistake in plain terms (SPEC E-4).

    Args:
        anchor: The value passed for an anchor parameter.
        parameter: Name of the parameter, so the message points at the argument that was wrong.

    Returns:
        The anchor, unchanged, when it is an :class:`~pybosl2._edges_lang.Anchor`.

    Raises:
        Bosl2ValueError: If *anchor* is not an :class:`~pybosl2._edges_lang.Anchor` member.

    """
    if isinstance(anchor, Anchor):
        return anchor
    hint = ""
    if isinstance(anchor, str):
        # The likeliest mistake by far, and one the message can turn straight into the fix.
        named = anchor.upper().replace("-", "_")
        hint = f" Did you mean Anchor.{named}?" if named in Anchor.__members__ else ""
    return _reject_anchor(anchor, parameter, hint)


def _reject_anchor(anchor: object, parameter: str, hint: str) -> Anchor:
    raise Bosl2ValueError(
        f"{parameter} must be an Anchor member, not {type(anchor).__name__} ({anchor!r})."
        f"{hint} Anchors name a face to mate against -- a direction vector is accepted by "
        f"`anchor=` on the shape constructors, but not here."
    )


class RectTube(NamedTuple):
    """A `rect_tube` call resolved into the two prismoids it is built from.

    `rect_tube` is an outer prismoid with an inner one taken out of it, on both backends -- but
    getting from its twenty-odd arguments to those two shapes is eighty lines of rule: an outer
    size or a bore plus a wall, either of which derives the other; per-end sizes that fall back to
    the overall one; and inner roundings that are derived from the outer ones minus the wall
    unless the caller named them, with a chamfer on the same corner cancelling them.

    This lives here because both backends need every line of it and neither owns it. Writing it
    twice is how `center=` came to be spelled in two contradicting precedences (T40) and how
    `default_tex_reps` came to answer one undecorated call two ways (T41); this is the third time
    the same shape of duplication was about to be created, and the third time it was not
    (SPEC C-21, PAR-5).
    """

    size1: list[float]
    size2: list[float]
    isize1: list[float]
    isize2: list[float]
    rounding1: list[float]
    rounding2: list[float]
    chamfer1: list[float]
    chamfer2: list[float]
    inner_rounding1: list[float]
    inner_rounding2: list[float]
    inner_chamfer1: list[float]
    inner_chamfer2: list[float]


def _rect_tube_inner(
    factor: float,
    inner_radius: "Sequence[float | None]",
    radius: "Sequence[float | None]",
    alternative: "Sequence[float | None]",
    size: "Sequence[float]",
    isize: "Sequence[float]",
) -> list[float]:
    """Return the bore's corner treatment: the caller's, or the outer one set back by the wall.

    Args:
        factor: 1 for a rounding, 1/sqrt(2) for a chamfer -- how much of the wall it eats.
        inner_radius: What the caller asked for on the bore, per corner, or ``None``.
        radius: The outer treatment, per corner.
        alternative: The other kind on the bore; a corner that has one gets no treatment here.
        size: The outer size.
        isize: The bore size.

    Returns:
        The four corner amounts.

    """
    wall = min(size[0] - isize[0], size[1] - isize[1]) / 2 * factor
    return [
        iri
        if iri is not None
        else (max(0.0, (ri if ri is not None else 0.0) - wall) if alternative[i] is None else 0.0)
        for i, (iri, ri) in enumerate(zip(inner_radius, radius, strict=False))
    ]


#: `rect_tube` states most of its arguments three ways -- one number, one per axis, or one per
#: corner -- and the resolution below needs each of them in one shape. These three do that
#: normalising, and nothing else.
def _as2(v: "float | Sequence[float] | None") -> "list[float] | None":
    """Return *v* as ``[x, y]``, or ``None``."""
    if v is None:
        return None
    return [float(v), float(v)] if isinstance(v, (int, float)) else [float(x) for x in v]


def _force4(v: "float | Sequence[float] | None") -> "list[float | None]":
    """Return *v* as four corner values, or four ``None``s."""
    if v is None:
        return [None, None, None, None]
    return [float(v)] * 4 if isinstance(v, (int, float)) else [float(x) for x in v]


def _force4f(v: "float | Sequence[float]") -> list[float]:
    """Return *v* as four corner values."""
    return [float(v)] * 4 if isinstance(v, (int, float)) else [float(x) for x in v]


def _override_or_none(
    specific: "float | Sequence[float] | None", general: "float | Sequence[float]"
) -> "float | Sequence[float] | None":
    """Return the specific value, else the general one when it asks for anything.

    `inner_rounding`/`inner_chamfer` default to 0 rather than None in this port's signature, so a
    bare 0 means "not specified" and inherits from `rounding`/`chamfer`. Pass `inner_rounding1=`
    and friends, which do default to None, to force an explicit zero.

    Args:
        specific: The per-end value, or ``None``.
        general: The overall value.

    Returns:
        The value to use, or ``None`` for "nothing asked".

    """
    if specific is not None:
        return specific
    return general if general else None


def _rect_tube_sizes(
    size: "float | Sequence[float] | None",
    isize: "float | Sequence[float] | None",
    wall: float | None,
    size1: "float | Sequence[float] | None",
    size2: "float | Sequence[float] | None",
    isize1: "float | Sequence[float] | None",
    isize2: "float | Sequence[float] | None",
) -> "tuple[list[float], list[float], list[float], list[float]]":
    """Resolve a `rect_tube`'s outer size and bore at each end.

    Either the outer size or the bore may be given, with a wall thickness deriving the other; an
    outer size with nothing said about the bore means "just make it a tube", and a 1 mm wall is
    assumed rather than making the caller state the obvious (SPEC P-3).

    Args:
        size: Outer size for both ends.
        isize: Bore size for both ends.
        wall: Wall thickness.
        size1: Outer size at the bottom.
        size2: Outer size at the top.
        isize1: Bore size at the bottom.
        isize2: Bore size at the top.

    Returns:
        The bottom and top outer sizes, then the bottom and top bore sizes.

    Raises:
        Bosl2ValueError: if either cannot be worked out, or the bore is not smaller.

    """
    s1 = _as2(size1) if size1 is not None else _as2(size)
    s2 = _as2(size2) if size2 is not None else _as2(size)
    i1 = _as2(isize1) if isize1 is not None else _as2(isize)
    i2 = _as2(isize2) if isize2 is not None else _as2(isize)
    # An outer size with nothing said about the bore means "just make it a tube": derive the
    # hole from a 1 mm wall rather than making the caller state the obvious (SPEC.md P-3).
    if wall is None and i1 is None and i2 is None:
        wall = 1.0
    size1_v = (
        s1
        if s1 is not None
        else ([i1[0] + 2 * wall, i1[1] + 2 * wall] if (wall is not None and i1 is not None) else None)
    )
    size2_v = (
        s2
        if s2 is not None
        else ([i2[0] + 2 * wall, i2[1] + 2 * wall] if (wall is not None and i2 is not None) else None)
    )
    isize1_v = (
        i1
        if i1 is not None
        else ([s1[0] - 2 * wall, s1[1] - 2 * wall] if (wall is not None and s1 is not None) else None)
    )
    isize2_v = (
        i2
        if i2 is not None
        else ([s2[0] - 2 * wall, s2[1] - 2 * wall] if (wall is not None and s2 is not None) else None)
    )
    if size1_v is None or size2_v is None:
        raise Bosl2ValueError(
            "rect_tube(): needs an outer size -- give size (or size1/size2), or an inner size with a wall thickness."
        )
    if isize1_v is None or isize2_v is None:
        raise Bosl2ValueError(
            "rect_tube(): needs a bore -- give isize (or isize1/isize2), or a wall thickness to "
            "derive it from the outer size."
        )
    if isize1_v[0] >= size1_v[0] or isize1_v[1] >= size1_v[1]:
        raise Bosl2ValueError(
            f"rect_tube(): bore {isize1_v} is not smaller than the outer size {size1_v} at the bottom."
        )
    if isize2_v[0] >= size2_v[0] or isize2_v[1] >= size2_v[1]:
        raise Bosl2ValueError(f"rect_tube(): bore {isize2_v} is not smaller than the outer size {size2_v} at the top.")
    return size1_v, size2_v, isize1_v, isize2_v


def resolve_rect_tube(
    size: "float | Sequence[float] | None",
    isize: "float | Sequence[float] | None",
    wall: float | None,
    size1: "float | Sequence[float] | None",
    size2: "float | Sequence[float] | None",
    isize1: "float | Sequence[float] | None",
    isize2: "float | Sequence[float] | None",
    rounding: "float | Sequence[float]",
    rounding1: "float | Sequence[float] | None",
    rounding2: "float | Sequence[float] | None",
    inner_rounding: "float | Sequence[float]",
    inner_rounding1: "float | Sequence[float] | None",
    inner_rounding2: "float | Sequence[float] | None",
    chamfer: "float | Sequence[float]",
    chamfer1: "float | Sequence[float] | None",
    chamfer2: "float | Sequence[float] | None",
    inner_chamfer: "float | Sequence[float]",
    inner_chamfer1: "float | Sequence[float] | None",
    inner_chamfer2: "float | Sequence[float] | None",
) -> RectTube:
    """Resolve a `rect_tube` call into the outer and inner prismoids it is built from.

    Args:
        size: Outer size for both ends.
        isize: Bore size for both ends.
        wall: Wall thickness, deriving whichever of the two was not given.
        size1: Outer size at the bottom.
        size2: Outer size at the top.
        isize1: Bore size at the bottom.
        isize2: Bore size at the top.
        rounding: Outer corner rounding for both ends.
        rounding1: Outer corner rounding at the bottom.
        rounding2: Outer corner rounding at the top.
        inner_rounding: Bore corner rounding for both ends.
        inner_rounding1: Bore corner rounding at the bottom.
        inner_rounding2: Bore corner rounding at the top.
        chamfer: Outer corner chamfer for both ends.
        chamfer1: Outer corner chamfer at the bottom.
        chamfer2: Outer corner chamfer at the top.
        inner_chamfer: Bore corner chamfer for both ends.
        inner_chamfer1: Bore corner chamfer at the bottom.
        inner_chamfer2: Bore corner chamfer at the top.

    Returns:
        The resolved sizes and per-corner treatments.

    Raises:
        Bosl2ValueError: if the outer size or the bore cannot be worked out, or the bore is not
            smaller than the outer size.

    """
    size1_v, size2_v, isize1_v, isize2_v = _rect_tube_sizes(size, isize, wall, size1, size2, isize1, isize2)

    rounding1_v = _force4f(rounding1 if rounding1 is not None else rounding)
    rounding2_v = _force4f(rounding2 if rounding2 is not None else rounding)
    chamfer1_v = _force4f(chamfer1 if chamfer1 is not None else chamfer)
    chamfer2_v = _force4f(chamfer2 if chamfer2 is not None else chamfer)
    irounding1_t = _force4(_override_or_none(inner_rounding1, inner_rounding))
    irounding2_t = _force4(_override_or_none(inner_rounding2, inner_rounding))
    ichamfer1_t = _force4(_override_or_none(inner_chamfer1, inner_chamfer))
    ichamfer2_t = _force4(_override_or_none(inner_chamfer2, inner_chamfer))

    irounding1_v = _rect_tube_inner(1.0, irounding1_t, rounding1_v, ichamfer1_t, size1_v, isize1_v)
    irounding2_v = _rect_tube_inner(1.0, irounding2_t, rounding2_v, ichamfer2_t, size2_v, isize2_v)
    ichamfer1_v = _rect_tube_inner(1 / math.sqrt(2), ichamfer1_t, chamfer1_v, irounding1_t, size1_v, isize1_v)
    ichamfer2_v = _rect_tube_inner(1 / math.sqrt(2), ichamfer2_t, chamfer2_v, irounding2_t, size2_v, isize2_v)
    return RectTube(
        size1_v,
        size2_v,
        isize1_v,
        isize2_v,
        rounding1_v,
        rounding2_v,
        chamfer1_v,
        chamfer2_v,
        irounding1_v,
        irounding2_v,
        ichamfer1_v,
        ichamfer2_v,
    )


def effective_clip(clip_angle: float, teardrop: "float | bool") -> float:
    """Return the angle a rim's rounding is clipped flat at, in degrees.

    `teardrop=` and `clip_angle=` are the same quantity -- the maximum overhang the rim's surface
    may reach, in degrees from vertical -- so the tighter of the two wins and no conversion stands
    between them. This returned ``min(clip, 90 - angle)`` until T62, under a docstring that said
    in the same sentence that a teardrop "may not overhang by more than its angle". Both halves
    cannot hold: the arc is swept ``clip`` degrees from its widest point, which *is* the overhang
    from vertical, so subtracting from 90 made ``teardrop=30`` overhang **60** degrees -- less
    printable than the 45 the bare flag gives, which is backwards for a printability option.
    `teardrop2d()`, whose walls stand at exactly ``angle`` from vertical, had the sense right.

    ``teardrop=True`` is 45 degrees, and 45 is the fixed point of ``90 - angle`` -- which is why
    the inversion survived: the flag form, the one almost everyone uses, is identical either way.

    ``bool`` is a subclass of ``int``, so reading the number before ruling the flag out takes
    ``teardrop=True`` as **one degree** -- a rounding with an imperceptible flat rather than the
    45 the flag means. The CSG backend did exactly that until T45, which is why this is written
    once and both backends call it.

    Args:
        clip_angle: The angle to clip the rounding at, 90 for none.
        teardrop: ``True`` for the default 45-degree teardrop, a number for its angle, ``False``
            for none.

    Returns:
        The effective clip angle in degrees.

    """
    clip = float(clip_angle)
    if teardrop is False or teardrop is None:
        return clip
    angle = 45.0 if isinstance(teardrop, bool) else float(teardrop)
    return min(clip, angle)


def teardrop_clip(rounding: float, teardrop: "float | bool", clip_angle: float = 90.0) -> tuple[float, float]:
    """Return how far a bottom rounding is clipped for printability, as ``(drop, keep)``.

    A rounded bottom edge overhangs: its surface starts vertical at the wall and rotates to
    horizontal at the floor, so the last of it cannot be printed without support. Clipping it at a
    maximum lean *c* from vertical -- `effective_clip`'s job -- stops the arc there and drops
    straight to the floor, and the useful way to say what that leaves is by cross-section. Below
    the height where the arc reaches *c*, every horizontal slice is the **same** slice: a rectangle
    inset by ``rounding`` and grown back by ``keep``, with its vertical edges rounded by ``keep``.

    So a teardrop-clipped cuboid is the rounded one unioned with that slice extruded down, and both
    backends build it from the two numbers here rather than from an arc -- the CSG side as a prism,
    the SDF side by holding *z* at the clip plane below it.

    Args:
        rounding: The bottom edge rounding radius. Zero means nothing overhangs, so nothing clips.
        teardrop: ``True`` for the default 45 degrees, a number for its angle, ``False`` for none.
        clip_angle: An independent ceiling on the lean; the tighter of the two wins.

    Returns:
        ``(drop, keep)`` -- the height of the clipped-off region above the floor, and the
        half-width the slice keeps of the rounding. ``(0.0, 0.0)`` when nothing is clipped.

    """
    if not rounding or rounding <= 0 or teardrop is False or teardrop is None:
        return 0.0, 0.0
    lean = math.radians(effective_clip(clip_angle, teardrop))
    return rounding * (1.0 - math.sin(lean)), rounding * math.cos(lean)


def teardrop_stations(
    length: float,
    rad1: float,
    rad2: float,
    cap1: float | None,
    cap2: float | None,
    chamfer1: float,
    chamfer2: float,
    sin_a: float,
) -> "list[tuple[float, float, float]]":
    """Return the cross-sections a teardrop is hulled from, as ``(y, radius, cap)`` stations.

    A chamfered end is an extra section, set in along the axis by the chamfer and smaller by it in
    both the radius and the cap -- which is what makes the end a bevel. The CSG backend hulls this
    chain; the SDF backend makes it the breakpoints of a piecewise-linear cross-section. Same
    chain, so the same shape.

    It is shared for a reason the tests found rather than the reason the previous three were
    shared for. `tests/test_sdf_rim.py` checks the field against the CSG backend's own outline
    builder *at these stations* -- so a defect in the stations themselves is invisible to it, the
    expectation being derived from the thing under test. Sharing does not fix that (a shared
    defect moves both backends together, and no parity check can see it); what it does is make the
    one explicit assertion of the rule cover both (SPEC C-21, B2-1).

    "No cap" is stated as a cap at the apex, ``radius / sin(angle)``, rather than as ``None``. It
    is the same shape, and it removes the case where one end is truncated and the other is not --
    which would otherwise have no value to interpolate towards.

    Args:
        length: Length along the axis.
        rad1: Radius at the front end.
        rad2: Radius at the back end.
        cap1: Truncation height at the front, or ``None``.
        cap2: Truncation height at the back, or ``None``.
        chamfer1: Chamfer at the front end.
        chamfer2: Chamfer at the back end.
        sin_a: Sine of the teardrop's angle.

    Returns:
        The stations, front to back.

    """

    def capped(radius: float, cap: float | None) -> float:
        return radius / sin_a if cap is None else min(cap, radius / sin_a)

    front, back = -length / 2, length / 2
    stations = []
    if chamfer1:
        inner = max(0.001, rad1 - chamfer1)
        stations.append((front, inner, capped(inner, None if cap1 is None else cap1 - chamfer1)))
        front += abs(chamfer1)
    stations.append((front, rad1, capped(rad1, cap1)))
    if chamfer2:
        back -= abs(chamfer2)
    stations.append((back, rad2, capped(rad2, cap2)))
    if chamfer2:
        inner = max(0.001, rad2 - chamfer2)
        stations.append((back + abs(chamfer2), inner, capped(inner, None if cap2 is None else cap2 - chamfer2)))
    return stations


# Plane-geometry helpers that were private to `pybosl2.shapes2d.base` until T50, moved here so
# `arc()` -- which is 205 lines of trigonometry returning a `Path2D`, and builds nothing -- could
# move out of a backend module with them. They join `arc_points`, `frag_count` and
# `circle_from_3pts`, which are the same kind of thing and were already here.


def circle_from_corner(corner: "PathLike", radius: float) -> list[float]:
    """Return the centre of a circle of *radius* tangent to both arms of a corner.

    Args:
        corner: Three points -- the arms meet at the middle one. Typed `PathLike` because this is an
            L0 arithmetic helper and its callers have already run `require_path` (SPEC C-7c).
        radius: The circle's radius.

    Returns:
        The centre, on the corner's angle bisector.

    """
    p0, p1, p2 = corner
    v1 = unit([p0[0] - p1[0], p0[1] - p1[1]])
    v2 = unit([p2[0] - p1[0], p2[1] - p1[1]])
    bis = unit([v1[0] + v2[0], v1[1] + v2[1]])
    half_ang = math.acos(max(-1.0, min(1.0, v1[0] * bis[0] + v1[1] * bis[1])))
    dist = radius / math.sin(half_ang)
    return [p1[0] + bis[0] * dist, p1[1] + bis[1] * dist]


def det2(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Return the 2-D cross product a x b -- sign gives the turn direction (z of the 3-D cross).

    Args:
        vec_a: The first vector.
        vec_b: The second.

    Returns:
        The scalar cross product.

    """
    return float(vec_a[0] * vec_b[1] - vec_a[1] * vec_b[0])


def sign(value: float) -> int:
    """Return -1, 0 or 1 according to the sign of *value*.

    Args:
        value: The number to test.

    Returns:
        Its sign.

    """
    value = float(value)
    return (value > 0) - (value < 0)


def norm_halign(halign: "HAlign | str") -> HAlign:
    """Return *halign* as a :class:`~pybosl2.enums.HAlign`, refusing an unknown spelling.

    Args:
        halign: the alignment, as the enum or one of its string spellings.

    Returns:
        The enum member.

    Raises:
        Bosl2ValueError: If *halign* is not one of them.

    """
    try:
        return HAlign(str(halign).lower())
    except ValueError:
        raise Bosl2ValueError(
            f"halign={halign!r} is not a horizontal alignment; use one of "
            f"{[m.value for m in HAlign]} or the HAlign enum."
        ) from None


def norm_valign(valign: "VAlign | str") -> VAlign:
    """Return *valign* as a :class:`~pybosl2.enums.VAlign`, refusing an unknown spelling.

    Args:
        valign: the alignment, as the enum or one of its string spellings.

    Returns:
        The enum member.

    Raises:
        Bosl2ValueError: If *valign* is not one of them.

    """
    try:
        return VAlign(str(valign).lower())
    except ValueError:
        raise Bosl2ValueError(
            f"valign={valign!r} is not a vertical alignment; use one of "
            f"{[m.value for m in VAlign]} or the VAlign enum. ``baseline`` is the typographic "
            f"origin; ``center`` centres the em box."
        ) from None


def norm_text_anchor_type(atype: "TextAnchorType | str") -> TextAnchorType:
    """Return *atype* as a :class:`~pybosl2.enums.TextAnchorType`, refusing anything else.

    Args:
        atype: what a y-centred anchor means, as the enum or its string spelling.

    Returns:
        The enum member.

    Raises:
        Bosl2ValueError: If *atype* is neither.

    """
    try:
        return TextAnchorType(str(atype).lower())
    except ValueError:
        raise Bosl2ValueError(
            f"atype={atype!r} is not a text anchor type; use {[m.value for m in TextAnchorType]} "
            f"or the TextAnchorType enum. ``baseline`` makes a zero Y anchor sit on the baseline, "
            f"``ycenter`` makes it centre the text."
        ) from None


def text_placement(
    anchor: "Anchor | Sequence[float] | str",
    halign: "HAlign | str | None",
    valign: "VAlign | str | None",
    atype: "TextAnchorType | str" = TextAnchorType.BASELINE,
) -> tuple[list[float], HAlign, VAlign]:
    """Return the anchor vector and the typographic alignment for 3-D text, on either backend.

    `text3d` is built twice, once per backend (SPEC PAR-1, B-10), and the half of its placement
    that is not geometry lives here so there is one convention rather than two spellings of it
    (PAR-4): the anchor's X and Y components say which corner of the glyph box the origin sits at,
    which is what the font engine is told through `halign`/`valign`, and an explicit
    `halign=`/`valign=` overrides them. The Z component is handed back untouched, because each
    backend applies the anchor offset in its own idiom.

    *anchor* also accepts a string, to accommodate this port's former
    ``anchor: str = "baseline[-1,0,-1]"`` default: the bracketed vector is read out of it, and a
    string carrying none falls back to LEFT, which is BOSL2's own
    ``default(anchor, center?CENTER:LEFT)`` (T39). :func:`anchor_vector` refuses a string outright,
    and that is the right answer everywhere else -- this is the one call that still has to read the
    old spelling.

    Args:
        anchor: The anchor, as a vector, an :class:`~pybosl2._edges_lang.Anchor`, or the legacy
            string form.
        halign: The caller's horizontal alignment, or None to derive it from *anchor*.
        valign: The caller's vertical alignment, or None to derive it from *anchor*.
        atype: What a y-centred anchor means -- :attr:`~pybosl2.enums.TextAnchorType.BASELINE`
            (BOSL2's default: the letters sit on the origin) or
            :attr:`~pybosl2.enums.TextAnchorType.YCENTER` (they straddle it).

    Returns:
        ``(anchor vector, halign, valign)``.

    """
    if isinstance(anchor, str):
        start, end = anchor.find("["), anchor.find("]")
        if start >= 0 and end > start:
            vector = [float(v) for v in anchor[start + 1 : end].split(",")]
        else:
            vector = [-1.0, 0.0, 0.0]
    elif isinstance(anchor, Anchor):
        vector = [float(v) for v in anchor.vector]
    else:
        vector = [float(v) for v in anchor]
    horizontal = (
        norm_halign(halign)
        if halign is not None
        else (HAlign.LEFT if vector[0] < 0 else HAlign.RIGHT if vector[0] > 0 else HAlign.CENTER)
    )
    # A zero Y anchor is the one case `atype` decides, and it is why `anchor=CENTER` alone does not
    # centre text: BOSL2 defaults `atype` to "baseline", so the letters sit on the origin rather
    # than straddle it. `TextAnchorType.YCENTER` -- what `text3d(center=True)` selects -- makes it
    # mean the em box's middle (T152, SPEC B2-1).
    middle = VAlign.BASELINE if norm_text_anchor_type(atype) is TextAnchorType.BASELINE else VAlign.CENTER
    vertical = (
        norm_valign(valign)
        if valign is not None
        else (VAlign.BOTTOM if vector[1] < 0 else VAlign.TOP if vector[1] > 0 else middle)
    )
    return vector, horizontal, vertical


# ---------------------------------------------------------------------------
# Lofted prisms: the sections both backends read, checked once (SPEC PAR-4)
# ---------------------------------------------------------------------------
#
# A loft between corresponding sections is two very different constructions -- a vertex array on
# the CSG side, an interpolated field on the SDF side -- over one set of numbers. What the numbers
# have to satisfy is neither backend's business: the sections correspond vertex by vertex, each is
# a closed ring of at least three points, and the stations increase. Checking that twice would be
# two chances to disagree about what a loft is, which is what PAR-4 is about (T154).


def plan_lofted_prism(
    sections: "Sequence[Sequence[Sequence[float]]]", heights: "Sequence[float]"
) -> tuple[list[list[list[float]]], list[float], int]:
    """Return the sections and stations a loft is built from, checked and consistently wound.

    Args:
        sections: one closed ring of ``[x, y]`` points per station.
        heights: each section's ``z``.

    Returns:
        ``(rings, levels, reference)`` -- the rings all wound the same way, their heights, and the
        index of the section with the most distinct vertices. That one is the *reference*: a ring
        where vertices have merged understates the shape, so anything deciding the section's form
        from coordinates has to decide it there, and its winding is the one every ring takes. Each
        ring's winding cannot be normalised on its own, because reversing one and not another
        destroys the correspondence the loft is built on.

    Raises:
        Bosl2ValueError: If there are fewer than two sections, the counts disagree, a section has
            fewer than three points, there is not one height per section, or the heights do not
            increase -- naming which (SPEC E-4).

    """
    from pybosl2.path2d import Path2D  # deferred: path2d imports this module (PLAN M-5)

    rings = [[[float(point[0]), float(point[1])] for point in section] for section in sections]
    levels = [float(height) for height in heights]
    if len(rings) < 2:
        raise Bosl2ValueError(f"lofted_prism(): a loft needs at least two sections, got {len(rings)}.")
    if len(rings) != len(levels):
        raise Bosl2ValueError(
            f"lofted_prism(): {len(rings)} sections against {len(levels)} heights; each section sits at one height."
        )
    counts = {len(ring) for ring in rings}
    if len(counts) != 1:
        raise Bosl2ValueError(
            f"lofted_prism(): the sections have {sorted(counts)} points. They are interpolated "
            f"vertex by vertex, so the counts must match -- repeat a vertex where one disappears."
        )
    if min(counts) < 3:
        raise Bosl2ValueError(f"lofted_prism(): a section needs at least three points, got {min(counts)}.")
    for low, high in zip(levels, levels[1:], strict=False):
        if not high > low:
            raise Bosl2ValueError(f"lofted_prism(): the heights must increase, and {low:g} is followed by {high:g}.")
    # A SECTION THAT CROSSES ITSELF IS NOT A SECTION, and both backends would read it differently
    # -- a mesh happily triangulates a bow tie while a field decomposes it into something else, so
    # the two would describe different solids from the same numbers. It is detectable, so it is an
    # error (SPEC E-8): `Rail` built a self-intersecting polyhedron for any tall, narrow rail,
    # where its waist vertices cross the centreline, and nothing noticed for the whole campaign.
    for index, ring in enumerate(rings):
        distinct = [point for i, point in enumerate(ring) if point != ring[i - 1]]
        if len(distinct) >= 3 and not Path2D(distinct, closed=True).is_simple():
            raise Bosl2ValueError(
                f"lofted_prism(): section {index} crosses itself, so it encloses no single area -- "
                f"a loft needs simple sections. Its points are {[[round(c, 4) for c in p] for p in ring]}."
            )
    reference = max(range(len(rings)), key=lambda i: len({(p[0], p[1]) for p in rings[i]}))
    points = np.asarray(rings[reference])
    nxt = np.roll(points, -1, axis=0)
    clockwise = float(np.sum(points[:, 0] * nxt[:, 1] - nxt[:, 0] * points[:, 1])) <= 0
    if clockwise:
        rings = [list(reversed(ring)) for ring in rings]
    return rings, levels, reference


# ---------------------------------------------------------------------------
# Text along a path: the layout both backends place their glyphs by (SPEC PAR-4)
# ---------------------------------------------------------------------------
#
# `path_text` is almost entirely arithmetic that has nothing to do with either backend. Where each
# letter goes is a question about a *path* -- cut it at the running centre of each glyph, read the
# tangent and normal there, complete a frame from them -- and a path is backend-neutral. The only
# backend-specific steps are "turn this character into a 2-D shape" and "extrude it", which is
# eight lines on each side.
#
# So the plan is computed once, here, and the two constructors consume it. The alternative was a
# second transcription of some seventy lines of BOSL2 port, which is what PAR-4 says not to do and
# what T145 avoided for the typographic half of `text3d` with :func:`text_placement` just above.


def frame_map(
    x: "Sequence[float] | None" = None,
    y: "Sequence[float] | None" = None,
    z: "Sequence[float] | None" = None,
) -> np.ndarray:
    """Return the 4x4 rotation whose columns are the given orthonormal axes (BOSL2 ``frame_map()``).

    Give any two of *x*/*y*/*z* as 3-vectors and the third is completed by the cross product, in
    BOSL2's order: a missing X is ``cross(y, z)``, a missing Y is ``cross(z, x)``, a missing Z is
    ``cross(x, y)``. The order matters -- the other two give a left-handed frame.

    One spelling, used by :func:`pybosl2.skin.frame_map` (which is the public name for it) and by
    :func:`plan_path_text`. There had been two identical ports of this rule, one here-ish in
    `pybosl2/skin.py` and one private to `pybosl2/shapes3d/extrusions.py`, and a third backend
    would have made it three (SPEC PAR-4).

    Args:
        x: The X axis, or None to complete it.
        y: The Y axis, or None to complete it.
        z: The Z axis, or None to complete it.

    Returns:
        The 4x4 change-of-basis matrix.

    Raises:
        Bosl2ValueError: If fewer than two axes are given, which leaves the frame undetermined.

    """
    if sum(axis is not None for axis in (x, y, z)) < 2:
        raise Bosl2ValueError(
            "frame_map(): give any two of x=, y= and z= as 3-vectors; the third is completed by the cross product."
        )
    # Each branch completes its missing axis from the two that are present, so the three locals
    # below are arrays rather than `ndarray | None`. The nine `assert`s this rule carried in
    # `pybosl2/skin.py` were narrowing exactly that, which the structure now does on its own.
    if x is None:
        y_unit, z_unit = unit(y), unit(z)
        x_unit = np.cross(y_unit, z_unit)
    elif y is None:
        x_unit, z_unit = unit(x), unit(z)
        y_unit = np.cross(z_unit, x_unit)
    elif z is None:
        x_unit, y_unit = unit(x), unit(y)
        z_unit = np.cross(x_unit, y_unit)
    else:
        x_unit, y_unit, z_unit = unit(x), unit(y), unit(z)
    matrix = np.eye(4)
    matrix[:3, :3] = np.column_stack([x_unit, y_unit, z_unit])
    return matrix


def point3d(vector: "Sequence[float]") -> list[float]:
    """Return *vector* as three components, padding a 2-D one with ``z = 0``.

    Args:
        vector: A 2- or 3-component point.

    Returns:
        Its 3-D form.

    """
    return list(vector) if len(vector) >= 3 else [vector[0], vector[1], 0.0]


def _cut_interp(cuts: "Sequence[Any]", path: "PathLike", data: "Sequence[Sequence[float]]") -> list[list[float]]:
    """Port of BOSL2's ``_cut_interp()``: interpolate a per-path-vertex vector array to the cuts.

    Each cut point lies on the segment ending at ``cut.next_index``, so the fraction along that
    segment is read off whichever coordinate changes most (the one least sensitive to rounding)
    and used to blend the two endpoints' vectors.

    Args:
        cuts: The cut points, as :meth:`pybosl2.path3d.Path3D.cut_points` returns them.
        path: The path they were cut from.
        data: One vector per path vertex.

    Returns:
        One interpolated vector per cut point.

    """
    out = []
    for entry in cuts:
        idx = entry.next_index
        start, end, here = path[idx - 1], path[idx], entry.point
        axis = max(range(len(end)), key=lambda k: abs(end[k] - start[k]))
        factor = (here[axis] - start[axis]) / (end[axis] - start[axis])
        out.append([(1 - factor) * a + factor * b for a, b in zip(data[idx - 1], data[idx], strict=False)])
    return out


def _broadcast_dir(
    value: "Sequence[float] | Sequence[Sequence[float]] | None", dim: int, path: "PathLike", label: str
) -> list[list[float]] | None:
    """Broadcast a ``normal=``/``top=`` argument to one vector per path point.

    Accepts nothing (``None``), a single vector, or a list of one vector per path point, mirroring
    BOSL2's ``normalok``/``topok`` checks -- including the "3-vector with ``z == 0`` on a 2-D path"
    form, which BOSL2 accepts and callers write.

    Args:
        value: What the caller passed.
        dim: 2 or 3, the dimension of the path.
        path: The path, for the per-point length.
        label: ``"normal"`` or ``"top"``, for the message.

    Returns:
        One vector per path point, or None if *value* was None.

    Raises:
        Bosl2ValueError: If *value* is neither a single vector nor one per path point.

    """
    if value is None:
        return None
    # A single vector and a list of them have the same Python shape, so the narrowing is the
    # `is_vector` check itself and `cast` is how that is told to the type checker.
    one = cast("Sequence[float]", value)
    if is_vector(one, dim):
        return [[float(v) for v in one]] * len(path)
    if dim == 2 and is_vector(one, 3) and abs(one[2]) < 1e-9:
        return [[float(one[0]), float(one[1])]] * len(path)
    if isinstance(value, list) and len(value) == len(path) and all(is_vector(p, dim) for p in value):
        return [[float(v) for v in p] for p in value]
    raise Bosl2ValueError(
        f'path_text(): "{label}" must be a length-{dim} vector or a list of {len(path)} such vectors matching the path.'
    )


class GlyphPlacement(NamedTuple):
    """Where one character of a :func:`plan_path_text` layout goes, in whatever geometry.

    Attributes:
        char: The character to build.
        advance: The width the layout gave it; the glyph is centred on that width, so a
            constructor draws it at ``halign="left"`` and shifts it back by half of this.
        matrix: The 4x4 frame that turns the glyph onto the path.
        point: The point on the path to translate it to, always 3 components.

    """

    char: str
    advance: float
    matrix: list[list[float]]
    point: list[float]


def _refuse_bad_path_text(
    text: str,
    size: float,
    dim: int,
    *,
    thickness: float | None,
    offset: float,
    reverse: bool,
    normal: object,
    top: object,
) -> None:
    """Raise for every `path_text` argument combination BOSL2 rejects, in BOSL2's order.

    Order matters and is the reason this is one function rather than a check beside each use: the
    first question is "is there any text at all", and resolving the letter widths before asking it
    turns `path_text(path, "")` into a complaint about widths.

    Args:
        text: The string to lay out.
        size: The font size.
        dim: 2 or 3, the dimension of the path.
        thickness: Letter depth, which only a 3-D path has.
        offset: Shift towards the reader, which only a 3-D path has.
        reverse: Flip the letters, which only a 3-D path has.
        normal: Direction towards the reader, which only a 3-D path has.
        top: Direction towards the top of the text.

    Raises:
        Bosl2ValueError: For empty text, a non-scalar or non-positive *size*, both *normal* and
            *top*, a path that is neither 2-D nor 3-D, or a 3-D-only argument on a 2-D path.

    """
    if not text:
        raise Bosl2ValueError("path_text(): text must be non-empty.")
    if isinstance(size, (list, tuple)):
        raise Bosl2ValueError(
            "path_text(): size= is one number for the whole string; per-character widths go in lettersize=."
        )
    if not size > 0:
        raise Bosl2ValueError("path_text(): must give positive text size.")
    if not (normal is None or top is None):
        raise Bosl2ValueError('path_text(): cannot define both "normal" and "top".')
    if dim not in (2, 3):
        raise Bosl2ValueError("path_text(): must supply a 2d or 3d path.")
    if dim == 2:
        if thickness is not None:
            raise Bosl2ValueError("path_text(): cannot give a thickness with a 2d path.")
        if reverse:
            raise Bosl2ValueError("path_text(): reverse not allowed with a 2d path.")
        if offset != 0:
            raise Bosl2ValueError("path_text(): cannot give offset with a 2d path.")
        if normal is not None:
            raise Bosl2ValueError('path_text(): cannot define "normal" for a 2d path, only "top".')


def _letter_run(
    text: str,
    lettersize: "float | Sequence[float] | None",
    kern: "float | Sequence[float]",
    advances: "Callable[[], Sequence[float]] | None",
) -> tuple[list[float], list[float], float]:
    """Return the per-letter widths, their running centres, and the length of the whole run.

    Each letter is centred on its own width, and the kerning accumulates between them rather than
    scaling them, which is BOSL2's arithmetic.

    Args:
        text: The string to lay out.
        lettersize: One width for every letter, or one per letter, or None to measure.
        kern: One adjustment between every pair of letters, or one per gap.
        advances: Measures the widths when *lettersize* is None; see :func:`plan_path_text`.

    Returns:
        ``(widths, centres, length)``.

    Raises:
        Bosl2ValueError: If *lettersize* or *kern* is a list of the wrong length, or if there is
            no way to measure the widths.

    """
    letters = len(text)
    if lettersize is not None:
        widths = (
            [float(cast("float", lettersize))] * letters
            if is_num(lettersize)
            else [float(v) for v in cast("Sequence[float]", lettersize)]
        )
        if len(widths) != letters:
            raise Bosl2ValueError("path_text(): lettersize list must have one entry per character.")
    elif advances is not None:
        widths = [float(v) for v in advances()]
    else:
        # Not "this build has no textmetrics", which is what this said until T146 and was wrong in
        # both halves: the build has it, the caller had not asked for it, and `size=` -- the
        # parameter the message sent them to -- refuses a list under its own name two checks back.
        raise Bosl2ValueError(
            "path_text(): the letter widths are not known -- pass lettersize= as one width or one "
            "per character, or textmetrics=True to measure them from the font."
        )

    kerns = (
        [float(cast("float", kern))] * (letters - 1)
        if is_num(kern)
        else [float(v) for v in cast("Sequence[float]", kern)]
    )
    if len(kerns) != letters - 1:
        raise Bosl2ValueError("path_text(): kern must be a scalar or a list of length len(text)-1.")

    centres: list[float] = []
    along = 0.0
    kerned = 0.0
    for i in range(letters):
        centres.append(along + kerned + widths[i] / 2.0)
        along += widths[i]
        if i < letters - 1:
            kerned += kerns[i]
    return widths, centres, along + kerned


def _glyph_frame(
    tangent: "Sequence[float]",
    dim: int,
    *,
    square_to: "Sequence[float] | None",
    top: "Sequence[float] | None",
    normal: "Sequence[float]",
) -> np.ndarray:
    """Return the 4x4 that turns a glyph drawn flat in XY onto the path at one cut point.

    The glyph's X axis is the tangent with its component along *square_to* taken out, so a path
    that climbs still carries upright letters rather than letters tilted with it. Its Y axis is
    *top* when the caller gave one; otherwise the frame is completed from the normal, which is
    what makes `normal=` turn the letters to face a direction rather than stand them on it.

    Args:
        tangent: The path's direction at the cut point.
        dim: 2 or 3, the dimension of the path.
        square_to: The direction to keep the letters square to -- the caller's ``top=``, or their
            ``normal=``, or None with neither, in which case the tangent is used as it comes.
        top: The glyph's Y axis, when the caller gave ``top=``; None otherwise.
        normal: The path's normal at the cut point, already signed for ``reverse=``.

    Returns:
        The 4x4 frame.

    """
    if square_to is None:
        adjustment = [0.0] * dim
    else:
        projection = sum(a * b for a, b in zip(tangent, square_to, strict=False)) / sum(v * v for v in square_to)
        adjustment = [projection * v for v in square_to]
    x_axis = [tangent[k] - adjustment[k] for k in range(dim)]
    if dim == 3:
        return frame_map(x=x_axis, y=top, z=None if top is not None else normal)
    return frame_map(x=point3d(x_axis), y=point3d(top if top is not None else [-v for v in normal]))


def plan_path_text(
    path: "PathLike",
    text: str,
    *,
    size: float = 10,
    thickness: float | None = None,
    lettersize: "float | Sequence[float] | None" = None,
    offset: float = 0,
    reverse: bool = False,
    normal: "Sequence[float] | Sequence[Sequence[float]] | None" = None,
    top: "Sequence[float] | Sequence[Sequence[float]] | None" = None,
    center: bool = False,
    kern: "float | Sequence[float]" = 0,
    advances: "Callable[[], Sequence[float]] | None" = None,
) -> tuple[int, float, list[GlyphPlacement]]:
    """Lay *text* out along *path*, returning where each glyph goes (SPEC PAR-4).

    The whole of BOSL2's ``path_text()`` except the two steps that need a backend: making a glyph
    and extruding it. Both ``pybosl2.shapes3d.path_text`` and ``pybosl2.sdf.shapes3d.path_text``
    call this and then build the placements it returns, so the two cannot drift apart.

    *advances* is how the letter widths are measured when the caller did not give *lettersize*: a
    zero-argument callable the constructor supplies, already bound to its own text, font and size.
    It is injected rather than called from here because measuring a font needs the host's font
    engine, which is an L3 reach this module does not have and must not grow (SPEC A-1, B-10).

    Args:
        path: The path to lay the text along: a ``Path2D``, a ``Path3D``, or the raw points of
            either. A 2-D path lays the letters flat; a 3-D path stands them up.
        text: The string to lay out.
        size: Font size, one number for the whole string.
        thickness: Letter depth for a 3-D path; refused for a 2-D one. ``None`` means 1.
        lettersize: One width for every letter, or one per letter. Omitted, *advances* measures
            them, and with neither the call raises.
        offset: Distance to shift the letters towards the reader (3-D paths only).
        reverse: Flip the letters to face the other way (3-D paths only).
        normal: Direction(s) towards the reader (3-D paths only).
        top: Direction(s) towards the top of the text.
        center: Centre the text on the path instead of starting at its first point.
        kern: One adjustment between every pair of letters, or one per gap.
        advances: Measures the per-character widths when *lettersize* is omitted.

    Returns:
        ``(dim, thickness, placements)`` -- the path's dimension (2 or 3), the letter depth to
        extrude by, and one :class:`GlyphPlacement` per character.

    Raises:
        Bosl2ValueError: For anything :func:`_refuse_bad_path_text` or :func:`_letter_run` rejects,
            or a path too short to carry the text.

    """
    from pybosl2.path2d import Path2D
    from pybosl2.path3d import Path3D

    dim = len(path[0])
    _refuse_bad_path_text(text, size, dim, thickness=thickness, offset=offset, reverse=reverse, normal=normal, top=top)
    widths, centres, textlength = _letter_run(text, lettersize, kern, advances)

    # A bare point list is indexable, so it survives every check above and only falls over at
    # perimeter()/cut_points() below, which are Path methods. Promote it rather than crash.
    if not isinstance(path, (Path2D, Path3D)):
        path = Path2D(path) if dim == 2 else Path3D(path)

    perimeter = path.perimeter()
    if textlength > perimeter:
        raise Bosl2ValueError("path_text(): path is too short for the text.")
    start = (perimeter - textlength) / 2.0 if center else 0.0
    # `direction=True` is what fills in each cut's `direction` and `normal`; both are typed
    # optional because the flag is runtime data, so the two reads below say so once here rather
    # than carrying an ignore each.
    cuts = path.cut_points([start + c for c in centres], direction=True)

    given_normals = _broadcast_dir(normal, 3, path, "normal")
    given_tops = _broadcast_dir(top, dim, path, "top")
    if given_normals is None:
        sign_of = 1.0 if reverse else -1.0
        normals = [[sign_of * float(v) for v in cast("Sequence[float]", cut.normal)] for cut in cuts]
    else:
        normals = _cut_interp(cuts, path, given_normals)
    tops = None if given_tops is None else _cut_interp(cuts, path, given_tops)

    placements = []
    for i, char in enumerate(text):
        # With no `top=`, a user-given `normal=` is what the letters are kept square to -- but it
        # is still the frame's Z, not its Y. Conflating the two turns the letters onto their backs,
        # which is the one thing `tests/test_shapes3d.py` measures about `normal=`.
        top_here = tops[i] if tops is not None else None
        square_to = top_here if top_here is not None else (normals[i] if given_normals is not None else None)
        tangent = [float(v) for v in cast("Sequence[float]", cuts[i].direction)]
        matrix = _glyph_frame(tangent, dim, square_to=square_to, top=top_here, normal=normals[i])
        placements.append(
            GlyphPlacement(char, widths[i], [[float(v) for v in row] for row in matrix], point3d(cuts[i].point))
        )
    return dim, (1.0 if thickness is None else float(thickness)), placements


def rim_wall_angle(radius1: float, radius2: float, length: float) -> float:
    """Degrees the cone wall leans in, going up -- BOSL2's ``vang``; zero for a straight wall.

    Args:
        radius1: Radius at the bottom end.
        radius2: Radius at the top end.
        length: Length of the cylinder along its axis.

    Returns:
        The lean in degrees, positive when the solid narrows towards the top.

    """
    return math.degrees(math.atan2(radius1 - radius2, length))


def rim_fillet_centre(radius1: float, radius2: float, length: float, amount: float, *, top: bool) -> list[float]:
    """Centre of a rim fillet: tangent to the end face *and* tangent to the cone wall.

    BOSL2 fits the fillet as the corner arc of ``[inner, corner, far end]`` (``arc(r=, corner=)``
    in ``_cyl_path``), so it touches both legs. Placing the centre at ``radius - amount`` instead
    puts it on the vertical line through the *nominal* radius, which is the same point only when
    the wall is vertical: on a 10-to-2 cone with a 3mm rounding the two are 1.32mm apart. This
    reduces to ``radius - amount`` when ``radius1 == radius2``, so a straight wall -- the only
    case any test of the rim used before -- is unchanged by construction.

    Args:
        radius1: Radius at the bottom end.
        radius2: Radius at the top end.
        length: Length of the cylinder along its axis.
        amount: The fillet radius.
        top: Place the fillet at the top rim rather than the bottom.

    Returns:
        The fillet centre as ``[radial, axial]`` in profile coordinates.

    """
    slant = math.hypot(radius2 - radius1, length)
    if top:
        return [radius2 - amount * ((radius2 - radius1) + slant) / length, length / 2 - amount]
    return [radius1 + amount * ((radius2 - radius1) - slant) / length, -length / 2 + amount]


def law_of_sines(side: float, opposite: float, other: float) -> float:
    """BOSL2 ``law_of_sines(a=side, A=opposite, B=other)`` -- the side facing *other*.

    Args:
        side: The known side length.
        opposite: The angle facing *side*, in degrees.
        other: The angle facing the side to return, in degrees.

    Returns:
        The length of the side facing *other*.

    """
    return side * math.sin(math.radians(other)) / math.sin(math.radians(opposite))


def rim_chamfer_legs(
    amount: float, angle: float | None, from_end: bool, vang: float, *, top: bool
) -> tuple[float, float, float]:
    """Return a rim chamfer's three offsets from the corner: inward, then out along the cone wall.

    Two things here are BOSL2's and used to be neither backend's. The cut's far end lies **on the
    wall** -- BOSL2 writes it ``[r, +-l/2] + polar(leg, 90 + vang)`` -- and not on the vertical
    line through the nominal radius, which is where both backends put it: 0.39mm out on an 8-to-4
    cone at the default angle and 2.12mm at 60 degrees. And ``from_end`` measures the cut *along
    the side face*, which is what the BOSL2 manual says it does; both backends read it as the
    cut's own hypotenuse, so ``from_end=True`` was wrong even on a straight cylinder -- 0.59mm at
    the default 45 degrees, 1.73mm at 30.

    Each end sees the lean with its own sign, which is why BOSL2 writes the default angle as
    ``45 + vang/2`` at the bottom and ``45 - vang/2`` at the top; the cut then runs from the
    corner along the wall, at ``90 + vang`` from the bottom and ``270 + vang`` from the top.

    Args:
        amount: The chamfer size.
        angle: The chamfer angle in degrees, or None for BOSL2's taper-aware default.
        from_end: Measure *amount* along the side face rather than inward from the edge.
        vang: The wall's lean in degrees, from :func:`rim_wall_angle`.
        top: Describe the top rim rather than the bottom.

    Returns:
        ``(radial, wall_radial, wall_axial)`` -- how far the cut reaches inward from the nominal
        radius, and the wall-side point's offset from the corner in profile coordinates.

    """
    lean = -vang if top else vang
    ang = 45.0 + lean / 2 if angle is None else angle
    other = 90.0 + lean - ang
    radial = law_of_sines(amount, ang, other) if from_end else amount
    leg = abs(amount) if from_end else abs(law_of_sines(amount, other, ang))
    along = math.radians((270.0 if top else 90.0) + vang)
    return radial, math.cos(along) * leg, math.sin(along) * leg


def rim_chamfer_points(
    radius: float, length: float, amount: float, angle: float | None, from_end: bool, vang: float, *, top: bool
) -> list[list[float]]:
    """Return the chamfer's two profile points, in the order a profile walks them.

    Args:
        radius: The nominal radius at this end.
        length: Length of the cylinder along its axis.
        amount: The chamfer size.
        angle: The chamfer angle in degrees, or None for BOSL2's taper-aware default.
        from_end: Measure *amount* along the side face rather than inward from the edge.
        vang: The wall's lean in degrees, from :func:`rim_wall_angle`.
        top: Describe the top rim rather than the bottom.

    Returns:
        The two points as ``[radial, axial]`` pairs.

    """
    radial, wall_r, wall_z = rim_chamfer_legs(amount, angle, from_end, vang, top=top)
    end = length / 2 if top else -length / 2
    inner = [radius - radial, end]
    on_wall = [radius + wall_r, end + wall_z]
    return [on_wall, inner] if top else [inner, on_wall]


def rim_widest_radius(
    radius1: float,
    radius2: float,
    length: float,
    amount: float,
    *,
    top: bool,
    chamfer: "tuple[float, float, float] | None" = None,
) -> float:
    """How far out one treated rim actually reaches, which is no longer its nominal radius.

    A rim treatment cuts the corner off, so the widest ring of a treated cone lies **inside** the
    nominal radius -- and the fillet reaches its own widest point only at the *wider* end, because
    that is the end whose arc sweeps through the horizontal. A fillet centred at ``c`` runs from
    the end face round to its tangent point on the wall; the horizontal lies inside that span when
    the wall leans away from this end, so the reach is ``c + amount`` there and the tangent point
    ``c + amount cos(vang)`` otherwise.

    **This is the bound T130 invalidated and did not notice.** Under the superseded rule the centre
    sat at ``radius - amount``, so the arc's widest point was the nominal radius *exactly* and
    ``max(radius1, radius2)`` was tight by construction. With the centre on the corner's incentre
    it is **0.688 too wide** on a 10-to-4 cone with a 2mm rounding and 1.032 with a 3mm one, against
    the 0.35 `tests/test_sdf_bounds_are_tight.py` allows -- and the three bounds lists that would
    have caught it all pair a taper with an untreated rim or a treatment with a straight wall. That
    is the blind spot T130's own record describes, in the one place its author did not look (T132).

    Args:
        radius1: Radius at the bottom end.
        radius2: Radius at the top end.
        length: Length along the axis.
        amount: The rounding radius, or the chamfer size when *chamfer* is given. Zero leaves the
            rim untreated, and the nominal radius is then the answer.
        top: Describe the top rim rather than the bottom.
        chamfer: The ``(radial, wall_radial, wall_axial)`` triple :func:`rim_chamfer_legs` returns
            for this end, when the rim is chamfered rather than rounded.

    Returns:
        The largest radial coordinate this rim's profile reaches.

    """
    nominal = radius2 if top else radius1
    if not amount:
        return nominal
    if chamfer is not None:
        # A chamfer is two points: one inset along the end face, one on the wall. The wall point is
        # the further out of the two whenever the wall leans away from this end.
        return max(nominal - chamfer[0], nominal + chamfer[1])
    vang = rim_wall_angle(radius1, radius2, length)
    centre = rim_fillet_centre(radius1, radius2, length, amount, top=top)[0]
    leans_away = vang < 0 if top else vang > 0
    if leans_away:
        return centre + amount
    return centre + amount * math.cos(math.radians(vang))


def dash_segments_3d(
    path: "PathLike",
    dashpat: "Sequence[float] | None" = None,
    closed: bool | None = None,
    fit: bool = True,
) -> "tuple[list[list[list[float]]], bool]":
    """Cut *path* into the dash segments a dashed stroke draws, and say whether it is closed.

    This is the whole of a dashed stroke that is not a stroke: picking where the pattern falls and
    interpolating the polyline at those distances. It is plane-and-space arithmetic with no backend
    in it, which is why it lives here rather than in `pybosl2._stroke3d`, where it used to -- a
    dashed stroke is a dash *table* plus one ordinary stroke per entry, and only the stroke needs a
    backend. Keeping it here is what lets :meth:`pybosl2.path3d.Path3D.dashed_stroke` follow the
    active backend the way :meth:`~pybosl2.path3d.Path3D.stroke` does (T133, SPEC A-6, PAR-1).

    Args:
        path: The path to cut.
        dashpat: Alternating on and off lengths; ``[3, 3]`` when omitted.
        closed: Join the last point back to the first; the path's own flag when omitted.
        fit: Stretch the pattern so a whole number of dashes fits the path.

    Returns:
        A ``(segments, closed)`` pair. Each segment is a two-point ``[[x, y, z], [x, y, z]]`` dash.
        **An empty segment list means the pattern never cut the path**, so the caller strokes it
        whole rather than drawing nothing.

    Raises:
        Bosl2ValueError: If *path* has fewer than two points, or *dashpat* sums to no length --
            `dashpat=[0, 0]` reaches the second of those.

    """
    dpat = list(dashpat) if dashpat else [3.0, 3.0]
    if len(dpat) % 2 == 1:
        dpat = dpat + [0.0]

    pts = [list(map(float, p)) for p in path]
    if len(pts) < 2:
        raise Bosl2ValueError("dashed_stroke(): need at least 2 points.")
    is_closed = closed if closed is not None else bool(getattr(path, "closed", False))
    raw = pts + [pts[0]] if is_closed else pts

    seg_lengths = [
        math.hypot(math.hypot(b[0] - a[0], b[1] - a[1]), b[2] - a[2]) for a, b in zip(raw[:-1], raw[1:], strict=True)
    ]
    plen = math.fsum(seg_lengths)
    dlen = math.fsum(float(x) for x in dpat)
    if dlen < 1e-12:
        # `Bosl2Solid(None)` was returned here once, and that is not an empty solid -- it is a
        # solid that cannot be used: `bounds()` raises and `vnf()` raises `AttributeError` on
        # NoneType. There is no usable empty solid to hand back, so a pattern with no length is
        # refused where it is given, per SPEC E-4 (T124).
        raise Bosl2ValueError(
            f"dashed_stroke(): the dash pattern needs a positive total length, got "
            f"dashpat={dpat} which sums to {dlen:g}. Give at least one positive on/off length, "
            f"such as dashpat=[3, 3]."
        )

    cuts = _dash_cut_distances(dpat, dlen, plen, fit=fit, closed=is_closed)
    if not cuts:
        return [], is_closed

    cut_starts = [0.0]
    for seg in seg_lengths:
        cut_starts.append(cut_starts[-1] + seg)

    dashes: list[list[list[float]]] = []
    for index in range(0, len(cuts) - 1, 2):
        if cuts[index] >= plen - 1e-9:
            break
        start = cuts[index]
        end = cuts[min(index + 1, len(cuts) - 1)]
        dashes.append(
            [
                _point_along_3d(raw, seg_lengths, cut_starts, start),
                _point_along_3d(raw, seg_lengths, cut_starts, end),
            ]
        )
    return dashes, is_closed


def _dash_cut_distances(
    dpat: "list[float]",
    dlen: float,
    plen: float,
    *,
    fit: bool,
    closed: bool,
) -> list[float]:
    """Return the distances along a path of length *plen* at which the pattern *dpat* turns on or off.

    Args:
        dpat: The dash pattern, an even number of alternating on and off lengths.
        dlen: The pattern's total length (its sum), which the caller has already checked positive.
        plen: The path's length.
        fit: Stretch the pattern so a whole number of repeats fits the path.
        closed: Whether the path joins back to its start, which costs it the leading dash.

    Returns:
        The cut distances, ascending and de-duplicated, excluding the two path ends. **Empty when
        the pattern never cuts the path**, which the caller reads as "draw it whole".

    """
    offsets: list[float] = []
    running = 0.0
    for length in dpat:
        running += float(length)
        offsets.append(running)
    repeats = plen / dlen
    reps = max(1, round(repeats) if fit else math.floor(repeats))
    total = plen if not fit else reps * dlen + (0 if closed else dpat[0])
    scale = plen / total
    return sorted({x for i in range(reps + 1) for off in offsets if 0 < (x := (i * dlen + off) * scale) < plen - 1e-9})


def _point_along_3d(
    pts: "list[list[float]]",
    seg_lengths: "list[float]",
    cut_starts: "list[float]",
    dist: float,
) -> list[float]:
    """Return the point *dist* along the polyline *pts*, interpolating within the segment it lands in."""
    for index, seg_len in enumerate(seg_lengths):
        seg_start, seg_end = cut_starts[index], cut_starts[index + 1]
        if seg_start <= dist <= seg_end:
            t = (dist - seg_start) / seg_len if seg_len > 0 else 0.0
            a, b = pts[index], pts[index + 1]
            return [a[axis] + (b[axis] - a[axis]) * t for axis in range(3)]
    return list(pts[-1])
