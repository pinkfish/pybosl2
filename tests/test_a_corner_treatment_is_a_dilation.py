# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""A rounded corner is a dilation, and a field can do it exactly (T157, SPEC PAR-4, B-9, E-8).

`regular_ngon(rounding=)` refused on the SDF backend with the reason *"the sdf ngon has no corner
rounding; build it on the csg backend, or round the field with `.round()` afterwards."* Both halves
are wrong, and this file measures both.

**The hint does not work.** Growing a field is `f - r`, which is the dilation only where `f` is a
true Euclidean distance. The convex-polygon field is `max` over the edges' half-planes, which
`_polygon_sdf_xy` documents as exact near every face and *an underestimate out past the vertices* --
so `offset(r)` rounds the corners by too little, by **0.02mm on a 12-gon, 0.40mm on a hexagon and
1.91mm on a triangle**, worst where the corner is sharpest. `test_the_offset_route_does_not_round_a_corner`
holds that measurement, because it is the reason the refusal's successor is a different construction
rather than a smaller tolerance.

**And the shape was buildable all along.** Every point within `r` of a convex `P` has its nearest
point of `P` on an *edge*, so the dilation is `P` together with one stadium per edge, and a stadium
is an exact field. That is `_dilated_polygon_sdf`, and against BOSL2's own outline it is exact to
**3.6e-15** on five n-gons and **8.9e-15** on four trapezoids. Nine stated reasons in this campaign
had not survived being checked before this one; this is the tenth.

Chamfers come along with it, and BOSL2 has **two conventions** for them, which this file keeps
apart because mixing them is a silent 0.4-2.0mm error: `trapezoid` cuts at the corner circle's
tangent points, while `regular_ngon` cuts *perpendicular to the vertex axis*.

The last measurement here is a defect the constructions found rather than needed: BOSL2 guards an
n-gon's chamfer with `inset >= radius`, which is the right limit for a *rounding* and far too loose
for a chamfer -- it allowed 9.66 on a 12-gon of radius 10 where the outline self-intersects above
0.668, a factor of 14, and built the crossed shape in silence. Both backends now refuse it with
the limit named (SPEC E-8).
"""

from __future__ import annotations

import math

import pytest

from pybosl2._backend import use_backend
from pybosl2.exceptions import Bosl2ValueError, UnsupportedByBackendError
from pybosl2.sdf._libfive import lv
from pybosl2.sdf.paths import _corner_circle_centres, _dilated_polygon_sdf
from pybosl2.sdf.shapes2d import regular_ngon2d, star2d, trapezoid2d
from pybosl2.shapes2d.curves import _rotate2d
from pybosl2.shapes2d.square import _regular_ngon_path, _trapezoid_path

#: n-gons to check, each with a treatment that fits it.
NGONS: list[tuple[int, float, float]] = [(6, 20, 3), (5, 12, 1.5), (3, 25, 4), (4, 15, 2), (12, 10, 0.5)]
NGON_IDS = ["hexagon", "pentagon", "triangle", "square", "12-gon"]

#: trapezoids to check: upright, sheared, rectangular, and strongly tapered.
TRAPEZOIDS: list[tuple[float, float, float, float, float]] = [
    (20, 30, 15, 0, 3),
    (20, 30, 15, 5, 2),
    (10, 20, 20, 0, 1.5),
    (25, 40, 10, -3, 2.5),
]
TRAPEZOID_IDS = ["upright", "sheared", "rectangular", "tapered"]

#: How far off the field may be at a vertex of the other backend's outline. These agree to about
#: 1e-15; the allowance is for the arithmetic, not for the construction.
EXACT = 1e-13


def _worst_on(shape: object, path: list[list[float]]) -> float:
    """Return the worst |field| over *path*: T47's instrument, in two dimensions.

    The strongest cross-backend statement available is "is the field zero where the other backend
    put a vertex" -- a bounding box cannot tell a rounded corner from a cut one, and both outlines
    here have the same box.

    Args:
        shape: the 2-D field shape to sample.
        path: the other backend's outline.

    Returns:
        The largest absolute field value over the outline's points, in mm.

    """
    tree = shape._sdf_fn(lv.x(), lv.y())  # type: ignore[attr-defined]
    return max(abs(float(tree(point[0], point[1], 0.0))) for point in path)


def _star_path(tips: int, radius: float, inner: float, **turns: object) -> list[list[float]]:
    """Return the CSG star's own outline, including the turn its align options apply."""
    path = []
    for index in range(2 * tips, 0, -1):
        theta = math.radians(180.0 * index / tips)
        reach = inner if index % 2 else radius
        path.append([reach * math.cos(theta), reach * math.sin(theta)])
    extra = 0.0
    tip, pit = turns.get("align_tip"), turns.get("align_pit")
    if tip is not None:
        extra += math.degrees(math.atan2(tip[1], tip[0]))  # type: ignore[index]
    elif pit is not None:
        extra += math.degrees(math.atan2(pit[1], pit[0])) + 180.0 / tips  # type: ignore[index]
    if turns.get("realign"):
        extra -= 180.0 / tips
    return [list(_rotate2d(point, extra)) for point in path] if extra else path


