# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Where a flat anchor lands, on both backends (SPEC PAR-5, C-10, B2-1).

PAR-5 says the two backends "MUST agree on placement, orientation, anchoring, bounds, and units --
differing only in tessellation detail". Twenty-seven tests enforce it and not one of them asked
where a *2-D* anchor lands. Measured, with one call per shape and one anchor at a time:

| `pybosl2.flat` call | the two backends disagreed by | and the field's anchor was off the shape by |
|---|---|---|
| `polygon(20x14 outline, anchor=RIGHT)` | **21.00 mm** | 0.00 |
| `star(tips=5, radius=20, inner_radius=8, anchor=BACK_RIGHT)` | **11.18 mm** | **11.18 mm** |
| `regular_ngon(sides=5, radius=10, anchor=BACK_RIGHT)` | 5.59 mm | 5.59 mm |
| `trapezoid(height=12, width1=20, width2=10, anchor=FRONT)` | 9.23 mm | 4.62 mm (at BACK_LEFT) |
| `circle(radius=10, anchor=FRONT_LEFT)` | 4.19 mm | **4.14 mm** |
| `ellipse(radius=[10, 6], anchor=FRONT_LEFT)` | 1.41 mm | 0.41 mm |
| `rect(size=[20, 12])`, `square(size=20)` | 0.00 | 0.00 |

The reason is one line of description: BOSL2 does not anchor a 2-D shape to its bounding box. It
attaches a *geometry* -- `r=` for a circle or an ellipse, `size=`/`size2=`/`shift=` for a rectangle
or a trapezoid, the outline with `extent=` for anything built as a polygon -- and `_find_anchor`
reads the anchor off that. The CSG backend did roughly that; the field backend answered every
anchor off its box, which for six of the nine flat constructors is a point **off the shape**. T159
ported the three geometries into `pybosl2._anchoring` and gave both backends the same one, so the
column above reads 0.00 everywhere.

Four more defects came out of measuring it, and none of them is about the field backend:

* **`flat.polygon` spent the anchor vector as millimetres.** `_finish`'s second argument is an
  offset; every other 2-D constructor computes one, and `polygon` passed the `Anchor`'s own
  direction vector. `anchor=RIGHT` therefore moved the polygon 1 mm to the right instead of 20 mm
  to the left.
* **The 2-D hull anchor had no tie-breaking**, though its 3-D twin has had it since it was written
  and the tests next door name the rule -- "face is face centre", "edge is edge midpoint". Where
  several outline points tie for extreme, BOSL2 takes the midpoint of them. Taking whichever one
  `max()` reached first slid a hexagon of radius 10 at `anchor=BACK` **5 mm sideways**, and made
  `rect(rounding=2, atype=PERIM, anchor=LEFT)` come back 2 mm off centre -- which was recorded in
  the `RectAnchorType` docstring as what PERIM *means*. It was the tie: BOSL2's PERIM moves the
  four corner anchors onto the middle of each corner's arc and leaves the edges on the box.
* **The CSG circle anchored to its tessellation.** `anchor=FRONT` on a radius-10 circle moved it
  1.045 mm *sideways*, because the anchor went to whichever vertex of the `$fa=12` polygon was
  nearest the direction asked for -- so the answer moved when the facet count did. BOSL2's is
  closed form over the ideal curve.
* **`regular_ngon(chamfer=)` built a self-crossing outline.** The chamfer branch emitted each
  corner's two points in the opposite order to the traversal, tying every corner into a bowtie: a
  hexagon of radius 10 chamfered by 1 enclosed **149.52 mm2** where the shape is 241.51. The point
  *set* was right, so the bounding box was right and a field sampled on those points agreed --
  nothing was looking at the order.

Two instruments, each used only where it is sound:

