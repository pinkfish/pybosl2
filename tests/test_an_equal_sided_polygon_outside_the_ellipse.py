# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""`ellipse(uniform=True, circumscribe=True)`, and the realignment that puts a polygon on the axes.

T158 ported BOSL2's *inscribed* equal-sided polygon and refused the circumscribed one by name,
on the stated grounds that BOSL2 "reaches that one with a root-find" whose "solution does not
always exist". Both halves of that are true of the **construction**. Neither is true of the
**calls**, which is what T162 measured:

| call | before | BOSL2 |
|---|---|---|
| `ellipse(radius=10, uniform=True, circumscribe=True)` | refused | 32 sides |
| `ellipse(radius=[20, 8], uniform=True, circumscribe=True)` | refused | 32 sides |
| `ellipse(radius=[30, 5], uniform=True, circumscribe=True)` | refused | 32 sides |

BOSL2 does not take the side count the resolution rules hand it and hope. Where no `fn` names a
count it rounds *up* to one the solution exists at -- a multiple of four, or 4k+2 when a
realigned non-circular ellipse needs its vertex off the axis -- which is the whole point of
`_ellipse_circum_uniform`'s first `let`. Over the twelve (radius, realign) pairs swept below,
**eleven** have an answer at the count BOSL2 picks. So the refusal was firing on nearly every
call rather than on the ones with no answer, and the counts that genuinely have none are bad
input -- a `Bosl2ValueError` naming both ways out -- rather than an unbuilt feature.

**The measurement found a second defect, and it was in the half that was already built.** BOSL2's
`realign` does not default to `false`: it defaults to `circum && !uniform`. A circumscribed
polygon is realigned unless it is uniform, because that is what puts its *edge midpoints* on the
axes rather than its vertices, so the polygon touches the ideal ellipse exactly where the radius
was asked for. Left at `False` here, `ellipse(radius=10, circumscribe=True)` reached **10.0551
mm** along X where BOSL2 reaches exactly 10, and since the difference is a half-step turn of the
whole outline, every vertex was off -- up to **2.0832 mm** for `radius=[20, 8]`.

**What the four properties are, and why they cannot be faked.** A polygon that claims to be an
equal-sided circumscribed one has to have edges of one length, have every edge *tangent* to the
ellipse (not merely outside it), have every vertex outside, and wind one way. Tangency is checked
in the frame where the ellipse is the unit circle, so it is the distance from the origin to each
edge's line being 1. Two negative controls say which property is doing the work, and the first
corrected a guess of mine: the equal-*angle* circumscribed polygon is tangent to **1e-16**,
because an affine map carries tangents to tangents, so tangency cannot tell a uniform polygon
from an equal-angle one -- **edge length** is what does, 5.43 mm of spread against under 1e-9.
The *inscribed* uniform polygon is what the third separates, failing it at every vertex.