@pytest.mark.parametrize(("sides", "radius", "rounding"), NGONS, ids=NGON_IDS)
def test_a_rounded_ngon_is_exact_on_the_field(sides: int, radius: float, rounding: float) -> None:
    """The refusal's first half, retired: the field agrees with BOSL2's outline to 1e-15."""
    worst = _worst_on(
        regular_ngon2d(num_sides=sides, radius=radius, rounding=rounding, res=40),
        _regular_ngon_path(sides, radius, rounding=rounding, fn=256),
    )
    assert worst < EXACT, f"the rounded {sides}-gon's field is off by {worst:.3e}mm at its own outline"


@pytest.mark.parametrize(("sides", "radius", "chamfer"), NGONS, ids=NGON_IDS)
def test_a_chamfered_ngon_cuts_perpendicular_to_its_vertex_axis(sides: int, radius: float, chamfer: float) -> None:
    """The n-gon's chamfer convention, which is not the trapezoid's."""
    worst = _worst_on(
        regular_ngon2d(num_sides=sides, radius=radius, chamfer=chamfer, res=40),
        _regular_ngon_path(sides, radius, chamfer=chamfer, fn=256),
    )
    assert worst < EXACT, f"the chamfered {sides}-gon's field is off by {worst:.3e}mm"


@pytest.mark.parametrize(("height", "width1", "width2", "shift", "amount"), TRAPEZOIDS, ids=TRAPEZOID_IDS)
def test_a_treated_trapezoid_is_exact_on_the_field(
    height: float, width1: float, width2: float, shift: float, amount: float
) -> None:
    """The same two constructions on an outline whose corners are all different."""
    sizes = {"height": height, "width1": width1, "width2": width2, "shift": shift}
    rounded = _worst_on(
        trapezoid2d(**sizes, rounding=amount, res=40),
        _trapezoid_path(height, width1, width2, shift, 0, amount, False, 256, None, None),
    )
    chamfered = _worst_on(
        trapezoid2d(**sizes, chamfer=amount, res=40),
        _trapezoid_path(height, width1, width2, shift, amount, 0, False, 256, None, None),
    )
    assert rounded < EXACT, f"the rounded trapezoid is off by {rounded:.3e}mm"
    assert chamfered < EXACT, f"the chamfered trapezoid is off by {chamfered:.3e}mm"


