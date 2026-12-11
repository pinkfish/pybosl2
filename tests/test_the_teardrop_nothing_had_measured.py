# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""The teardrop mask, generalised to everything BOSL2 states it with (T170).

`Mask2D.tear` was a right-angled teardrop with a hardcoded 45-degree overhang and one dimension,
plus a `maxgap` that did nothing. T169 found it had never been *compared* with upstream at all --
BOSL2 spells it `mask2d_teardrop` and the scan matches on the name -- so ten arguments were
invisible rather than merely missing. This builds them.

The claims that matter here, in the order they are made:

* the right-angled default is **unchanged**, vertex for vertex, so generalising cost nothing;
* the five dimensions are five measures of **one arc**, so they agree exactly;
* `angle` is measured from **vertical**, which the default 45 hides, because 45 from vertical is
  also 45 from horizontal -- the same trap T168 found in the chamfer's `width`/`height`;
* nothing on the cut leans further from vertical than `angle`, at **every** resolution, which is
  the one place this port is deliberately tighter than upstream.

Validated against real BOSL2 v2.0.791 run under OpenSCAD: ten parameter sets agree to the six
figures `echo` prints, and the areas converge as the resolution rises (see TASKS.md T170).
"""

import math

import pytest

from pybosl2 import Mask2D
from pybosl2.exceptions import Bosl2ValueError

# The profile's point order, which every geometric test here reads: the shadow of the tip under
# the first face, the two skirt points, the arc, then the tip itself.
_SHADOW, _UNDER, _PAST, _ARC = 0, 1, 2, 3


def _pts(**kw: object) -> list[tuple[float, float]]:
    """Return the profile as plain tuples, so `math.dist` and friends apply."""
    return [(float(x), float(y)) for x, y in Mask2D.tear(**kw)]  # type: ignore[arg-type]


def _leans_from_vertical(path: list[tuple[float, float]]) -> list[float]:
    """Return how far each segment of the *cut* leans from vertical, in degrees.

    The cut is the arc and the straight run -- everything from :data:`_ARC` on. The skirt is not
    part of the surface the mask leaves behind, so it is not bound by the overhang limit.
    """
    out = []
    for i in range(_ARC + 1, len(path)):
        (x0, y0), (x1, y1) = path[i - 1], path[i]
        out.append(90.0 - abs(math.degrees(math.atan2(y1 - y0, x1 - x0))))
    return out


def _area(path: list[tuple[float, float]]) -> float:
    """The shoelace area, which is only the true area if the outline does not cross itself."""
    return abs(sum(path[i - 1][0] * path[i][1] - path[i][0] * path[i - 1][1] for i in range(len(path)))) / 2


def _simple(path: list[tuple[float, float]]) -> bool:
    """Whether the outline is a simple polygon -- no two non-adjacent edges crossing."""

    def side(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    def crosses(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]) -> bool:
        d1, d2, d3, d4 = side(c, d, a), side(c, d, b), side(a, b, c), side(a, b, d)
        return ((d1 > 1e-12 and d2 < -1e-12) or (d1 < -1e-12 and d2 > 1e-12)) and (
            (d3 > 1e-12 and d4 < -1e-12) or (d3 < -1e-12 and d4 > 1e-12)
        )

    n = len(path)
    return not any(
        crosses(path[i], path[(i + 1) % n], path[j], path[(j + 1) % n])
        for i in range(n)
        for j in range(i + 1, n)
        if j != i and (j + 1) % n != i and (i + 1) % n != j
    )


def _tangent_lean_at_handover(path: list[tuple[float, float]]) -> float:
    """How far from vertical the arc's *true* tangent leans where it hands over to the straight run.

    The chords of a sampled arc are no use for this: each chord's direction is the tangent at the
    middle of the step it spans, so a chord inside the limit can hide an arc that has already gone
    past it. This fits the circle through the last three arc points -- which is exact, they are on
    it -- and reads the tangent at the last one.
    """
    (ax, ay), (bx, by), (cx, cy) = path[-4], path[-3], path[-2]
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax**2 + ay**2) * (by - cy) + (bx**2 + by**2) * (cy - ay) + (cx**2 + cy**2) * (ay - by)) / d
    uy = ((ax**2 + ay**2) * (cx - bx) + (bx**2 + by**2) * (ax - cx) + (cx**2 + cy**2) * (bx - ax)) / d
    radial = (cx - ux, cy - uy)
    tangent = (-radial[1], radial[0])
    if tangent[0] * (cx - bx) + tangent[1] * (cy - by) < 0:
        tangent = (radial[1], -radial[0])
    return 90.0 - abs(math.degrees(math.atan2(tangent[1], tangent[0])))


def test_the_right_angled_default_is_unchanged() -> None:
    """Vertex for vertex, what `Mask2D.tear(4)` built before any of this.

    Generalising a mask is only free if the shape it already made does not move, and for this one
    it is arithmetically free: at a right angle the joint distance equals the radius, so the arc
    this now computes from `mask_angle` is the arc it drew by hand.
    """
    assert [[round(float(x), 12), round(float(y), 12)] for x, y in Mask2D.tear(4.0)] == [
        [2.343145750508, -0.01],
        [-0.01, -0.01],
        [-0.01, 4.0],
        [0.0, 4.0],
        [0.304481869955, 2.46926627054],
        [1.171572875254, 1.171572875254],
        [2.343145750508, 0.0],
    ]


@pytest.mark.parametrize("mask_angle", [45.0, 60.0, 90.0, 120.0, 150.0])
def test_the_five_dimensions_are_five_measures_of_one_arc(mask_angle: float) -> None:
    """`radius`, `diameter`, `height`, `cut` and `joint` fix the same profile exactly (C-21).

    Not approximately: each is a closed-form restatement of the arc's radius, so converting by
    hand and asking the other way round must return the identical path.
    """
    radius, half = 4.0, math.tan(math.radians(mask_angle / 2))
    joint = radius / half
    # An overhang every edge in the sweep can hold: the bound is `mask_angle - 90`, so a very
    # obtuse edge cannot take the default 45 at all.
    angle = max(45.0, mask_angle - 85.0)
    expect = _pts(radius=radius, angle=angle, mask_angle=mask_angle, fn=32)
    others = {
        "diameter": {"diameter": 2 * radius},
        "joint": {"joint": joint},
        "height": {"height": joint * math.sin(math.radians(mask_angle))},
        "cut": {"cut": radius * (1.0 / math.sin(math.radians(mask_angle / 2)) - 1.0)},
    }
    for name, kw in others.items():
        got = _pts(angle=angle, mask_angle=mask_angle, fn=32, **kw)
        assert len(got) == len(expect), name
        assert max(math.dist(p, q) for p, q in zip(expect, got, strict=True)) < 1e-9, name


def test_the_angle_is_measured_from_vertical_and_the_default_hides_it() -> None:
    """45 from vertical is also 45 from horizontal, so only another value tells them apart.

    This is the chamfer's trap from T168 in a second place: a default sitting exactly where two
    readings of an argument coincide. Upstream's synopsis settles it -- "specified max angle from
    vertical" -- and `angle=20` has to mean a run 20 degrees off vertical, 70 off horizontal.
    """
    for angle in (20.0, 45.0, 70.0):
        run = _leans_from_vertical(_pts(radius=4.0, angle=angle, fn=64))[-1]
        assert run == pytest.approx(angle, abs=1e-9), angle
    # And the reading that would have been wrong: the run is not `angle` from horizontal.
    shallow = _pts(radius=4.0, angle=20.0, fn=64)
    (x0, y0), (x1, y1) = shallow[-2], shallow[-1]
    assert abs(math.degrees(math.atan2(y1 - y0, x1 - x0))) == pytest.approx(70.0, abs=1e-9)


@pytest.mark.parametrize("mask_angle", [45.0, 60.0, 90.0, 120.0, 135.0])
@pytest.mark.parametrize("angle", [20.0, 45.0, 70.0, 85.0])
def test_nothing_on_the_cut_leans_further_from_vertical_than_angle(mask_angle: float, angle: float) -> None:
    """The whole point of the profile: the overhang limit holds, and is reached.

    Reached matters as much as held -- a mask that simply rounded less would satisfy a one-sided
    bound while wasting the material the teardrop exists to keep.
    """
    if not mask_angle - 90 < angle < 90:
        pytest.skip(f"angle {angle} is outside what a {mask_angle}-degree edge can hold")
    leans = _leans_from_vertical(_pts(radius=4.0, angle=angle, mask_angle=mask_angle, fn=64))
    assert max(leans) == pytest.approx(angle, abs=1e-9)


_LIMIT_CASES = [(30.0, 75.0), (45.0, 115.0), (30.0, 90.0), (70.0, 120.0)]


@pytest.mark.parametrize("fn", [8, 16, 32, 64, 256])
@pytest.mark.parametrize(("angle", "mask_angle"), _LIMIT_CASES)
def test_the_straight_run_is_at_the_limit_at_every_resolution(fn: int, angle: float, mask_angle: float) -> None:
    """Down to `fn=8`, where the arc is a single segment, the run still leaves at exactly *angle*."""
    path = _pts(radius=4.0, angle=angle, mask_angle=mask_angle, fn=fn)
    assert max(_leans_from_vertical(path)) == pytest.approx(angle, abs=1e-9)


@pytest.mark.parametrize("fn", [64, 256])
@pytest.mark.parametrize(("angle", "mask_angle"), _LIMIT_CASES)
def test_the_limit_holds_on_the_arc_itself_and_not_only_on_the_run(fn: int, angle: float, mask_angle: float) -> None:
    """The one place this port is deliberately tighter than upstream, and the reason to be.

    The run leaving at the right angle is not the whole claim -- the *arc* must not have gone past
    the limit before handing over. BOSL2 truncates by **dropping sampled points** whose chord has
    already gone shallower than the limit, and a chord is the tangent at the middle of its step, so
    the point it keeps can be one whose own tangent is already past it. Measured on real BOSL2:
    asking for 30 degrees on a right angle at ``$fn=32`` leaves an arc leaning **33.75**, and 45
    on a 115-degree edge leaves **46.67**. It straddles the limit as the sampling falls and only
    converges as the resolution rises.

    Overshooting is the direction that matters, because the limit is a printability constraint.
    This port solves for the tangent point instead, so the bound is exact and not merely close.
    """
    path = _pts(radius=4.0, angle=angle, mask_angle=mask_angle, fn=fn)
    assert len(path) - 4 >= 3, "three arc points are needed to read the tangent off the circle"
    assert _tangent_lean_at_handover(path) == pytest.approx(angle, abs=1e-9)


def test_an_acute_edge_takes_a_zero_or_even_negative_angle() -> None:
    """Both of upstream's own documented examples for this, which a from-horizontal reading forbids.

    `mask_angle - 90` is negative on an acute edge, so the bound genuinely opens below zero there:
    BOSL2's examples are `mask_angle=44, angle=0` and the same with a negative angle.
    """
    for angle in (0.0, -30.0, -45.0):
        leans = _leans_from_vertical(_pts(radius=10.0, angle=angle, mask_angle=44.0, fn=64))
        assert max(leans) == pytest.approx(angle, abs=1e-9)
    # A vertical run is a straight drop, so the profile ends directly below where the arc stopped.
    flat = _pts(radius=10.0, angle=0.0, mask_angle=44.0, fn=64)
    assert flat[-1][0] == pytest.approx(flat[-2][0], abs=1e-9)


def test_the_angle_bounds_are_upstreams_and_both_exclusive() -> None:
    """`mask_angle - 90 < angle < 90`, naming the limit the caller has to come inside of."""
    for mask_angle, angle in ((90.0, 0.0), (90.0, 90.0), (90.0, 91.0), (120.0, 30.0), (44.0, -46.0)):
        with pytest.raises(Bosl2ValueError, match="angle must be between"):
            Mask2D.tear(radius=4.0, angle=angle, mask_angle=mask_angle)
    # Just inside, on the same edges, builds.
    assert len(_pts(radius=4.0, angle=0.001, mask_angle=90.0, fn=32)) > 4
    assert len(_pts(radius=4.0, angle=89.999, mask_angle=90.0, fn=32)) > 4


def test_giving_no_dimension_says_which_five_would_do() -> None:
    """SPEC D-2 allows no required argument, so the message carries the requirement instead."""
    with pytest.raises(Bosl2ValueError, match="give one of radius, diameter, height, cut or joint"):
        Mask2D.tear()


@pytest.mark.parametrize(
    "kw",
    [
        {"radius": 4.0, "height": 4.0},
        {"radius": 4.0, "cut": 1.0},
        {"radius": 4.0, "joint": 4.0},
        {"height": 4.0, "cut": 1.0},
        {"height": 4.0, "joint": 4.0},
        {"cut": 1.0, "joint": 4.0},
        {"diameter": 8.0, "joint": 4.0},
        {"radius": 4.0, "height": 4.0, "cut": 1.0},
    ],
)
def test_two_dimensions_are_refused_naming_the_conflict(kw: dict[str, float]) -> None:
    """Five names for one arc means two of them is a contradiction, not a refinement."""
    with pytest.raises(Bosl2ValueError, match="each one fixes the same arc"):
        Mask2D.tear(**kw)  # type: ignore[arg-type]


@pytest.mark.parametrize("name", ["radius", "diameter", "height", "cut", "joint"])
@pytest.mark.parametrize("value", [0.0, -1.0])
def test_every_dimension_must_be_positive(name: str, value: float) -> None:
    """And the message names the spelling the caller used, not the one it resolved to (SPEC E-2)."""
    said = "radius" if name == "diameter" else name
    with pytest.raises(Bosl2ValueError, match=f"{said} must be positive"):
        Mask2D.tear(**{name: value})  # type: ignore[arg-type]


def test_height_is_the_reach_above_the_face_it_cuts() -> None:
    """Upstream's reason for the spelling: "a consistent mask height, no matter what the mask angle".

    Measured on the arc's own top point, because at an acute angle the excess skirt runs *past*
    the second face and so sits a hair above it.
    """
    for mask_angle in (45.0, 60.0, 90.0, 120.0, 150.0):
        for height in (3.0, 7.0):
            path = _pts(height=height, angle=max(45.0, mask_angle - 85.0), mask_angle=mask_angle, fn=64)
            reach = path[_ARC][1] - path[_UNDER][1] - 0.01
            assert reach == pytest.approx(height, abs=1e-9), (mask_angle, height)


def test_flat_top_is_the_one_place_the_height_spelling_changes() -> None:
    """Squaring the far side off folds the inset into what `height` measures.

    Upstream's correction is ``height + inset.x * cos(mask_angle)``, and it is exactly the term
    that vanishes at a right angle -- which is why a hardcoded 90-degree mask could ignore it and
    stay right, and why nothing in this port noticed it was missing. Pinned as a closed form,
    because asserting only that `flat_top` *changes* the profile passes without the correction:
    squaring the top off moves the skirt either way.
    """
    for mask_angle in (60.0, 75.0, 90.0, 120.0):
        angle = max(45.0, mask_angle - 85.0)
        for inset_x in (0.0, 2.0, 4.0):
            common = {
                "height": 6.0,
                "mask_angle": mask_angle,
                "inset": (inset_x, 1.0),
                "angle": angle,
                "fn": 64,
            }
            square = _pts(flat_top=True, **common)
            angled = _pts(flat_top=False, **common)
            # `_UNDER` sits one *excess* below the first face, which is where the mask is measured
            # from, so that is the baseline for both.
            base = square[_UNDER][1] + 0.01
            bend = inset_x * math.cos(math.radians(mask_angle))
            assert square[_ARC][1] - base == pytest.approx(1.0 + 6.0 + bend, abs=1e-9), (mask_angle, inset_x)
            # Without `flat_top` the inset does not enter the height at all.
            assert angled[_ARC][1] - (angled[_UNDER][1] + 0.01) == pytest.approx(7.0, abs=1e-9)


def test_radius_and_joint_coincide_only_at_a_right_angle() -> None:
    """`radius = joint * tan(mask_angle / 2)`, the roundover's tangent relation.

    So the two spellings are interchangeable at 90 degrees and nowhere else -- worth pinning,
    because it is the identity that made the old hardcoded mask look like it took a radius when
    the number it used was a joint distance.
    """
    for mask_angle in (45.0, 60.0, 120.0, 150.0):
        angle = max(50.0, mask_angle - 85.0)
        by_radius = _pts(radius=4.0, angle=angle, mask_angle=mask_angle, fn=32)
        by_joint = _pts(joint=4.0, angle=angle, mask_angle=mask_angle, fn=32)
        assert _area(by_radius) != pytest.approx(_area(by_joint), rel=1e-9), mask_angle
    same_r = _pts(radius=4.0, mask_angle=90.0, fn=32)
    same_j = _pts(joint=4.0, mask_angle=90.0, fn=32)
    assert max(math.dist(p, q) for p, q in zip(same_r, same_j, strict=True)) < 1e-12


def test_the_profile_is_a_simple_polygon_wherever_upstreams_is() -> None:
    """A mask that crosses itself has no interior to subtract, so this is the gate on the sweep.

    Two of the 648 combinations do cross -- a large asymmetric inset on a 150-degree edge without
    `flat_top` -- and **upstream crosses on exactly those two and no others**, checked against
    BOSL2 under OpenSCAD. Replicated rather than guarded, and recorded as found-and-not-fixed.
    """
    folds = {(150.0, 70.0), (150.0, 85.0)}
    checked = 0
    for mask_angle in (30.0, 45.0, 60.0, 90.0, 120.0, 150.0):
        for angle in (-20.0, 0.0, 20.0, 45.0, 70.0, 85.0):
            if not mask_angle - 90 < angle < 90:
                continue
            for inset in (0.0, 1.5, (2.0, 1.0)):
                for flat_top in (False, True):
                    for spelling in ("radius", "height", "cut", "joint"):
                        path = _pts(
                            mask_angle=mask_angle,
                            angle=angle,
                            inset=inset,
                            flat_top=flat_top,
                            fn=48,
                            **{spelling: 4.0},
                        )
                        checked += 1
                        assert len(path) == len(set(path)), "no duplicated vertex"
                        expect_fold = (
                            (mask_angle, angle) in folds
                            and inset == (2.0, 1.0)
                            and not flat_top
                            and spelling == "radius"
                        )
                        assert _simple(path) is not expect_fold, (mask_angle, angle, inset, flat_top, spelling)
    assert checked == 648, f"the sweep should cover 648 profiles, covered {checked}"


def test_mask_angle_must_be_an_edge() -> None:
    """The family's shared guard, reached through this profile too."""
    for mask_angle in (0.0, 180.0, -30.0, 200.0):
        with pytest.raises(Bosl2ValueError, match="mask_angle must be between 0 and 180"):
            Mask2D.tear(radius=4.0, mask_angle=mask_angle)