**The instrument has T160's limit, and it is handled the same way.** The OpenSCAD dump prints 6
significant digits, which is 1e-4 mm on a 20 mm ellipse -- enough to swamp an exactness claim
about edge lengths. So the tight claims are made against `ellipse_circum_uniform_points`, the
helper the constructor calls, and the constructor is tied to it by one test asserting its drawn
outline *is* that polygon to the dump's own precision. Nothing is asserted at a tolerance the
instrument cannot see.
"""

from __future__ import annotations

import math
import re

import pytest

from pybosl2 import flat
from pybosl2 import shapes2d as s2
from pybosl2._backend import use_backend
from pybosl2._edges_lang import Anchor
from pybosl2._helpers import ellipse_circum_sides, ellipse_circum_uniform_points, frag_count
from pybosl2.defaults import use_defaults
from pybosl2.exceptions import Bosl2ValueError

NUM = r"[-+0-9.e]+"

#: Semi-axis pairs, from a circle out to a 6:1 ellipse, both orientations.
RADII: list[list[float]] = [[10, 10], [20, 8], [20, 10], [15, 10], [30, 5], [8, 20]]

#: Side counts to ask for by name, which is how the counts with no solution stay reachable.
COUNTS: list[int] = [3, 4, 5, 6, 7, 8, 10, 12, 16, 18, 24, 30, 36]

#: What the sweep below comes to. Asserted as numbers so neither half can drift unnoticed: a
#: port that quietly stopped finding roots would still pass every per-case check by refusing.
SWEEP_BUILT = 103
SWEEP_REFUSED = 53

#: The dump prints 6 significant digits, so this is what a reading off one can resolve.
DUMP_TOLERANCE = 1e-3


def _equal_sides(path: list[list[float]]) -> float:
    """Return the spread between the longest and shortest edge.

    Args:
        path: The closed outline.

    Returns:
        The longest edge minus the shortest.

    """
    lengths = [math.dist(path[i], path[(i + 1) % len(path)]) for i in range(len(path))]
    return max(lengths) - min(lengths)


def _worst_tangency(path: list[list[float]], semi_x: float, semi_y: float) -> float:
    """Return how far the worst edge is from being tangent to the ellipse.

    Scaling by ``1/semi_x``, ``1/semi_y`` makes the ellipse the unit circle, where tangency is
    the distance from the origin to the edge's line being exactly 1.

    Args:
        path: The closed outline.
        semi_x: The semi-axis along X.
        semi_y: The semi-axis along Y.

    Returns:
        The largest ``|distance - 1|`` over the edges.

    """
    worst = 0.0
    for i in range(len(path)):
        here = (path[i][0] / semi_x, path[i][1] / semi_y)
        after = (path[(i + 1) % len(path)][0] / semi_x, path[(i + 1) % len(path)][1] / semi_y)
        run, rise = after[0] - here[0], after[1] - here[1]
        span = math.hypot(run, rise)
        worst = max(worst, abs(abs(run * here[1] - rise * here[0]) / span - 1.0))
    return worst


def _innermost(path: list[list[float]], semi_x: float, semi_y: float) -> float:
    """Return the smallest ``(x/a)^2 + (y/b)^2`` over the vertices, which is 1 on the ellipse.

    Args:
        path: The closed outline.
        semi_x: The semi-axis along X.
        semi_y: The semi-axis along Y.

    Returns:
        The implicit value at the vertex nearest the ellipse: above 1 is outside.

    """
    return min((x / semi_x) ** 2 + (y / semi_y) ** 2 for x, y in path)


def _signed_area(path: list[list[float]]) -> float:
    """Return twice the signed area, positive counterclockwise.

    Args:
        path: The closed outline.

    Returns:
        The shoelace sum.

    """
    return sum(
        path[i][0] * path[(i + 1) % len(path)][1] - path[(i + 1) % len(path)][0] * path[i][1] for i in range(len(path))
    )


def _outline(shape: object) -> list[list[float]]:
    """Return the first `polygon()` outline in a shape's OpenSCAD dump.

    Args:
        shape: The built 2-D shape.

    Returns:
        The points, in the shape's own coordinates.

    """
    found = re.search(r"polygon\(points = \[\[(.*?)\]\]", str(shape), re.S)
    assert found is not None, f"no polygon in the dump: {str(shape)[:200]}"
    return [
        [float(v) for v in pair.split(",")]
        for pair in re.findall(r"([^][]+)", "[" + found.group(1) + "]")
        if pair.strip(", ")
    ]


def _translation(shape: object) -> list[float]:
    """Return the translation a constructor applied, which is its whole anchoring contribution.

    Args:
        shape: The built 2-D shape.

    Returns:
        The ``[dx, dy]`` translation.

    """
    pattern = rf"multmatrix\(\[\[{NUM}, {NUM}, {NUM}, ({NUM})\], \[{NUM}, {NUM}, {NUM}, ({NUM})\]"
    found = re.findall(pattern, str(shape))
    return [sum(float(pair[0]) for pair in found), sum(float(pair[1]) for pair in found)]


@pytest.mark.parametrize("sides", COUNTS)
@pytest.mark.parametrize("realign", [False, True])
@pytest.mark.parametrize("radius", RADII, ids=lambda r: f"{r[0]}x{r[1]}")
def test_a_circumscribed_uniform_polygon_is_equal_sided_tangent_and_outside(
    radius: list[float], realign: bool, sides: int
) -> None:
    """Either all four properties hold, or the side count is refused with both ways out named."""
    path: list[list[float]] | None = None
    message = ""
    try:
        path = ellipse_circum_uniform_points(radius[0], radius[1], sides, realign)
    except Bosl2ValueError as refused:
        message = str(refused)
    if path is None:
        assert "equal-sided" in message, message
        assert "realign" in message or "side count" in message, message
        return
    label = f"r={radius} realign={realign} n={sides}"
    assert len(path) == sides, label
    assert _equal_sides(path) < 1e-9, f"{label}: edges differ by {_equal_sides(path)}"
    assert _worst_tangency(path, *radius) < 1e-9, f"{label}: {_worst_tangency(path, *radius)} off tangent"
    assert _innermost(path, *radius) > 1.0, f"{label}: a vertex is inside the ellipse"
    assert _signed_area(path) > 0, f"{label}: clockwise"


def test_the_sweep_builds_and_refuses_the_counts_it_is_supposed_to() -> None:
    """A port that stopped finding roots would pass every case above by refusing it."""
    built = refused = 0
    for radius in RADII:
        for realign in (False, True):
            for sides in COUNTS:
                try:
                    ellipse_circum_uniform_points(radius[0], radius[1], sides, realign)
                except Bosl2ValueError:
                    refused += 1
                else:
                    built += 1
    assert (built, refused) == (SWEEP_BUILT, SWEEP_REFUSED)


def test_bosl2s_own_three_documented_examples_come_out_as_documented() -> None:
    """shapes2d.scad's `ellipse` examples, including the one upstream says has no solution.

    Upstream's words: a multiple of four "works even for this elongated ellipse" (r=[20, 8]);
    with `realign=true` and no `$fn` the count is 4k+2 and "the above example has no solution";
    and "choosing a slightly less elongated ellipse gives a result" (r=[20, 10]).
    """
    with use_backend("csg"), use_defaults(fa=50, fs=1):
        assert len(_outline(s2.ellipse(radius=[20, 8], uniform=True, circumscribe=True))) == 8
        with pytest.raises(Bosl2ValueError, match="10 sides"):
            s2.ellipse(radius=[20, 8], uniform=True, circumscribe=True, realign=True)
        rounder = s2.ellipse(radius=[20, 10], uniform=True, circumscribe=True, realign=True)
        assert len(_outline(rounder)) == 10


def test_the_side_count_is_raised_to_one_that_has_a_solution() -> None:
    """BOSL2 picks the count rather than taking what the resolution rules hand it."""
    assert ellipse_circum_sides(30, False, circular=False, fixed_sides=False) == 32
    assert ellipse_circum_sides(30, True, circular=False, fixed_sides=False) == 30
    assert ellipse_circum_sides(29, True, circular=False, fixed_sides=False) == 30
    assert ellipse_circum_sides(30, True, circular=True, fixed_sides=False) == 32
    for count in COUNTS:  # an `fn` that names a count is obeyed, solution or not
        assert ellipse_circum_sides(count, False, circular=False, fixed_sides=True) == count


def test_eleven_of_the_twelve_calls_the_old_refusal_blocked_have_an_answer() -> None:
    """The refusal's stated reason was about the construction, not about the calls.

    At the default resolution the only one of the twelve with no answer is the 6:1 ellipse
    realigned, which is upstream's own "the sides are nearly coplanar, which is why the solution
    fails for skinnier ellipses".
    """
    answered = []
    for radius in RADII:
        for realign in (False, True):
            sides = ellipse_circum_sides(
                frag_count(max(radius)),
                realign,
                circular=radius[0] == radius[1],
                fixed_sides=False,
            )
            try:
                ellipse_circum_uniform_points(radius[0], radius[1], sides, realign)
            except Bosl2ValueError:
                continue
            answered.append((tuple(radius), realign))
    assert len(answered) == 11, answered
    assert ((30, 5), True) not in answered


def test_a_circumscribed_polygon_realigns_by_default_so_it_touches_the_ellipse_on_the_axes() -> None:
    """BOSL2's `realign = default(realign, circum && !uniform)`, left at False here until T162."""
    with use_backend("csg"):
        for radius, aligned, unaligned in (
            (10.0, 10.0, 10.055083),
            (20.0, 20.0, 20.110166),
        ):
            reach = max(point[0] for point in _outline(s2.ellipse(radius=radius, circumscribe=True)))
            assert reach == pytest.approx(aligned, abs=DUMP_TOLERANCE)
            off = s2.ellipse(radius=radius, circumscribe=True, realign=False)
            assert max(point[0] for point in _outline(off)) == pytest.approx(unaligned, abs=DUMP_TOLERANCE)


