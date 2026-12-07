# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Every 2-D constructor against the anchor geometry BOSL2's own source names (SPEC B2-1, C-10).

T159 made the two backends agree about where a flat anchor lands, and closed it for the nine
shapes on `pybosl2.flat`. It also recorded four shapes it had measured and not fixed, all of them
CSG-only, so none is a PAR-5 matter and none was covered by the agreement check: there is no field
twin to disagree with. What they differ from is **BOSL2**.

Read off the real `shapes2d.scad` rather than guessed, and measured one anchor at a time:

| constructor | BOSL2's `attachable` | ours, before | worst gap | at |
|---|---|---|---|---|
| `reuleaux_polygon(sides=3, radius=10)` | `path=path, extent=false` | hull | **5.0586 mm** | `FRONT` |
| `teardrop2d(radius=10)` | `path=path, extent=false` | hull | **5.0000 mm** | `BACK_LEFT` |
| `ring(radius1=10, radius2=6)` | `region=R, extent=false` | the bounding box | **4.1421 mm** | the corners |
| `squircle(size=20)` | `size=size` (`atype` defaults to `"box"`) | hull, no `atype` at all | 2.0711 mm | the corners |

Three things in that table were not known before this task. `teardrop2d`'s worst anchor is the
**diagonal** one, 5.0 mm and not the 0.52 mm recorded at `FRONT_LEFT` -- the hull answered a vertex
of the circular part where the ray crosses 3.54 mm further round. `ring`'s was recorded as "not
measured: `ring` composes two circles and keeps no outline to cast a ray against", and the reason
it is measurable after all is that the ray against a circle *is* the circle: no outline is needed,
which is why the fix is `EllipseAnchor2D` and not a new region class. And `squircle` had no `atype`
parameter, so BOSL2's own default was not merely wrong here, it was unreachable.

The shared shape of all four is the one T159 named for `circle`: **a 2-D anchor should be a
direction, not a bounding box and not a vertex vote.** For the `size=` and `extent=false`
geometries BOSL2's answer is on the anchor's own line through the centre; a hull answer need not
be, and when it is not, asking for `FRONT` moves the shape sideways. A Reuleaux triangle of radius
10 at `anchor=FRONT` moved 5.0 mm sideways, and the drift moved with the facet count.

The instrument is the **realized offset**, read out of the OpenSCAD dump: a constructor's whole
anchoring contribution is the translation it applies, so comparing that translation against the
point BOSL2's rule names tests the thing itself rather than a consequence of it. It is a different
measurement from T159's two -- agreement needs both backends and these shapes have one, and
"landed on the shape" cannot tell a right point on the outline from a wrong one. The dump prints 6
significant digits, so a perfect match measures as a few times 1e-5 rather than 0.

Six digits also cost the instrument one thing, which is worth stating because it shaped the tests:
an exact tie in the path the library builds can be **broken** in the path the dump prints. A
radius-10 teardrop's tip and its two tangent points all reach exactly 10.0 along ``BACK_LEFT``,
and 10.000000 against 10.000028 once printed -- so a hull point recomputed from a dump answers one
of the tied points where the library correctly answers the middle. The `extent=true` rows are
therefore checked on the two properties that survive rounding (the anchor is as far along the
direction as the outline goes, and no further sideways than the points that get there); the
midpoint rule itself is held next door, on a hexagon whose tie is exact in six digits. It is also
why this module's hull-versus-ray control writes the teardrop's tied points out as arithmetic
instead of reading them back.