* **Agreement** is the maximum \\|field\\| over the vertices of the outline the *other* backend
  built (T47's instrument, in the plane). It is exact: the field is a true distance on its own zero
  set whatever it does elsewhere. The CSG outline is read back out of the OpenSCAD dump, which
  prints 6 significant digits, so a perfect match measures as a few times 1e-5 and not 0.
* **"the anchor landed on the shape"** is the distance from the origin to the CSG outline, which is
  an exact polygon. It is *not* measured on the field, because `polygon2d`'s convex-deficiency
  decomposition is only a true distance on the boundary: sampled in the notch of a star it reads
  0.0 where the real distance is 6.71. Together with agreement, the CSG number carries the claim
  for both backends.

The one shape that does *not* land on its outline is the one BOSL2 says should not: a `hull`
anchor is on the convex hull, and a 5-pointed star's `LEFT` is 6.71 mm clear of the outline,
halfway between two tips. That is what `atype=INTERSECT` is for, and it is now offered on both
backends (the last of the 2-D option-parity gaps, with `rect(atype=PERIM)`).
"""

from __future__ import annotations

import math
import re

import pytest

import pybosl2.flat as facade
from pybosl2._anchoring import EllipseAnchor2D, PathAnchor2D, TrapezoidAnchor2D
from pybosl2._backend import use_backend
from pybosl2._edges_lang import Anchor
from pybosl2._helpers import AnchorType, regular_ngon_path
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.path2d import Path2D
from pybosl2.sdf._libfive import lv

#: A call per flat constructor, chosen so the anchor has somewhere to move to. `text` is left out
#: on purpose and by name: its outline is the host font engine's glyphs, it has no geometry of its
#: own to anchor to, and it answers `halign`/`valign` instead -- which
#: `test_the_text_centres_where_it_says.py` measures.
BASES: dict[str, dict[str, object]] = {
    "circle": {"radius": 10},
    "ellipse": {"radius": [10, 6]},
    "polygon": {"points": Path2D([[0, 0], [20, 0], [20, 10], [0, 14]])},
    "rect": {"size": [20, 12]},
    "regular_ngon": {"sides": 5, "radius": 10},
    "square": {"size": 20},
    "star": {"tips": 5, "radius": 20, "inner_radius": 8},
    "trapezoid": {"height": 12, "width1": 20, "width2": 10},
}

#: The nine plane anchors, by name. A 2-D shape has no third axis, so these are all of them.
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

#: What a perfect match measures as. The OpenSCAD dump the CSG outline is read back out of prints
#: 6 significant digits, so a vertex of a 20mm shape arrives with ~1e-5 mm of its own rounding.
TOLERANCE = 1e-3

#: How far a shape's anchor may sit from the *drawn* outline, where the two are not the same thing.
#: `ellipse` is drawn as an inscribed polygon and anchored to the ideal curve -- which is what
#: BOSL2 does too, `reorient(r=[rx, ry], p=path)`, and what keeps the answer from moving when the
#: facet count does. The ideal point is then outside the chord by that facet's sagitta, at most
#: ``r * (1 - cos(180/n))`` = 0.034mm for the 10x6 ellipse at the default facet count. Measured
#: 0.033 at FRONT and 0.011 at a corner. `circle`'s native `circle()` *is* the ideal curve, so it
#: has no such gap, and every polygon shape is anchored to the outline it draws.
OUTLINE_ALLOWANCE = {"ellipse": 0.04}

NUM = r"[-+0-9.e]+"


def _csg_outline(name: str, kwargs: dict[str, object]) -> list[list[float]]:
    """Return the outline the CSG backend built, in order, as it placed it.

    Args:
        name: The `pybosl2.flat` constructor's name.
        kwargs: The call to make.

    Returns:
        The realized outline's points.

    Raises:
        AssertionError: If the dump holds no outline this can read.

    """
    with use_backend("csg"):
        dump = str(getattr(facade, name)(**kwargs))
    matrix = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]

    def compose(left: list[list[float]], right: list[list[float]]) -> list[list[float]]:
        return [
            [sum(left[r][k] * right[k][c] for k in (0, 1)) + (left[r][2] if c == 2 else 0.0) for c in (0, 1, 2)]
            for r in (0, 1)
        ]

    pattern = rf"multmatrix\(\[\[({NUM}), ({NUM}), {NUM}, ({NUM})\], \[({NUM}), ({NUM}), {NUM}, ({NUM})\]"
    for found in re.finditer(pattern, dump):
        g = [float(v) for v in found.groups()]
        matrix = compose(matrix, [[g[0], g[1], g[2]], [g[3], g[4], g[5]]])
    for found in re.finditer(rf"translate\(v = \[({NUM}), ({NUM})", dump):
        matrix = compose(matrix, [[1.0, 0.0, float(found.group(1))], [0.0, 1.0, float(found.group(2))]])

    polygon = re.search(r"polygon\(points = \[\[(.*?)\]\]", dump, re.S)
    circle = re.search(rf"circle\([^)]*r = ({NUM})\)", dump)
    square = re.search(rf"square\(size = \[({NUM}), ({NUM})\], center = (\w+)\)", dump)
    if polygon is not None:
        points = [
            [float(v) for v in pair.split(",")]
            for pair in re.findall(r"([^][]+)", "[" + polygon.group(1) + "]")
            if pair.strip(", ")
        ]
    elif circle is not None:
        # A native `circle()` is the ideal curve, whatever the renderer tessellates it into, so the
        # ideal curve is what the anchor claim is about. 64 points is fine enough to sample it.
        radius, count = float(circle.group(1)), 64
        points = [
            [radius * math.cos(2 * math.pi * i / count), radius * math.sin(2 * math.pi * i / count)]
            for i in range(count)
        ]
    elif square is not None:
        width, height = float(square.group(1)), float(square.group(2))
        x0, y0 = (-width / 2, -height / 2) if square.group(3) == "true" else (0.0, 0.0)
        points = [[x0, y0], [x0 + width, y0], [x0 + width, y0 + height], [x0, y0 + height]]
    else:  # pragma: no cover - a new native primitive would need a branch here
        raise AssertionError(f"no outline in the dump of {name}: {dump[:160]}")
    return [[matrix[r][0] * p[0] + matrix[r][1] * p[1] + matrix[r][2] for r in (0, 1)] for p in points]


def _sdf_field(name: str, kwargs: dict[str, object]):  # type: ignore[no-untyped-def]
    """Return the field the SDF backend built, as a callable of x and y.

    Args:
        name: The `pybosl2.flat` constructor's name.
        kwargs: The call to make.

    Returns:
        A function from ``(x, y)`` to the signed distance.

    """
    with use_backend("sdf"):
        shape = getattr(facade, name)(**kwargs)
    tree = shape._sdf_fn(lv.x(), lv.y())  # type: ignore[attr-defined]
    return lambda x, y: float(tree(x, y, 0.0))


def _disagreement(name: str, kwargs: dict[str, object]) -> float:
    """Return how far the field's zero set is from the other backend's outline, in mm.

    Args:
        name: The `pybosl2.flat` constructor's name.
        kwargs: The call to make, on both backends.

    Returns:
        The largest \\|field\\| over the CSG outline's vertices.

    """
    field = _sdf_field(name, kwargs)
    return max(abs(field(p[0], p[1])) for p in _csg_outline(name, kwargs))


def _distance_to_outline(points: list[list[float]]) -> float:
    """Return the distance from the origin to a closed polyline.

    Args:
        points: The outline, in order.

    Returns:
        The distance in mm; 0 when the origin lies on it.

    """
    best = float("inf")
    count = len(points)
    for i in range(count):
        ax, ay = points[i]
        bx, by = points[(i + 1) % count]
        dx, dy = bx - ax, by - ay
        span = dx * dx + dy * dy
        step = 0.0 if span == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / span))
        best = min(best, math.hypot(ax + step * dx, ay + step * dy))
    return best


def _bbox(points: list[list[float]]) -> tuple[list[float], list[float]]:
    """Return ``(min, max)`` of an outline.

    Args:
        points: The outline.

    Returns:
        The two corners.

    """
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return [min(xs), min(ys)], [max(xs), max(ys)]


def _polygon_area(points: list[list[float]]) -> float:
    """Return the shoelace area of a closed polyline, unsigned.

    A self-crossing outline encloses *less* than the shape it was meant to be, which is how the
    chamfered n-gon's bowtie shows up as a number.

    Args:
        points: The outline, in order.

    Returns:
        The area in mm2.

    """
    count = len(points)
    twice = sum(
        points[i][0] * points[(i + 1) % count][1] - points[(i + 1) % count][0] * points[i][1] for i in range(count)
    )
    return abs(twice) / 2


def _self_crossings(points: list[list[float]]) -> int:
    """Return how many pairs of non-adjacent edges of a closed polyline cross.

    Args:
        points: The outline, in order.

    Returns:
        The number of crossing pairs; 0 for a simple outline.

    """
    count = len(points)

    def crosses(i: int, j: int) -> bool:
        (x1, y1), (x2, y2) = points[i], points[(i + 1) % count]
        (x3, y3), (x4, y4) = points[j], points[(j + 1) % count]
        denominator = (x2 - x1) * (y4 - y3) - (y2 - y1) * (x4 - x3)
        if abs(denominator) < 1e-12:
            return False
        s = ((x3 - x1) * (y4 - y3) - (y3 - y1) * (x4 - x3)) / denominator
        t = ((x3 - x1) * (y2 - y1) - (y3 - y1) * (x2 - x1)) / denominator
        return 1e-9 < s < 1 - 1e-9 and 1e-9 < t < 1 - 1e-9

    return sum(1 for i in range(count) for j in range(i + 1, count) if crosses(i, j))


# ---------------------------------------------------------------------------
# The two backends agree (SPEC PAR-5)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("anchor_name", ANCHORS)
@pytest.mark.parametrize("name", sorted(BASES))
def test_the_two_backends_put_a_flat_anchor_in_the_same_place(name: str, anchor_name: str) -> None:
    """SPEC PAR-5: the outline one backend builds lies on the other's zero set, anchor and all."""
    kwargs = {**BASES[name], "anchor": getattr(Anchor, anchor_name)}
    off = _disagreement(name, kwargs)
    assert off < TOLERANCE, (
        f"flat.{name}(anchor={anchor_name}) is {off:.4f}mm apart on the two backends. PAR-5 allows "
        f"tessellation detail and nothing else; this is the anchor landing somewhere different."
    )


def test_every_flat_constructor_was_compared() -> None:
    """The scan above covers the whole façade, minus `text`, which is named in `BASES`' comment."""
    exposed = {name for name in facade.__all__ if name[0].islower() and callable(getattr(facade, name))}
    assert exposed - set(BASES) == {"text"}, (
        f"flat constructors nobody compared: {sorted(exposed - set(BASES) - {'text'})}. Add a base "
        f"call to BASES, or say in its comment why the shape has no geometry to anchor to."
    )


#: Treated calls, where the outline the anchor is read off is not the outline the size names. The
#: n-gon's rounding is the case that needed `regular_ngon_path` moved down into
#: `pybosl2._helpers`: the field constructor had only its vertex ring to anchor to, which is 0.309mm
#: out at a vertex-facing anchor once the rounding has inset the tip.
TREATED: list[tuple[str, dict[str, object]]] = [
    ("square", {"size": 20, "rounding": 4}),
    ("square", {"size": 20, "chamfer": 4}),
    ("rect", {"size": [20, 12], "rounding": 3}),
    ("regular_ngon", {"sides": 6, "radius": 10, "rounding": 2}),
    ("regular_ngon", {"sides": 6, "radius": 10, "chamfer": 1}),
    ("trapezoid", {"height": 12, "width1": 20, "width2": 10, "rounding": 2}),
]


@pytest.mark.parametrize("anchor_name", ["LEFT", "BACK", "BACK_RIGHT"])
@pytest.mark.parametrize(("name", "treatment"), TREATED, ids=lambda v: str(v))
def test_a_treated_shape_anchors_the_same_way_on_both_backends(
    name: str, treatment: dict[str, object], anchor_name: str
) -> None:
    """SPEC PAR-5: a rounding or a chamfer moves the outline, so it moves the anchor with it."""
    kwargs = {**treatment, "anchor": getattr(Anchor, anchor_name)}
    off = _disagreement(name, kwargs)
    assert off < TOLERANCE, f"flat.{name}({treatment}, anchor={anchor_name}) is {off:.4f}mm apart"


@pytest.mark.parametrize("atype", sorted(member.value for member in AnchorType))
def test_both_backends_offer_a_stars_anchor_types(atype: str) -> None:
    """SPEC PAR-4: `star(atype=)` is the same request on either backend, and lands in one place."""
    kwargs = {**BASES["star"], "anchor": Anchor.BACK_RIGHT, "atype": atype}
    assert _disagreement("star", kwargs) < TOLERANCE


@pytest.mark.parametrize("atype", ["box", "perim"])
def test_both_backends_offer_a_treated_rects_anchor_types(atype: str) -> None:
    """SPEC PAR-4: `rect(atype=PERIM)` was refused on the field for want of an outline (T158)."""
    kwargs = {"size": [20, 10], "rounding": 2, "anchor": Anchor.BACK_RIGHT, "atype": atype}
    assert _disagreement("rect", kwargs) < TOLERANCE


# ---------------------------------------------------------------------------
# The anchor lands on the shape (SPEC C-10)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("anchor_name", [a for a in ANCHORS if a != "CENTER"])
@pytest.mark.parametrize("name", [n for n in sorted(BASES) if n != "star"])
def test_an_anchor_lands_on_the_shape(name: str, anchor_name: str) -> None:
    """Every anchor but CENTER names a point *on* the outline -- the invariant a box breaks."""
    kwargs = {**BASES[name], "anchor": getattr(Anchor, anchor_name)}
    off = _distance_to_outline(_csg_outline(name, kwargs))
    assert off < OUTLINE_ALLOWANCE.get(name, TOLERANCE), (
        f"flat.{name}(anchor={anchor_name}) brought a point {off:.4f}mm clear of its own outline "
        f"to the origin. Only a `hull` anchor on a concave shape may do that."
    )


def test_a_hull_anchor_may_land_off_a_concave_outline_and_an_intersect_anchor_may_not() -> None:
    """BOSL2's two outline anchor types, and the measured difference between them on a star."""
    hull = {**BASES["star"], "anchor": Anchor.LEFT, "atype": AnchorType.HULL}
    ray = {**BASES["star"], "anchor": Anchor.LEFT, "atype": AnchorType.INTERSECT}
    clear = _distance_to_outline(_csg_outline("star", hull))
    assert clear == pytest.approx(6.7146, abs=1e-3), (
        "a hull anchor is on the convex hull: LEFT on a 5-pointed star is the midpoint of the two "
        "tied leftmost tips, which is out in the notch between them."
    )
    assert _distance_to_outline(_csg_outline("star", ray)) < TOLERANCE
    # And the ray brings the notch itself to the origin: this star has a pit facing LEFT at the
    # inner radius of 8, so the outline moves 8 to the right and not 16.18.
    low, high = _bbox(_csg_outline("star", ray))
    assert high[0] == pytest.approx(28.0, abs=1e-3)
    assert low[0] == pytest.approx(-8.1803, abs=1e-3)


def test_the_scan_can_see_an_anchor_that_misses() -> None:
    """A control: the box answer the field used to give is what this scan is built to catch."""
    pentagon = _csg_outline("regular_ngon", {**BASES["regular_ngon"], "anchor": Anchor.BACK_RIGHT})
    low, high = _bbox(pentagon)
    box_corner = [(low[0] + high[0]) / 2 + (high[0] - low[0]) / 2, (low[1] + high[1]) / 2 + (high[1] - low[1]) / 2]
    moved = [[p[0] - box_corner[0], p[1] - box_corner[1]] for p in pentagon]
    assert _distance_to_outline(moved) > 1.0, (
        "anchoring this pentagon to its bounding box corner has to read as a miss, or the test "
        "above cannot tell the fix from the defect."
    )


# ---------------------------------------------------------------------------
# The four defects the measurement found
# ---------------------------------------------------------------------------


def test_a_flat_anchor_is_a_direction_and_not_a_distance() -> None:
    """`flat.polygon` handed the anchor *vector* to the offset argument (T159)."""
    outline = _csg_outline("polygon", {**BASES["polygon"], "anchor": Anchor.RIGHT})
    low, high = _bbox(outline)
    assert high[0] == pytest.approx(0.0, abs=1e-9), (
        "anchor=RIGHT brings the outline's right-hand extreme to the origin. The anchor vector "
        "spent as millimetres moved it 1mm the other way instead."
    )
    assert low[0] == pytest.approx(-20.0, abs=1e-9)


def test_a_tie_for_the_extreme_anchors_at_the_middle_of_it() -> None:
    """The hull's tie rule, which the 3-D twin has always had and the 2-D one had not."""
    hexagon = _csg_outline("regular_ngon", {"sides": 6, "radius": 10, "anchor": Anchor.BACK})
    low, high = _bbox(hexagon)
    assert high[1] == pytest.approx(0.0, abs=1e-9)
    assert low[0] == pytest.approx(-10.0, abs=1e-9), (
        "a hexagon's flat top ties for extreme along +Y, so the anchor is the middle of it. "
        "Taking either end instead slid the shape 5mm sideways."
    )
    assert high[0] == pytest.approx(10.0, abs=1e-9)
    # The rule, stated directly on the geometry, for every direction a hexagon has an edge in.
    ring = [[10 * math.cos(math.radians(60 * i)), 10 * math.sin(math.radians(60 * i))] for i in range(6)]
    for turn in range(0, 360, 60):
        direction = [math.cos(math.radians(turn + 30)), math.sin(math.radians(turn + 30))]
        at = PathAnchor2D(ring).point(direction)
        assert math.hypot(at[0], at[1]) == pytest.approx(10 * math.cos(math.radians(30)), abs=1e-9)


@pytest.mark.parametrize("facets", [5, 7, 12, 64])
def test_a_circle_anchors_on_the_circle_whatever_the_facet_count(facets: int) -> None:
    """The anchor is the ideal curve's, as BOSL2's `attachable(r=r)` is (T159)."""
    outline = _csg_outline("circle", {"radius": 10, "anchor": Anchor.FRONT, "fn": facets})
    low, high = _bbox(outline)
    assert (low[0] + high[0]) / 2 == pytest.approx(0.0, abs=1e-9), (
        f"fn={facets}: anchoring to the tessellation moved the circle sideways -- 1.045mm at the "
        f"default facet count -- and the distance depended on the facet count."
    )
    assert low[1] == pytest.approx(0.0, abs=1e-9)


def test_a_trapezoid_anchors_up_its_own_slanted_side() -> None:
    """BOSL2 interpolates the X anchor at the anchor's height, so RIGHT is the side's midpoint."""
    geometry = TrapezoidAnchor2D(width1=20, height=12, width2=10)
    assert geometry.point(Anchor.RIGHT) == pytest.approx([7.5, 0.0])
    assert geometry.point(Anchor.FRONT_RIGHT) == pytest.approx([10.0, -6.0])
    assert geometry.point(Anchor.BACK_RIGHT) == pytest.approx([5.0, 6.0])
    outline = _csg_outline("trapezoid", {**BASES["trapezoid"], "anchor": Anchor.RIGHT})
    low, high = _bbox(outline)
    assert high[0] == pytest.approx(2.5, abs=1e-9), (
        "the hull answered the wider base's corner, 6.5mm from the midpoint of the slanted side."
    )


@pytest.mark.parametrize("sides", [3, 6, 8])
def test_a_chamfered_ngon_outline_does_not_cross_itself(sides: int) -> None:
    """Each corner's two points come in traversal order; reversed, every corner was a bowtie."""
    path = regular_ngon_path(sides, 10, chamfer=1.0 if sides > 3 else 0.5)
    assert _self_crossings(path) == 0, (
        f"the {sides}-gon's chamfered outline crosses itself {_self_crossings(path)} times, once "
        f"per corner. The point set is right either way, which is why nothing caught it."
    )
    plain = _polygon_area(regular_ngon_path(sides, 10))
    assert 0.8 * plain < _polygon_area(path) < plain, (
        "a chamfer takes a little off each corner. The bowtie enclosed 149.52mm2 of a hexagon's "
        "241.51 -- 38% of the shape missing, with the right bounding box."
    )


def test_the_bowtie_control_still_reads_as_crossed() -> None:
    """A control for the test above: the order it used to emit has to be detectable."""
    path = regular_ngon_path(6, 10, chamfer=1.0)
    reversed_corners = [p for i in range(0, len(path), 2) for p in (path[i + 1], path[i])]
    assert _self_crossings(reversed_corners) == 6
    assert _polygon_area(reversed_corners) == pytest.approx(149.516, abs=1e-2)


@pytest.mark.parametrize("backend", ["csg", "sdf"])
def test_the_perimeter_anchor_differs_from_the_box_only_at_the_corners(backend: str) -> None:
    """BOSL2's `atype="perim"` overrides the four corner anchors and leaves the edges alone."""
    rounding = 2.0

    def centre(anchor: Anchor, atype: str) -> list[float]:
        call = {"size": [20, 10], "rounding": rounding, "anchor": anchor, "atype": atype}
        if backend == "csg":
            low, high = _bbox(_csg_outline("rect", call))
            return [(low[0] + high[0]) / 2, (low[1] + high[1]) / 2]
        with use_backend("sdf"):
            shape = facade.rect(**call)  # type: ignore[arg-type]
        return [(shape.mn[i] + shape.mx[i]) / 2 for i in (0, 1)]  # type: ignore[attr-defined]

    for anchor in (Anchor.LEFT, Anchor.RIGHT, Anchor.FRONT, Anchor.BACK):
        assert centre(anchor, "box") == pytest.approx(centre(anchor, "perim"), abs=1e-6), (
            f"{anchor.name} is on a straight edge, which is at the box face under either anchor "
            f"type. The missing tie rule made PERIM answer a tangent point instead."
        )
    moved = rounding - rounding / math.sqrt(2)
    for anchor in (Anchor.FRONT_LEFT, Anchor.FRONT_RIGHT, Anchor.BACK_LEFT, Anchor.BACK_RIGHT):
        delta = [centre(anchor, "perim")[i] - centre(anchor, "box")[i] for i in (0, 1)]
        assert [abs(v) for v in delta] == pytest.approx([moved, moved], abs=1e-5), (
            "a corner anchor moves onto the middle of the corner's arc, which is "
            f"{moved:.4f}mm in from the box corner on each axis."
        )


# ---------------------------------------------------------------------------
# The model itself
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("anchor_name", [a for a in ANCHORS if a != "CENTER"])
def test_an_ellipse_anchor_point_is_on_the_ellipse_and_in_the_anchors_direction(anchor_name: str) -> None:
    """The closed form BOSL2 uses: the ray from the centre, met at the curve."""
    semi_x, semi_y = 10.0, 6.0
    direction = Anchor[anchor_name].vector_2d
    at = EllipseAnchor2D(semi_x, semi_y).point(Anchor[anchor_name])
    assert (at[0] / semi_x) ** 2 + (at[1] / semi_y) ** 2 == pytest.approx(1.0, abs=1e-12)
    cross = at[0] * float(direction[1]) - at[1] * float(direction[0])
    assert cross == pytest.approx(0.0, abs=1e-9)
    assert at[0] * float(direction[0]) + at[1] * float(direction[1]) > 0


def test_every_anchor_geometry_brings_its_own_point_to_the_origin() -> None:
    """`offset` is `point` negated, which is the whole of what a constructor does with it."""
    for geometry in (
        EllipseAnchor2D(10, 6),
        TrapezoidAnchor2D(width1=20, height=12, width2=10, shift=2),
        PathAnchor2D([[0, 0], [20, 0], [20, 10], [0, 14]]),
        PathAnchor2D([[0, 0], [20, 0], [20, 10], [0, 14]], extent=False),
    ):
        for anchor_name in ANCHORS:
            anchor = getattr(Anchor, anchor_name)
            at = geometry.point(anchor)
            assert geometry.offset(anchor) == pytest.approx([-at[0], -at[1]])


def test_a_ray_anchor_that_misses_the_outline_says_so() -> None:
    """The ray anchor is undefined for a direction that leaves the outline; it used to fall back.

    `anchor_offset_generic` silently returned the *hull* answer when the ray missed, which is a
    different point by any amount at all -- the kind of quiet substitution SPEC B-9 is about.
    """
    away = PathAnchor2D([[5, 5], [7, 5], [7, 7], [5, 7]], extent=False)
    with pytest.raises(Bosl2ValueError, match="without crossing it"):
        away.point(Anchor.LEFT)
    # The hull anchor is defined for every direction, which is why it is what the message suggests.
    assert PathAnchor2D(away.points).point(Anchor.LEFT) == pytest.approx([5.0, 6.0])