def test_the_realign_default_is_off_for_a_uniform_or_inscribed_polygon() -> None:
    """`circum && !uniform`: the other three corners of the pair both default to no realignment."""
    with use_backend("csg"):
        plain = _outline(s2.ellipse(radius=[20, 8]))
        assert plain[0] == pytest.approx([20.0, 0.0], abs=DUMP_TOLERANCE), "a vertex is on X+"
        assert _outline(s2.ellipse(radius=[20, 8], realign=False)) == plain
        uniform = _outline(s2.ellipse(radius=[20, 8], uniform=True, circumscribe=True))
        assert uniform[0][1] == pytest.approx(0.0, abs=DUMP_TOLERANCE), "a vertex is on X+"
        assert len(uniform) == 32, "the multiple-of-four count, which realign=True would not take"


def test_an_explicit_realign_still_wins_over_the_default() -> None:
    """A tri-state default has to leave both values reachable, in both directions."""
    with use_backend("csg"):
        forced_on = _outline(s2.ellipse(radius=[20, 8], realign=True))
        assert forced_on[0][1] != pytest.approx(0.0, abs=DUMP_TOLERANCE), "an edge midpoint is on X+"
        assert forced_on == _outline(s2.ellipse(radius=[20, 8], circumscribe=False, realign=True))
        forced_off = _outline(s2.ellipse(radius=[20, 8], circumscribe=True, realign=False))
        assert max(point[0] for point in forced_off) > 20.0 + DUMP_TOLERANCE