`cross` is in the table with no BOSL2 column, because BOSL2 has no `cross` to compare against:
its only one is an example in `WRITING_DOCS.md`, `square([size, size/3])` unioned with
`square([size/3, size])`, a bare pair of squares with **no `attachable()` at all** -- which is
where this constructor's arms-at-a-third default comes from, and why there was no upstream rule to
follow. The bounding box was the wrong choice anyway: a cross is concave, so its box corner is out
in a notch, **10 mm** from the outline for `cross(size=30, anchor=BACK_RIGHT)`. Of the three rules
the ray is the only one that lands on the shape at every anchor and every arm width, and it
degenerates to the box when the arms fill the size, so it is the default now; the box is still
reachable as `atype=BOX`, which is what makes the change a default rather than a loss. The hull
was not chosen because its answer changes *kind* with the arm width -- 5 mm clear of an
equal-armed cross, where the two tied extremes straddle the notch, and on a vertex when the arms
differ (T161).
"""

from __future__ import annotations

import math
import re

import pytest

from pybosl2 import flat
from pybosl2 import shapes2d as s2
from pybosl2._backend import use_backend
from pybosl2._edges_lang import Anchor
from pybosl2._helpers import AnchorType, norm_perim_atype
from pybosl2.enums import RectAnchorType
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.path2d import Path2D

#: The nine anchors a flat shape has: the centre, the four edges and the four corners.
ANCHORS = (
    "CENTER",
    "LEFT",
    "RIGHT",
    "FRONT",
    "BACK",
    "FRONT_LEFT",
    "FRONT_RIGHT",
    "BACK_LEFT",
    "BACK_RIGHT",
)

#: The dump prints 6 significant digits, so a perfect match reads as a few times 1e-5, never 0.
TOLERANCE = 1e-3

NUM = r"[-+0-9.e]+"

#: Every 2-D constructor that anchors, the BOSL2 geometry its own `attachable()`/`reorient()` call
#: names, a call to measure it with, and the geometry's parameters where the rule needs them:
#: `("r", (semi_x, semi_y))` and `("size", (width1, height, width2_or_None, shift))`. The `isect`
#: and `extent` rules read the drawn outline out of the same dump, so they need nothing.
RULES: list[tuple[str, str, dict[str, object], tuple[float, ...] | None]] = [
    # `attachable(r=...)`: closed form on the ideal curve, whatever the facet count.
    ("circle", "r", {"radius": 10}, (10.0, 10.0)),
    ("ellipse", "r", {"radius": [10, 6]}, (10.0, 6.0)),
    ("ring", "r", {"radius1": 10, "radius2": 6}, (10.0, 10.0)),
    # `attachable(size=..., size2=..., shift=...)`: the box, or the trapezoid's slanted side.
    ("rect", "size", {"size": [20, 12]}, (20.0, 12.0, None, 0.0)),
    ("square", "size", {"size": 20}, (20.0, 20.0, None, 0.0)),
    ("right_triangle", "size", {"size": [20, 12]}, (20.0, 12.0, None, 0.0)),
    ("squircle", "size", {"size": 20}, (20.0, 20.0, None, 0.0)),
    ("squircle", "size", {"size": [20, 12], "squareness": 0.7}, (20.0, 12.0, None, 0.0)),
    ("trapezoid", "size", {"height": 12, "width1": 20, "width2": 10}, (20.0, 12.0, 10.0, 0.0)),
    ("trapezoid", "size", {"height": 12, "width1": 20, "width2": 10, "shift": 3}, (20.0, 12.0, 10.0, 3.0)),
    # `attachable(path=..., extent=false)`: the farthest crossing of the ray from the centre.
    ("regular_ngon", "isect", {"sides": 5, "radius": 10}, None),
    ("reuleaux_polygon", "isect", {"sides": 3, "radius": 10}, None),
    ("reuleaux_polygon", "isect", {"sides": 5, "radius": 10}, None),
    ("teardrop2d", "isect", {"radius": 10}, None),
    ("teardrop2d", "isect", {"radius": 10, "cap_height": 8}, None),
    # `attachable(path=..., extent=true)`: the extreme point, the midpoint of a tie.
    ("egg", "extent", {"length": 20, "radius1": 6, "radius2": 3, "arc_radius": 30}, None),
    ("glued_circles", "extent", {"radius": 6, "spread": 20}, None),
    ("keyhole", "extent", {"length": 20, "radius1": 8, "radius2": 4}, None),
    ("star", "extent", {"tips": 5, "radius": 20, "inner_radius": 8}, None),
    ("supershape", "extent", {"m1": 4, "radius": 10}, None),
    ("polygon", "extent", {"path": Path2D([[0, 0], [20, 0], [20, 10], [0, 14]])}, None),
    ("squircle", "extent", {"size": 20, "atype": "perim"}, None),
    # Ours, with no BOSL2 counterpart: see the module docstring.
    ("cross", "isect", {"size": 30}, None),
    ("cross", "isect", {"size": [30, 20], "arm_width": [10, 6]}, None),
]

#: What `pybosl2.shapes2d` exposes that has no anchor to check, each for a stated reason. Anything
#: that is in neither this set nor `RULES` fails `test_every_two_d_name_is_accounted_for`, so a new
#: 2-D shape cannot arrive without someone deciding what its anchor measures against.
NOT_ANCHORED = {
    # Classes and enums, not constructors.
    "AnchorType": "a type, not a shape",
    "Bosl2Shape2D": "a type, not a shape",
    "CsgShape2D": "a type, not a shape",
    # Paths and point lists: no shape, so nothing to attach to.
    "arc": "returns a path; BOSL2's `arc()` has no `attachable()` either",
    "rect_path": "returns a path, anchored by the same box rule `rect` uses",
    "jittered_poly": "returns a list of points",
    # `regular_ngon` under three fixed side counts; the rule is checked through it.
    "hexagon": "regular_ngon(sides=6)",
    "octagon": "regular_ngon(sides=8)",
    "pentagon": "regular_ngon(sides=5)",
    # Operators over an existing shape, which carry the operand's own anchoring.
    "fill": "an operator, not a constructor",
    "hull": "an operator, not a constructor",
    "osimport": "reads a file; its extent is whatever the file holds",
    "round2d": "an operator, not a constructor",
    "shell2d": "an operator, not a constructor",
    # Glyphs from the host font engine, which answer halign/valign instead.
    "text": "no geometry of its own; `test_the_text_centres_where_it_says.py` measures it",
}


def _dump(name: str, kwargs: dict[str, object], anchor: str) -> str:
    """Return the OpenSCAD dump of one call, anchored.

    Args:
        name: The `pybosl2.shapes2d` constructor's name.
        kwargs: The call to make.
        anchor: The `Anchor` member's name.

    Returns:
        The dump.

    """
    with use_backend("csg"):
        return str(getattr(s2, name)(**kwargs, anchor=getattr(Anchor, anchor)))


def _offset(dump: str) -> list[float]:
    """Return the translation the constructor applied, composed over the whole dump.

    A constructor's entire anchoring contribution is this translation, which is why it is what the
    comparison is made against. The façade spells it `multmatrix`; a bare `translate` also appears.

    Args:
        dump: The OpenSCAD dump.

    Returns:
        The ``[dx, dy]`` translation.

    """
    dx = dy = 0.0
    pattern = rf"multmatrix\(\[\[{NUM}, {NUM}, {NUM}, ({NUM})\], \[{NUM}, {NUM}, {NUM}, ({NUM})\]"
    for found in re.finditer(pattern, dump):
        dx += float(found.group(1))
        dy += float(found.group(2))
    for found in re.finditer(rf"translate\(v = \[({NUM}), ({NUM})", dump):
        dx += float(found.group(1))
        dy += float(found.group(2))
    return [dx, dy]


def _outlines(dump: str) -> list[list[list[float]]]:
    """Return every polygon outline in a dump, in the shape's own coordinates.

    Args:
        dump: The OpenSCAD dump.

    Returns:
        One list of points per `polygon()` found.

    """
    found = []
    for poly in re.finditer(r"polygon\(points = \[\[(.*?)\]\]", dump, re.S):
        found.append(
            [
                [float(v) for v in pair.split(",")]
                for pair in re.findall(r"([^][]+)", "[" + poly.group(1) + "]")
                if pair.strip(", ")
            ]
        )
    return found


def _direction(anchor: str) -> list[float]:
    """Return *anchor* as a plane direction, the spare axis folded into Y as BOSL2 folds it.

    Args:
        anchor: The `Anchor` member's name.

    Returns:
        The ``[x, y]`` direction, unnormalized.

    """
    v = Anchor[anchor].vector
    return [float(v[0]), float(v[1]) + float(v[2])]


def _ray(outlines: list[list[list[float]]], unit: tuple[float, float]) -> list[float]:
    """Return BOSL2's `rgn_isect`: the farthest forward crossing of any outline.

    Args:
        outlines: The outlines to cross, in the shape's own coordinates.
        unit: The unit direction.

    Returns:
        The ``[x, y]`` crossing.

    Raises:
        AssertionError: If the ray crosses nothing, which none of these shapes does.

    """
    reach: float | None = None
    for points in outlines:
        count = len(points)
        for i in range(count):
            ax, ay = points[i]
            bx, by = points[(i + 1) % count]
            denom = (bx - ax) * unit[1] - (by - ay) * unit[0]
            if abs(denom) < 1e-12:
                continue
            step = -(ax * unit[1] - ay * unit[0]) / denom
            if not -1e-12 <= step <= 1 + 1e-12:
                continue
            forward = (ax + step * (bx - ax)) * unit[0] + (ay + step * (by - ay)) * unit[1]
            if forward >= 0 and (reach is None or forward > reach):
                reach = forward
    assert reach is not None, "the ray crossed nothing"
    return [reach * unit[0], reach * unit[1]]


def _hull(outlines: list[list[list[float]]], unit: tuple[float, float]) -> list[float]:
    """Return BOSL2's `rgn_extent`: the extreme point along *unit*, the midpoint of a tie.

    Args:
        outlines: The outlines, in the shape's own coordinates.
        unit: The unit direction.

    Returns:
        The ``[x, y]`` point.

    """
    points = [p for outline in outlines for p in outline]
    along = [p[0] * unit[0] + p[1] * unit[1] for p in points]
    reach = max(along)
    eps = 1e-9 * (1.0 + abs(reach))
    across = [-p[0] * unit[1] + p[1] * unit[0] for p, a in zip(points, along, strict=True) if a >= reach - eps]
    middle = (min(across) + max(across)) / 2
    return [reach * unit[0] - middle * unit[1], reach * unit[1] + middle * unit[0]]


def _bosl2_point(
    rule: str,
    anchor: str,
    outlines: list[list[list[float]]],
    extra: tuple[float, ...] | None,
) -> list[float]:
    """Return the point BOSL2's rule names, computed here rather than taken from the library.

    The arithmetic is deliberately a second implementation of `pybosl2._anchoring`'s, transcribed
    from `attachments.scad::_find_anchor`: a test that called the library's own geometry would
    agree with any defect in it.

    Args:
        rule: ``"r"``, ``"size"``, ``"isect"`` or ``"extent"``.
        anchor: The `Anchor` member's name.
        outlines: The drawn outlines, for the two path rules.
        extra: The geometry's parameters, for the two closed-form rules.

    Returns:
        The ``[x, y]`` point.

    """
    d = _direction(anchor)
    if rule == "size":
        assert extra is not None
        width1, height, width2, shift = extra
        back_width = width1 if width2 is None else width2
        front = [width1 / 2 * d[0], -height / 2]
        back = [back_width / 2 * d[0] + shift, height / 2]
        up = (d[1] + 1) / 2
        return [front[i] + (back[i] - front[i]) * up for i in (0, 1)]
    length = math.hypot(d[0], d[1])
    if length == 0:
        return [0.0, 0.0]
    unit = (d[0] / length, d[1] / length)
    if rule == "r":
        assert extra is not None
        semi_x, semi_y = extra[0], extra[1]
        if abs(unit[0]) < 1e-12:
            return [0.0, math.copysign(semi_y, unit[1])]
        slope = unit[1] / unit[0]
        px = math.copysign(math.sqrt(1.0 / (1.0 / semi_x**2 + slope * slope / semi_y**2)), unit[0])
        return [px, slope * px]
    assert rule == "isect", "the hull rule has no single expected point here; see `_hull_band`"
    return _ray(outlines, unit)


def _hull_band(outlines: list[list[list[float]]], unit: tuple[float, float]) -> tuple[float, float, float]:
    """Return what `rgn_extent` pins down without needing a tie broken: the reach and its band.

    The hull rule's *point* cannot be recomputed from an OpenSCAD dump. The dump prints 6
    significant digits, and that is enough to break an exact tie: a radius-10 teardrop's tip and
    its two tangent points all reach exactly 10.0 along ``BACK_LEFT`` in the path the library
    builds, and 10.000000 against 10.000028 in the path the dump prints -- so a tie-midpoint
    computed here would answer one of them where the library correctly answers the middle.

    Checking the reach and the band is the part that survives rounding, and it is still the whole
    of the rule bar the midpoint: the anchor must be as far along the direction as the outline
    goes, and no further sideways than the points that get there. The midpoint itself is held by
    `test_the_anchor_lands_on_the_shape.py::test_a_tie_for_the_extreme_anchors_at_the_middle_of_it`,
    on a hexagon whose tie is exact in six digits.

    Args:
        outlines: The outlines, in the shape's own coordinates.
        unit: The unit direction.

    Returns:
        ``(reach, lowest_across, highest_across)``.

    """
    points = [p for outline in outlines for p in outline]
    along = [p[0] * unit[0] + p[1] * unit[1] for p in points]
    reach = max(along)
    # Loose enough to gather everything the exact path would have tied, which is what makes the
    # band an upper bound on the library's answer rather than a guess at it.
    eps = 1e-3 * (1.0 + abs(reach))
    across = [-p[0] * unit[1] + p[1] * unit[0] for p, a in zip(points, along, strict=True) if a >= reach - eps]
    return reach, min(across), max(across)


def _distance_to_outline(points: list[list[float]]) -> float:
    """Return the distance from the origin to a closed polyline.

    Args:
        points: The outline, in order.

    Returns:
        The distance in millimetres.

    """
    best = math.inf
    count = len(points)
    for i in range(count):
        ax, ay = points[i]
        bx, by = points[(i + 1) % count]
        dx, dy = bx - ax, by - ay
        span = dx * dx + dy * dy
        step = 0.0 if span == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / span))
        best = min(best, math.hypot(ax + step * dx, ay + step * dy))
    return best


def _cross_outline(size: object, arm_width: object = None) -> list[list[float]]:
    """Return a cross's twelve-point outline, written out rather than read back.

    `cross` is built as a *union* of two overlapping rectangles, so its dump holds two polygons
    and neither is the shape: a point on one rectangle's boundary can be well inside the union, so
    the distance to the nearer component boundary is not the distance to the outline. The ray and
    hull rules survive that (the farthest crossing over the components is the union's crossing, and
    the extreme over all their points is the union's extreme), but "it landed on the outline" does
    not, so that one claim is made against this transcription of the shape instead.

    Args:
        size: The ``size=`` argument as given, a scalar or a pair.
        arm_width: The ``arm_width=`` argument, or None for the arms-at-a-third default.

    Returns:
        The outline, in order.

    """
    sz = [float(size), float(size)] if isinstance(size, (int, float)) else [float(size[0]), float(size[1])]  # type: ignore[index]
    if arm_width is None:
        arm = [sz[0] / 3, sz[1] / 3]
    elif isinstance(arm_width, (int, float)):
        arm = [float(arm_width), float(arm_width)]
    else:
        arm = [float(arm_width[0]), float(arm_width[1])]  # type: ignore[index]
    hx, hy, tx, ty = sz[0] / 2, sz[1] / 2, arm[0] / 2, arm[1] / 2
    return [
        [hx, -ty], [hx, ty], [tx, ty], [tx, hy],
        [-tx, hy], [-tx, ty], [-hx, ty], [-hx, -ty],
        [-tx, -ty], [-tx, -hy], [tx, -hy], [tx, -ty],
    ]  # fmt: skip


def _placed(name: str, kwargs: dict[str, object], anchor: str) -> list[list[float]]:
    """Return the realized outline of one anchored call, moved as the constructor moved it.

    Args:
        name: The `pybosl2.shapes2d` constructor's name.
        kwargs: The call to make.
        anchor: The `Anchor` member's name.

    Returns:
        The outline's points, translated.

    """
    dump = _dump(name, kwargs, anchor)
    at = _offset(dump)
    local = _cross_outline(kwargs["size"], kwargs.get("arm_width")) if name == "cross" else _outlines(dump)[0]
    return [[p[0] + at[0], p[1] + at[1]] for p in local]


def _label(name: str, kwargs: dict[str, object]) -> str:
    """Return a readable id for one case.

    Args:
        name: The constructor's name.
        kwargs: The call.

    Returns:
        The id.

    """
    return f"{name}({','.join(f'{k}={v}' for k, v in kwargs.items())})"


CLOSED_FORM = [row for row in RULES if row[1] != "extent"]
CLOSED_FORM_IDS = [f"{_label(n, k)}-{r}" for n, r, k, _e in CLOSED_FORM]
HULL_RULE = [row for row in RULES if row[1] == "extent"]
HULL_RULE_IDS = [_label(n, k) for n, _r, k, _e in HULL_RULE]


@pytest.mark.parametrize(("name", "rule", "kwargs", "extra"), CLOSED_FORM, ids=CLOSED_FORM_IDS)
@pytest.mark.parametrize("anchor", ANCHORS)
def test_a_flat_shape_anchors_where_bosl2_puts_it(
    name: str,
    rule: str,
    kwargs: dict[str, object],
    extra: tuple[float, ...] | None,
    anchor: str,
) -> None:
    """Check the realized offset against the point BOSL2's own geometry names.

    Args:
        name: The constructor's name.
        rule: The BOSL2 geometry it must use.
        kwargs: The call to make.
        extra: The geometry's parameters, where the rule needs them.
        anchor: The anchor to ask for.

    """
    local = _outlines(_dump(name, kwargs, "CENTER"))
    want = _bosl2_point(rule, anchor, local, extra)
    got = _offset(_dump(name, kwargs, anchor))
    gap = math.dist(got, [-want[0], -want[1]])
    assert gap < TOLERANCE, (
        f"{_label(name, kwargs)} at {anchor}: BOSL2's {rule!r} geometry names {want}, so the "
        f"offset should be {[-want[0], -want[1]]}; got {got}, which is {gap:.4f} mm away."
    )


@pytest.mark.parametrize(("name", "kwargs"), [(n, k) for n, _r, k, _e in HULL_RULE], ids=HULL_RULE_IDS)
@pytest.mark.parametrize("anchor", [a for a in ANCHORS if a != "CENTER"])
def test_a_hull_anchored_shape_reaches_as_far_as_its_outline_and_no_further_sideways(
    name: str,
    kwargs: dict[str, object],
    anchor: str,
) -> None:
    """Check the part of `extent=true` a 6-digit dump can still measure: the reach and the band.

    Args:
        name: The constructor's name.
        kwargs: The call to make.
        anchor: The anchor to ask for.

    """
    local = _outlines(_dump(name, kwargs, "CENTER"))
    d = _direction(anchor)
    length = math.hypot(d[0], d[1])
    unit = (d[0] / length, d[1] / length)
    reach, low, high = _hull_band(local, unit)
    at = [-v for v in _offset(_dump(name, kwargs, anchor))]
    got_reach = at[0] * unit[0] + at[1] * unit[1]
    got_across = -at[0] * unit[1] + at[1] * unit[0]
    assert got_reach == pytest.approx(reach, abs=TOLERANCE), (
        f"{_label(name, kwargs)} at {anchor} anchored {got_reach:.4f} along the direction where "
        f"its outline reaches {reach:.4f}"
    )
    assert low - TOLERANCE <= got_across <= high + TOLERANCE, (
        f"{_label(name, kwargs)} at {anchor} anchored {got_across:.4f} sideways, outside the "
        f"[{low:.4f}, {high:.4f}] band its own extreme points span"
    )


@pytest.mark.parametrize("name", sorted({n for n, _r, _k, _e in RULES} | set(NOT_ANCHORED)))
def test_every_two_d_name_is_accounted_for(name: str) -> None:
    """Check that every `pybosl2.shapes2d` name is either measured here or excused by name.

    The guard T159 wanted for the façade and this task wants for the whole module: a new 2-D shape
    cannot arrive without someone deciding what its anchor measures against.

    Args:
        name: The name, from the union of the two tables.

    """
    exposed = {n for n in dir(s2) if not n.startswith("_") and callable(getattr(s2, n))}
    assert name in exposed, f"{name} is in a table here but `pybosl2.shapes2d` no longer exposes it"


def test_the_two_tables_cover_what_shapes2d_exposes() -> None:
    """Check the other direction: nothing exposed is missing from both tables."""
    exposed = {n for n in dir(s2) if not n.startswith("_") and callable(getattr(s2, n))}
    covered = {n for n, _r, _k, _e in RULES} | set(NOT_ANCHORED)
    assert exposed - covered == set(), (
        f"{sorted(exposed - covered)} anchor somehow and nothing here says how. Add a row to "
        "`RULES` with the geometry BOSL2's own source names, or a reason to `NOT_ANCHORED`."
    )


@pytest.mark.parametrize(
    ("name", "kwargs"),
    [(n, k) for n, r, k, _e in RULES if r == "isect"],
    ids=[_label(n, k) for n, r, k, _e in RULES if r == "isect"],
)
@pytest.mark.parametrize("anchor", [a for a in ANCHORS if a != "CENTER"])
def test_a_ray_anchor_is_on_the_outline_and_on_the_anchors_own_line(
    name: str,
    kwargs: dict[str, object],
    anchor: str,
) -> None:
    """Check both halves of what `extent=false` buys: on the shape, and straight ahead.

    The second half is the one the hull broke. A hull anchor lands on the outline too (these
    shapes are convex), so "it landed on the shape" cannot tell the two rules apart -- what
    separates them is whether the point is on the line the anchor points along.

    Args:
        name: The constructor's name.
        kwargs: The call to make.
        anchor: The anchor to ask for.

    """
    outline = _placed(name, kwargs, anchor)
    assert _distance_to_outline(outline) < TOLERANCE, (
        f"{_label(name, kwargs)} at {anchor} put the origin {_distance_to_outline(outline):.4f} mm off its own outline"
    )
    at = [-v for v in _offset(_dump(name, kwargs, anchor))]
    d = _direction(anchor)
    length = math.hypot(d[0], d[1])
    sideways = abs(at[0] * -d[1] / length + at[1] * d[0] / length)
    assert sideways < TOLERANCE, (
        f"{_label(name, kwargs)} at {anchor} anchored at {at}, which is {sideways:.4f} mm "
        "sideways of the direction asked for"
    )


def test_the_scan_can_tell_a_hull_anchor_from_a_ray_anchor() -> None:
    """Check the control: the two rules really do differ on the shapes that changed.

    A test that passes because both rules agree on the case it chose proves nothing. These are the
    numbers that were wrong before, recomputed here from the drawn outline.
    """
    local = _outlines(_dump("reuleaux_polygon", {"sides": 3, "radius": 10}, "CENTER"))
    unit = (0.0, -1.0)
    assert math.dist(_hull(local, unit), _ray(local, unit)) == pytest.approx(5.0586, abs=1e-3)

    # The teardrop's tie is exact in the path the library builds and broken by the dump's six
    # digits, so the two tied points are written out here instead: a 45-degree cap puts the tip at
    # `r/sin(45)` and the two tangent points at `r*(cos 45, sin 45)`, and the tip and the left-hand
    # tangent point both reach exactly `r` along BACK_LEFT. The hull therefore answers the middle
    # of them, which is what `teardrop2d` used to do and what cost it 5.0 mm.
    radius, half = 10.0, math.sqrt(2) / 2
    tip = [0.0, radius / half]
    tangent = [radius * half, radius * half]
    unit = (-half, half)
    tied = [[tip, [-tangent[0], tangent[1]], tangent]]
    assert _hull(tied, unit) == pytest.approx([-3.5355, 10.6066], abs=1e-3)
    local = _outlines(_dump("teardrop2d", {"radius": 10}, "CENTER"))
    assert math.dist(_hull(tied, unit), _ray(local, unit)) == pytest.approx(5.0, abs=1e-3)


def test_the_scan_can_tell_a_box_anchor_from_a_curve_anchor() -> None:
    """Check the control for `ring`: the box corner is 4.1421 mm out past the circle.

    ``r * (sqrt(2) - 1)`` for r=10, the same arithmetic that made a box-anchored circle wrong.
    """
    box = _bosl2_point("size", "BACK_RIGHT", [], (20.0, 20.0, None, 0.0))
    curve = _bosl2_point("r", "BACK_RIGHT", [], (10.0, 10.0))
    assert math.dist(box, curve) == pytest.approx(10.0 * (math.sqrt(2) - 1), abs=1e-6)
    assert math.dist(box, curve) == pytest.approx(4.1421, abs=1e-3)


@pytest.mark.parametrize("sides", [5, 7, 12, 64])
def test_a_ring_anchors_on_its_outer_circle_whatever_the_facet_count(sides: int) -> None:
    """Check that `ring`'s anchor does not move when the tessellation does.

    `circle` and `ellipse` are anchored to the ideal curve for this reason (T159) and `ring` is
    built out of two of them, so it inherits the property -- where BOSL2 rays against the
    tessellated region and so answers a facet chord.

    Args:
        sides: The facet count to build with.

    """
    at = _offset(str(s2.ring(radius1=10, radius2=6, sides=sides, anchor=Anchor.BACK_RIGHT)))
    want = 10.0 / math.sqrt(2)
    assert at[0] == pytest.approx(-want, abs=1e-4)
    assert at[1] == pytest.approx(-want, abs=1e-4)


def test_a_squircle_offers_both_of_bosl2s_anchor_types() -> None:
    """Check `squircle(atype=)` takes both values in both spellings, places each, and rejects the rest.

    The enum and its string must reach the *same* geometry, not merely both be accepted: a
    `StrEnum` compares equal to its value, so a branch written with `is` rather than `==` would
    take the string down the default path and say nothing.
    """
    corner = "BACK_RIGHT"
    box = _offset(_dump("squircle", {"size": 20, "atype": RectAnchorType.BOX}, corner))
    perim = _offset(_dump("squircle", {"size": 20, "atype": RectAnchorType.PERIM}, corner))
    assert box == pytest.approx([-10.0, -10.0], abs=1e-4)
    assert perim == pytest.approx([-8.5355, -8.5355], abs=1e-3)
    assert _offset(_dump("squircle", {"size": 20, "atype": "box"}, corner)) == pytest.approx(box, abs=1e-9)
    assert _offset(_dump("squircle", {"size": 20, "atype": "perim"}, corner)) == pytest.approx(perim, abs=1e-9)
    # BOSL2's own default here is the box, and it is ours.
    assert _offset(_dump("squircle", {"size": 20}, corner)) == pytest.approx(box, abs=1e-9)
    with pytest.raises(Bosl2ValueError, match="squircle.*atype must be one of"):
        s2.squircle(20, atype="nonsense")
    # `ellipse`'s vocabulary, not this one's: the same parameter name, a different set of values.
    with pytest.raises(Bosl2ValueError, match="squircle.*atype must be one of"):
        s2.squircle(20, atype="hull")


def test_a_squircles_two_anchor_types_differ_at_the_corners_only() -> None:
    """Check the shape of the `BOX`/`PERIM` difference: nothing at the edges, 2.0711 at the corners.

    The same shape as `rect`'s two anchor types, and for the same reason: a squircle meets its
    bounding box at the four edge midpoints and falls inside it everywhere else.
    """
    for anchor in ("LEFT", "RIGHT", "FRONT", "BACK"):
        box = _offset(_dump("squircle", {"size": 20}, anchor))
        perim = _offset(_dump("squircle", {"size": 20, "atype": "perim"}, anchor))
        assert math.dist(box, perim) < TOLERANCE, f"{anchor} should be the same point under either"
    for anchor in ("FRONT_LEFT", "FRONT_RIGHT", "BACK_LEFT", "BACK_RIGHT"):
        box = _offset(_dump("squircle", {"size": 20}, anchor))
        perim = _offset(_dump("squircle", {"size": 20, "atype": "perim"}, anchor))
        assert math.dist(box, perim) == pytest.approx(2.0711, abs=1e-3)


def test_a_cross_anchors_on_itself_and_offers_the_rule_it_used_to_have() -> None:
    """Check the one 2-D shape whose anchor rule is nobody's but ours.

    BOSL2 has no `cross`: its only one is an example in `WRITING_DOCS.md`, a bare union of two
    squares with no `attachable()` at all -- which is where this constructor's arms-at-a-third
    default comes from, and why there was no upstream rule to follow. The bounding box was the
    wrong choice, because a cross is concave and its box corner is out in a notch; the ray is the
    only one of the three rules that lands on the shape at every anchor and every arm width. The
    old behaviour is still reachable as `atype=BOX`, which is what makes the change a default and
    not a loss.
    """
    outline = _cross_outline(30)
    corner = "BACK_RIGHT"
    for atype, want, off_the_shape in (
        (AnchorType.INTERSECT, [-5.0, -5.0], 0.0),
        (AnchorType.BOX, [-15.0, -15.0], 10.0),
        (AnchorType.HULL, [-10.0, -10.0], 5.0),
    ):
        at = _offset(str(s2.cross(size=30, anchor=Anchor.BACK_RIGHT, atype=atype)))
        assert at == pytest.approx(want, abs=1e-6), f"atype={atype} put the offset at {at}"
        moved = [[p[0] + at[0], p[1] + at[1]] for p in outline]
        assert _distance_to_outline(moved) == pytest.approx(off_the_shape, abs=1e-6)
    # The string spellings reach the same geometry as the enum members.
    for spelling, member in (("intersect", AnchorType.INTERSECT), ("box", AnchorType.BOX), ("hull", AnchorType.HULL)):
        assert _offset(str(s2.cross(size=30, anchor=Anchor.BACK_RIGHT, atype=spelling))) == pytest.approx(
            _offset(str(s2.cross(size=30, anchor=Anchor.BACK_RIGHT, atype=member))), abs=1e-12
        )
    # The four edge anchors are the same point under all three, because a cross meets its box there.
    for anchor in ("LEFT", "RIGHT", "FRONT", "BACK"):
        points = {
            tuple(_offset(_dump("cross", {"size": 30, "atype": a}, anchor))) for a in ("intersect", "box", "hull")
        }
        assert len(points) == 1, f"{anchor} should be one point under every atype, got {points}"
    assert _offset(_dump("cross", {"size": 30}, corner)) == pytest.approx([-5.0, -5.0], abs=1e-9)


def test_a_crosss_hull_anchor_changes_character_with_the_arm_width() -> None:
    """Record why the hull was not the rule chosen, with both of its answers.

    With equal arms the two extremes tie across the notch and the midpoint of them is 5 mm clear
    of the shape; with unequal arms there is no tie and the answer is a vertex, on the shape. A
    rule whose answer changes kind with an argument is a poor default even where it is defensible.
    """
    equal = _placed("cross", {"size": 30, "atype": "hull"}, "BACK_RIGHT")
    assert _distance_to_outline(equal) == pytest.approx(5.0, abs=1e-6)
    unequal = _placed("cross", {"size": [30, 20], "arm_width": [10, 6], "atype": "hull"}, "BACK_RIGHT")
    assert _distance_to_outline(unequal) == pytest.approx(0.0, abs=1e-6)
    assert _offset(_dump("cross", {"size": [30, 20], "arm_width": [10, 6], "atype": "hull"}, "BACK_RIGHT")) == (
        pytest.approx([-15.0, -3.0], abs=1e-6)
    )


def test_a_cross_whose_arms_fill_its_size_anchors_exactly_like_the_box() -> None:
    """Check the degenerate end: arms as wide as the shape make a rectangle, so the rules agree.

    The ray rule has to be right at both ends of the arm-width range, not only in the middle.
    """
    for anchor in [a for a in ANCHORS if a != "CENTER"]:
        ray = _offset(_dump("cross", {"size": 30, "arm_width": 30}, anchor))
        box = _bosl2_point("size", anchor, [], (30.0, 30.0, None, 0.0))
        assert ray == pytest.approx([-box[0], -box[1]], abs=1e-6)


def test_a_crosss_center_flag_stays_a_bounding_box_alignment() -> None:
    """Check that `center=` did not move when the anchor rule did.

    `center=False` means "put the box's front-left corner on the origin", which is a box offset
    whatever `atype` the caller asked for. It used to be spelled as `anchor=LEFT+FRONT` and routed
    through the anchor rule, which was harmless only while that rule *was* the box: under the ray
    it would have put the corner 10 mm inside, at (-10, -10) instead of (0, 0).
    """
    assert _offset(str(s2.cross(size=30, center=False))) == pytest.approx([15.0, 15.0], abs=1e-9)
    assert _offset(str(s2.cross(size=30, center=True))) == pytest.approx([0.0, 0.0], abs=1e-9)
    # And it is unmoved by an `atype` given alongside it.
    assert _offset(str(s2.cross(size=30, center=False, atype="intersect"))) == pytest.approx([15.0, 15.0], abs=1e-9)


def test_a_cross_with_an_overhanging_arm_is_refused() -> None:
    """Check the input that has no cross-shaped outline at all.

    An arm wider than the overall size on its own axis is a plus with overhanging arms, and the
    twelve-point outline is self-crossing for it. It used to build silently (SPEC E-4).
    """
    with pytest.raises(Bosl2ValueError, match=r"cross\(\): an arm cannot be wider"):
        s2.cross(size=10, arm_width=20)
    with pytest.raises(Bosl2ValueError, match=r"cross\(\): an arm cannot be wider"):
        s2.cross(size=[30, 10], arm_width=[10, 20])
    # The boundary case itself is legal: equal is a rectangle, not an overhang.
    assert s2.cross(size=30, arm_width=30).size == pytest.approx([30.0, 30.0], abs=1e-9)


def test_one_validator_serves_every_atype_that_means_box_or_perim() -> None:
    """Check that the three callers of the box/perim vocabulary share one check and name themselves.

    Two of them had grown a copy with `rect():` hardcoded in the message, which is why `squircle`
    would have been a third (T160).
    """
    assert norm_perim_atype("perim", caller="anything") is RectAnchorType.PERIM
    assert norm_perim_atype(RectAnchorType.BOX, caller="anything") is RectAnchorType.BOX
    for caller, call in (
        ("rect", lambda: s2.rect(size=20, atype="nope")),
        ("squircle", lambda: s2.squircle(20, atype="nope")),
        ("rect", lambda: flat.rect(size=20, atype="nope")),
    ):
        with pytest.raises(Bosl2ValueError, match=rf"{caller}\(\): atype must be one of"):
            call()


def test_an_untreated_rect_still_rejects_an_unknown_anchor_type() -> None:
    """Check the branch that made the shared check conditional for a moment.

    A plain rectangle anchors to its box under either value, so the perimeter branch is never
    taken and the validation had nothing it was needed for -- which is exactly when an unknown
    value slips through (SPEC B-9).
    """
    with pytest.raises(Bosl2ValueError, match=r"rect\(\): atype must be one of"):
        s2.rect(size=20, atype="prim")


def test_the_fallback_bounding_box_follows_the_anchor_that_was_actually_used() -> None:
    """Check the wrapper's fallback box is the nominal box placed where the shape really went.

    `_finish` derives that box by applying the *box* anchor offset to the nominal size, which is
    right only for a shape anchored that way. A ring anchors on its outer circle and a rounded
    rect under `atype=PERIM` on its treated outline, so both would have carried a box offset by
    the difference between the two rules -- 2.9289 mm and 0.5858 mm per axis at a corner
    anchor, 4.1421 mm and 0.8284 mm as a distance. It is
    consulted only when the native layer cannot report its own bounds, which is why neither was
    visible; `_finish` takes the realized box now.
    """
    for shape, size, rule_gap in (
        (s2.ring(radius1=10, radius2=6, anchor=Anchor.BACK_RIGHT), [20.0, 20.0], 10.0 - 10.0 / math.sqrt(2)),
        (
            s2.rect(size=[20, 10], rounding=2, atype="perim", anchor=Anchor.BACK_RIGHT),
            [20.0, 10.0],
            2 - 2 / math.sqrt(2),
        ),
    ):
        low, high = shape._bbox
        centre = [(low[i] + high[i]) / 2 for i in (0, 1)]
        assert [high[i] - low[i] for i in (0, 1)] == pytest.approx(size, abs=1e-9)
        assert shape.size == pytest.approx(size, abs=1e-9)
        # The box rule would have put the centre on the nominal half-size; the anchor that was
        # actually used is further in by the gap between the two rules, on each axis.
        box_centre = [-size[0] / 2, -size[1] / 2]
        assert centre[0] == pytest.approx(box_centre[0] + rule_gap, abs=1e-6)
        assert centre[1] == pytest.approx(box_centre[1] + rule_gap, abs=1e-6)