def test_the_offset_route_does_not_round_a_corner() -> None:
    """The refusal's hint, measured: `offset(r)` on a polygon field is not the dilation.

    This is the negative control for the construction above. If `offset` ever did round a corner
    correctly, `_dilated_polygon_sdf` would be unnecessary machinery -- so the fact that it does
    not is asserted, with the sharpness ordering that says *why* it does not (the half-plane field
    underestimates past a vertex, and a sharper vertex underestimates by more).
    """
    errors: dict[int, float] = {}
    for sides, radius, rounding in NGONS:
        half = math.radians((180 - 360.0 / sides) / 2)
        inset = rounding / math.sin(half)
        grown = regular_ngon2d(num_sides=sides, radius=radius - inset, res=40).offset(rounding)
        errors[sides] = _worst_on(grown, _regular_ngon_path(sides, radius, rounding=rounding, fn=256))
    assert min(errors.values()) > 1e-3, (
        f"offset() now rounds a polygon's corners to {min(errors.values()):.3e}mm, so the union "
        f"construction may no longer be needed -- re-read `_dilated_polygon_sdf` ({errors})"
    )
    assert errors[3] > errors[6] > errors[12], (
        f"the error no longer grows with the corner's sharpness, which is the mechanism this "
        f"rests on: triangle/hexagon/12-gon were 1.91/0.40/0.02mm, now {errors}"
    )


@pytest.mark.parametrize(("sides", "radius", "rounding"), NGONS, ids=NGON_IDS)
def test_the_two_chamfer_conventions_are_not_interchangeable(sides: int, radius: float, rounding: float) -> None:
    """Cutting an n-gon's corner at the tangent chord instead would be a silent 0.4-2.0mm error."""
    from pybosl2.sdf.paths import _ccw, _corner_cut_points, _halfplane_max_sdf

    base = [
        [radius * math.cos(2 * math.pi * index / sides), radius * math.sin(2 * math.pi * index / sides)]
        for index in range(sides)
    ]
    tree = _halfplane_max_sdf(lv.x(), lv.y(), _ccw(_corner_cut_points(base, rounding)))
    path = _regular_ngon_path(sides, radius, chamfer=rounding, fn=256)
    worst = max(abs(float(tree(point[0], point[1], 0.0))) for point in path)
    assert worst > 1e-3, (
        f"the tangent-chord chamfer now matches the n-gon's to {worst:.3e}mm, so the two "
        f"conventions have converged and `_ngon_chamfer_points` is redundant"
    )


@pytest.mark.parametrize(("sides", "radius"), [(12, 10), (6, 20), (4, 15), (3, 25)])
def test_an_oversized_ngon_chamfer_is_refused_on_both_backends(sides: int, radius: float) -> None:
    """The defect the constructions found: BOSL2's own guard is the rounding's, not the chamfer's.

    A chamfer face reaches `chamfer*cot(180/n)` either side of the inset vertex, so it has to stay
    inside its own half-step or neighbouring faces cross. BOSL2 checks `inset >= radius` instead,
    which on a 12-gon of radius 10 allows 9.66 against a real limit of 0.668 -- and built the
    self-intersecting outline without a word.
    """
    step = math.radians(180.0 / sides)
    limit = radius / (1 / math.tan(step) ** 2 + 1 / math.cos(step))
    loose = radius * math.cos(step)  # where BOSL2's own guard bites
    assert loose > limit, "the old guard is no longer the looser one, so this measures nothing"

    # just inside the limit builds on both backends, and the two agree
    inside = limit * 0.95
    worst = _worst_on(
        regular_ngon2d(num_sides=sides, radius=radius, chamfer=inside, res=40),
        _regular_ngon_path(sides, radius, chamfer=inside, fn=256),
    )
    assert worst < EXACT

    # just outside it is refused, by both, with the limit named
    outside = limit * 1.05
    for build in (
        lambda: _regular_ngon_path(sides, radius, chamfer=outside, fn=64),
        lambda: regular_ngon2d(num_sides=sides, radius=radius, chamfer=outside, res=40),
    ):
        with pytest.raises(Bosl2ValueError) as excinfo:
            build()
        assert "cross" in str(excinfo.value), f"the message does not say what goes wrong: {excinfo.value}"
        assert f"{limit:.6g}" in str(excinfo.value), "the message does not name the limit"