def test_the_anchor_radius_is_the_side_count_actually_built() -> None:
    """BOSL2's `sc = 1/cos(180/len(path))` reads the polygon, not the resolution's first guess.

    A radius-10 circle resolves to 30 segments and an equal-sided circumscribed polygon of it
    takes 32, so taking the scale from the resolution would anchor it 0.0067 mm out.
    """
    with use_backend("csg"):
        shape = s2.ellipse(radius=10, uniform=True, circumscribe=True, anchor=Anchor.RIGHT)
        built = -10.0 / math.cos(math.pi / 32)
        guessed = -10.0 / math.cos(math.pi / 30)
        assert _translation(shape)[0] == pytest.approx(built, abs=DUMP_TOLERANCE)
        assert abs(built - guessed) > 5 * DUMP_TOLERANCE, "the two counts must be distinguishable"


def test_the_drawn_outline_is_the_helpers_polygon() -> None:
    """What ties the exactness claims above to what the constructor actually draws."""
    with use_backend("csg"):
        for radius in ([10, 10], [20, 8], [8, 20]):
            drawn = _outline(s2.ellipse(radius=radius, uniform=True, circumscribe=True))
            want = ellipse_circum_uniform_points(
                radius[0],
                radius[1],
                ellipse_circum_sides(
                    frag_count(max(radius)), False, circular=radius[0] == radius[1], fixed_sides=False
                ),
            )
            assert len(drawn) == len(want), radius
            for got, expected in zip(drawn, want, strict=True):
                assert got == pytest.approx(expected, abs=DUMP_TOLERANCE), radius