def test_excess_must_be_non_negative() -> None:
    """Upstream asserts it too, and a negative skirt would pull the mask off the face it cuts."""
    with pytest.raises(Bosl2ValueError, match="excess must be non-negative"):
        Mask2D.tear(radius=4.0, excess=-1.0)


def test_the_abbreviations_stay_out_of_the_signature() -> None:
    """BOSL2 takes `r`, `d` and `h`; this port takes the words they stand for.

    `Mask2D.tear(r)` was one of the port's last abbreviation-only parameters, which T169 recorded
    after T168's entry claimed wrongly that `partition_mask` held the only one left.
    """
    import inspect

    parameters = inspect.signature(Mask2D.tear).parameters
    for word in ("radius", "diameter", "height", "cut", "joint", "angle", "mask_angle", "inset", "flat_top", "excess"):
        assert word in parameters, word
    for short in ("r", "d", "h", "ang"):
        assert short not in parameters, short


def test_the_parameter_that_did_nothing_is_gone() -> None:
    """`maxgap` was declared, documented "unused", discarded with `_ = maxgap`, and is not BOSL2's.

    It appears nowhere in the pinned upstream tree, so it was a port invention that never had an
    effect -- SPEC B-9's defect class, found by T169 while reading rather than by any instrument.
    """
    import inspect

    assert "maxgap" not in inspect.signature(Mask2D.tear).parameters
    with pytest.raises(TypeError, match="maxgap"):
        Mask2D.tear(radius=4.0, maxgap=2.0)  # type: ignore[call-arg]


def test_the_teardrops_row_closed_in_the_argument_scan() -> None:
    """Ten gaps to none: the second upstream callable in `masks.scad` to come off that page.

    Pinned because the figure is the point of the task, and because a row that closes by the scan
    losing sight of the callable again would read exactly the same in the total (T169).
    """
    import sys

    sys.path.insert(0, ".")
    from docs._argcovgen import compared, residue

    assert "masks.scad:mask2d_teardrop" not in residue()
    assert compared() >= 252, "the renamed callable is still being compared"