@pytest.mark.parametrize(
    "turns",
    [{"align_tip": [1, 1]}, {"align_side": [0, 1]}, {"align_tip": [-1, 0]}, {"realign": True}],
    ids=["tip-diagonal", "side-up", "tip-left", "realign"],
)
def test_the_ngon_alignments_are_exact(turns: dict[str, object]) -> None:
    """`align_tip`/`align_side` are a turn about the origin, which a field does exactly."""
    worst = _worst_on(
        regular_ngon2d(num_sides=6, radius=20, res=40, **turns),  # type: ignore[arg-type]
        _regular_ngon_path(6, 20, **turns),  # type: ignore[arg-type]
    )
    assert worst < EXACT, f"{turns} is off by {worst:.3e}mm"


@pytest.mark.parametrize(
    "turns",
    [{"align_tip": [1, 1]}, {"align_pit": [0, 1]}, {"realign": True}, {"align_tip": [-1, 0], "realign": True}],
    ids=["tip-diagonal", "pit-up", "realign", "tip-left-realigned"],
)
def test_the_star_alignments_are_exact(turns: dict[str, object]) -> None:
    """A pit is half a step from a tip, so the star's turn is the n-gon's function."""
    worst = _worst_on(
        star2d(num_sides=5, radius=20, inner_radius=8, res=40, **turns),  # type: ignore[arg-type]
        _star_path(5, 20, 8, **turns),
    )
    assert worst < EXACT, f"{turns} is off by {worst:.3e}mm"


def test_an_alignment_that_breaks_the_symmetry_drops_the_claim() -> None:
    """A turn off the step is not a symmetry of the shape, and the box is read off that claim.

    T136 found a star whose box came back 4.5mm too wide from a stale symmetry claim; an alignment
    is the other way to invalidate one.
    """
    on_step = regular_ngon2d(num_sides=6, radius=20, align_tip=[1, 0], res=40)
    off_step = regular_ngon2d(num_sides=6, radius=20, align_tip=[1, 1], res=40)
    assert on_step._symmetry is not None
    assert off_step._symmetry is None
    # and the box still has to be right without it
    box = off_step.bounds()
    assert box.max_x == pytest.approx(20 * math.cos(math.radians(15)), abs=1e-9)


@pytest.mark.parametrize("name", ["rounding", "chamfer"])
def test_a_per_corner_or_negative_treatment_is_refused_by_name(name: str) -> None:
    """SPEC B-9: what the backend cannot honour is refused with the parameter named, not dropped."""
    sizes = {"height": 20, "width1": 30, "width2": 15}
    for value in ([1, 2, 3, 4], -2):
        with pytest.raises(UnsupportedByBackendError) as excinfo:
            trapezoid2d(**sizes, **{name: value}, res=40)  # type: ignore[arg-type]
        message = str(excinfo.value)
        assert name in message, f"the message does not name the parameter: {message}"
        assert "sdf" in message
    # A list of zeros asks for nothing, and nothing is not a request (SPEC B-9's carve-out, and
    # the hole T40 found in it). It has to build, and build the *untreated* trapezoid -- accepting
    # it and then rounding by some default would be the silent wrong answer from the other side.
    plain = trapezoid2d(**sizes, res=40).bounds()  # type: ignore[arg-type]
    zeros = trapezoid2d(**sizes, **{name: [0, 0, 0, 0]}, res=40).bounds()  # type: ignore[arg-type]
    assert zeros.width == pytest.approx(plain.width, abs=1e-12)
    assert zeros.length == pytest.approx(plain.length, abs=1e-12)


def test_both_treatments_at_once_is_refused_on_both_outlines() -> None:
    """An edge is rounded or chamfered, never both -- including where the chamfer is baked early."""
    for build in (
        lambda: trapezoid2d(height=20, width1=30, width2=15, rounding=3, chamfer=2, res=40),
        lambda: regular_ngon2d(num_sides=6, radius=20, rounding=3, chamfer=2, res=40),
    ):
        with pytest.raises(Bosl2ValueError, match="both rounding and chamfer"):
            build()