def test_tangency_cannot_tell_a_uniform_polygon_from_an_equal_angle_one_and_edge_length_can() -> None:
    """Which of the four properties is doing the work, measured rather than assumed.

    The equal-*angle* circumscribed polygon is the affine image of a circle's regular one, and an
    affine map carries tangents to tangents -- so it is tangent to **1e-16**, and tangency says
    nothing at all about uniformity. What separates the two is edge length: 5.43 mm of spread on
    the equal-angle polygon of `r=[20, 8]`, against under 1e-9 on the solved one. The tangency
    check still earns its place in the sweep, because it is what would catch a march that drifted
    off the ellipse while keeping its edges equal.
    """
    semi_x, semi_y, sides = 20.0, 8.0, 12
    scale = 1.0 / math.cos(math.pi / sides)
    equal_angle = [
        [semi_x * scale * math.cos(2 * math.pi * i / sides), semi_y * scale * math.sin(2 * math.pi * i / sides)]
        for i in range(sides)
    ]
    assert _worst_tangency(equal_angle, semi_x, semi_y) < 1e-9, "an affine map preserves tangency"
    assert _equal_sides(equal_angle) == pytest.approx(5.4277, abs=1e-4)
    assert _equal_sides(ellipse_circum_uniform_points(semi_x, semi_y, sides)) < 1e-9


def test_an_inscribed_uniform_polygon_is_inside_where_this_one_is_outside() -> None:
    """The negative control for `circumscribe` itself: the two differ at every vertex."""
    from pybosl2._helpers import ellipse_uniform_points

    inscribed = ellipse_uniform_points(20.0, 8.0, 12)
    assert _innermost(inscribed, 20.0, 8.0) == pytest.approx(1.0), "inscribed vertices are on it"
    outside = ellipse_circum_uniform_points(20.0, 8.0, 12)
    assert _innermost(outside, 20.0, 8.0) > 1.0
    assert min(math.dist(a, b) for a in outside for b in inscribed) > 0.1


def test_a_realigned_multiple_of_four_is_refused_with_the_reason() -> None:
    """Vertices on all four axes are already aligned, so there is no half-step left to take."""
    with pytest.raises(Bosl2ValueError, match="multiple of four"):
        ellipse_circum_uniform_points(20.0, 8.0, 12, realign=True)
    assert len(ellipse_circum_uniform_points(20.0, 8.0, 12)) == 12, "and realign=False is fine"


def test_a_side_count_below_three_is_no_polygon() -> None:
    """The same guard the inscribed half has carried since T158 (SPEC E-4)."""
    with pytest.raises(Bosl2ValueError, match="at least 3 sides"):
        ellipse_circum_uniform_points(10.0, 6.0, 2)


def test_the_facade_builds_the_pair_on_csg_and_still_ignores_it_on_a_field() -> None:
    """B-9: the option is reachable from `pybosl2.flat`, and the field's carve-out is unchanged."""
    with use_backend("csg"):
        assert len(_outline(flat.ellipse(radius=[20, 8], uniform=True, circumscribe=True))) == 32
    with use_backend("sdf"):
        field = flat.ellipse(radius=[20, 8], uniform=True, circumscribe=True)
        plain = flat.ellipse(radius=[20, 8])
        assert field.bounds().size == pytest.approx(plain.bounds().size, abs=0.5)