def test_the_dilation_reports_the_box_the_rounding_leaves() -> None:
    """SPEC S-2b: the bound matches the solid, and a rounded corner takes the vertex off the box.

    This read 20.0 for a hexagon that reaches 19.54 while the bounds came off the *untreated*
    outline -- out by the rounding's own sagitta, and in the direction that makes a bound useless.
    """
    shape = regular_ngon2d(num_sides=6, radius=20, rounding=3, res=40)
    half = math.radians(60)
    inset = 3 / math.sin(half)
    assert shape.bounds().max_x == pytest.approx(20 - inset + 3, abs=1e-9)
    assert shape.bounds().max_x < 20


@pytest.mark.parametrize(("sides", "radius", "rounding"), NGONS, ids=NGON_IDS)
def test_the_two_backends_agree_on_the_box(sides: int, radius: float, rounding: float) -> None:
    """And the field's box is the exact one: the CSG outline is inscribed, so it never exceeds it.

    The CSG outline is a polygon *through* the arc, so its box can only fall short -- by at most
    the chord's sagitta, and by nothing at all when a sample happens to land on the extreme point.
    That one-sidedness is the check. It is not monotone in `fn`: at `fn=16` a pentagon's sample
    lands exactly on its widest point and the box is exact, while at `fn=512` it straddles it and
    the box is 7.7e-05 short, so "a denser arc is closer" is false and was asserted here once.
    """
    import pybosl2.sdf  # noqa: F401  -- registers the sdf backend
    from pybosl2.flat import regular_ngon

    with use_backend("sdf"):
        field = regular_ngon(sides=sides, radius=radius, rounding=rounding).bounds()
    with use_backend("csg"):
        fine = regular_ngon(sides=sides, radius=radius, rounding=rounding, fn=512).bounds()
    # 1e-6 rather than 0: the two compute the same corner by different arithmetic (sampled trig
    # against the inset-plus-radius), which on a hexagon disagrees in the ninth digit. A real
    # overshoot is the sagitta, four orders of magnitude above that.
    assert fine.max_x <= field.max_x + 1e-6, (
        f"the csg box reaches {fine.max_x - field.max_x:.3e}mm past the field's, which an "
        f"inscribed arc cannot do -- the two are not the same shape"
    )
    assert field.max_x - fine.max_x < 1e-3, f"the boxes differ by {field.max_x - fine.max_x:.3e}mm at fn=512"


def test_the_helper_refuses_a_radius_that_does_not_fit() -> None:
    """A treatment larger than the outline turns its own offset inside out, which is not a shape."""
    square = [[10, 0], [0, 10], [-10, 0], [0, -10]]
    # a radius that fits gives the similar diamond whose apothem is 3 less, and says where: the
    # incircle of this one is 10/sqrt(2), so the centres sit at (10/sqrt(2) - 3)*sqrt(2) out.
    centres = _corner_circle_centres(square, 3)
    expected = (10 / math.sqrt(2) - 3) * math.sqrt(2)
    assert len(centres) == 4
    for centre in centres:
        assert math.hypot(*centre) == pytest.approx(expected, abs=1e-9)
    # and the guard bites at the incircle, not somewhere short of or past it
    assert _corner_circle_centres(square, 10 / math.sqrt(2) * 0.99) is not None
    with pytest.raises(Bosl2ValueError, match="does not fit"):
        _corner_circle_centres(square, 10 / math.sqrt(2) * 1.01)
    with pytest.raises(Bosl2ValueError, match="does not fit"):
        _corner_circle_centres(square, 20)
    with pytest.raises(Bosl2ValueError, match="radius must be"):
        _dilated_polygon_sdf(lv.x(), lv.y(), square, -1)
