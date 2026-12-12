# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""T169's scan left `mask2d_roundover` the largest row in `masks.scad`; these are its six.

`Mask2D.roundover` took a radius and a diameter. Upstream takes four more spellings of the same
size -- `h`/`height`, `cut` and `joint` -- and two options that change the arc itself:
`quarter_round`, which draws a quarter circle whatever the edge angle, and `clip_angle`, which
cuts the shallow bottom off for printing.

The whole resolution turns out to be **one relation**, which is why this was not a transfer of
T170's `_teardrop_dimensions`:

``height = radius * (cos(mask_angle) + sin(clip_angle))``

An unclipped rounding has ``clip_angle = 90``, so any two of radius, height and clip angle fix the
third -- and that is why this is the one mask where two spellings of the size may be given at
once. The teardrop's `height` correction has both the opposite sign *and* the opposite condition,
and `quarter_round` is a different arc, not a different measure of the same one.

One deliberate deviation is measured here rather than asserted: upstream cuts the arc at the
chord between the two vertices either side of the cut height, and the chord runs outside the
circle, so the last segment comes out steeper than `clip_angle` asked for. This port solves the
cut on the circle instead. `test_upstreams_chord_overshoots_the_limit_it_was_given` computes both
and shows which one holds.
"""

from __future__ import annotations

import itertools
import math

import pytest

from pybosl2 import Mask2D
from pybosl2.exceptions import Bosl2ValueError

# The path is `[under the first face, the skirt corner, the far corner, *the arc]`, so the arc
# starts at index 3 and its last point is where the mask lands on the face it cuts.
_ARC = 3


def _pts(**kw: object) -> list[list[float]]:
    return [list(p) for p in Mask2D.roundover(**kw).to_list]  # type: ignore[arg-type]


def _round(path: list[list[float]]) -> list[list[float]]:
    """Round to twelve places, which is where these numbers were captured before the change."""
    return [[round(v, 12) for v in point] for point in path]


def _lean(first: list[float], second: list[float]) -> float:
    """Return how far the step from *first* down to *second* leans from vertical, signed.

    Positive leans the way an overhang does, towards the face the mask lands on; negative leans
    back over the corner, which an acute edge's rounding does at its top and which is exactly why
    `clip_angle` is allowed to be zero or negative there.
    """
    return math.degrees(math.atan2(second[0] - first[0], first[1] - second[1]))


def _leans(path: list[list[float]]) -> list[float]:
    """Return the lean of every arc segment long enough to have a direction."""
    arc = path[_ARC:]
    return [_lean(arc[i], arc[i + 1]) for i in range(len(arc) - 1) if math.dist(arc[i], arc[i + 1]) > 1e-9]


def _circle(a: list[float], b: list[float], c: list[float]) -> tuple[tuple[float, float], float]:
    """Return the ``(centre, radius)`` of the circle through three points."""
    det = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    sq = [p[0] ** 2 + p[1] ** 2 for p in (a, b, c)]
    cx = (sq[0] * (b[1] - c[1]) + sq[1] * (c[1] - a[1]) + sq[2] * (a[1] - b[1])) / det
    cy = (sq[0] * (c[0] - b[0]) + sq[1] * (a[0] - c[0]) + sq[2] * (b[0] - a[0])) / det
    return (cx, cy), math.dist(a, (cx, cy))


def _area(path: list[list[float]]) -> float:
    return (
        abs(
            sum(
                path[i][0] * path[(i + 1) % len(path)][1] - path[(i + 1) % len(path)][0] * path[i][1]
                for i in range(len(path))
            )
        )
        / 2.0
    )


def _simple(path: list[list[float]]) -> bool:
    """Whether the closed outline crosses itself anywhere."""

    def side(o: list[float], p: list[float], q: list[float]) -> float:
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])

    size = len(path)
    for i in range(size):
        for j in range(i + 2, size):
            if i == 0 and j == size - 1:
                continue
            p1, p2 = path[i], path[(i + 1) % size]
            p3, p4 = path[j], path[(j + 1) % size]
            if ((side(p3, p4, p1) > 0) != (side(p3, p4, p2) > 0)) and (
                (side(p1, p2, p3) > 0) != (side(p1, p2, p4) > 0)
            ):
                return False
    return True


# ── nothing that already worked moved ───────────────────────────────────────────────────────────


def test_the_shipped_profiles_are_unchanged_to_the_last_digit() -> None:
    """Six arguments were added and no vertex moved, which is the first thing to establish.

    At a right angle the joint distance equals the radius, so the arc the new resolution derives
    is the arc the old code drew by hand; and `clip_angle` defaults to 90, which is the whole arc
    rather than a cut of length zero. These are the pre-T171 outputs, pinned.
    """
    assert _round(_pts(radius=4.0)) == [
        [4.0, -0.01],
        [-0.01, -0.01],
        [-0.01, 4.0],
        [-0.0, 4.0],
        [0.304481869955, 2.46926627054],
        [1.171572875254, 1.171572875254],
        [2.46926627054, 0.304481869955],
        [4.0, -0.0],
    ]
    assert _round(_pts(radius=4.0, mask_angle=60)) == [
        [6.928203230276, -0.01],
        [-0.017320508076, -0.01],
        [3.4554413611, 6.005],
        [3.464101615138, 6.0],
        [2.950115648802, 4.418113853071],
        [3.123977165095, 2.7639320225],
        [3.955623928366, 1.323477574565],
        [5.301256657972, 0.34581816943],
        [6.928203230276, -0.0],
    ]
    assert _round(_pts(radius=4.0, mask_angle=135, inset=(1.0, 0.5))) == [
        [2.571067811865, -0.01],
        [-0.004142135624, -0.01],
        [-0.971537161879, 0.957395026255],
        [-0.257359312881, 1.671572875254],
        [1.040334082405, 0.804481869955],
        [2.571067811865, 0.5],
    ]
    assert _round(_pts(radius=3.0)) == [
        [3.0, -0.01],
        [-0.01, -0.01],
        [-0.01, 3.0],
        [-0.0, 3.0],
        [0.401923788647, 1.5],
        [1.5, 0.401923788647],
        [3.0, -0.0],
    ]
    assert _round(_pts(radius=4.0, mask_angle=60, inset=(1.0, 0.5), flat_top=True)) == [
        [8.37157890325, -0.01],
        [-0.017320508076, -0.01],
        [3.741229744349, 6.5],
        [4.907477288112, 6.5],
        [4.393491321776, 4.918113853071],
        [4.567352838069, 3.2639320225],
        [5.39899960134, 1.823477574565],
        [6.744632330946, 0.84581816943],
        [8.37157890325, 0.5],
    ]
    assert _round(_pts(radius=10.0, fn=64)) == [
        [10.0, -0.01],
        [-0.01, -0.01],
        [-0.01, 10.0],
        [-0.0, 10.0],
        [0.048152733278, 9.019828596704],
        [0.192147195968, 8.049096779839],
        [0.430596642678, 7.097153227455],
        [0.761204674887, 6.173165676349],
        [1.180787356516, 5.28603263174],
        [1.685303876975, 4.444297669804],
        [2.269895466373, 3.656067158364],
        [2.928932188135, 2.928932188135],
        [3.656067158364, 2.269895466373],
        [4.444297669804, 1.685303876975],
        [5.28603263174, 1.180787356516],
        [6.173165676349, 0.761204674887],
        [7.097153227455, 0.430596642678],
        [8.049096779839, 0.192147195968],
        [9.019828596704, 0.048152733278],
        [10.0, -0.0],
    ]


def test_the_parameter_that_was_a_bool_still_is_but_now_has_a_default() -> None:
    """`flat_top` grew a third state, and the two it had have to mean what they meant.

    Upstream's default is "true if quarter_round is set, false otherwise", so the port's `None`
    stands for *not said* rather than for False. An explicit False still wins over
    `quarter_round`, which is the case a caller reaching for one and not the other would hit.
    """
    assert _pts(radius=4.0, mask_angle=60) == _pts(radius=4.0, mask_angle=60, flat_top=False)
    plain = _pts(radius=4.0, mask_angle=60, quarter_round=True)
    assert plain == _pts(radius=4.0, mask_angle=60, quarter_round=True, flat_top=True)
    assert plain != _pts(radius=4.0, mask_angle=60, quarter_round=True, flat_top=False)


# ── four spellings of one circle ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("mask_angle", [30.0, 45.0, 60.0, 90.0, 120.0, 135.0, 150.0])
@pytest.mark.parametrize("radius", [2.0, 4.0, 7.5, 11.0])
def test_the_four_spellings_are_four_measures_of_one_arc(mask_angle: float, radius: float) -> None:
    """Same arc, four ways of saying how big it is, so all four paths have to be the same path.

    `joint` is the tangent distance along each face, `cut` the depth into the corner along the
    bisector, and `height` the reach up the second face -- which is ``radius * (1 + cos)`` and not
    the radius, except at a right angle where the cosine vanishes and the two coincide. That
    coincidence is the trap this parametrisation exists to get past (SPEC C-21).
    """
    rad_a = math.radians(mask_angle)
    want = _pts(radius=radius, mask_angle=mask_angle, fn=64)
    for name, spelling in (
        ("diameter", {"diameter": 2 * radius}),
        ("joint", {"joint": radius / math.tan(rad_a / 2)}),
        ("cut", {"cut": radius * (1.0 / math.sin(rad_a / 2) - 1.0)}),
        ("height", {"height": radius * (1.0 + math.cos(rad_a))}),
    ):
        got = _pts(mask_angle=mask_angle, fn=64, **spelling)
        assert len(got) == len(want), f"{name} gave a different number of vertices"
        worst = max(math.dist(p, q) for p, q in zip(want, got, strict=True))
        assert worst < 1e-12, f"{name} is not the same arc: {worst}"


def test_radius_and_joint_coincide_only_at_a_right_angle() -> None:
    """A vacuity check on the test above: at 90 degrees three of the four spellings agree.

    ``radius / tan(45) == radius`` and ``cut == radius * (sqrt(2) - 1)``, so a resolution that
    simply ignored `joint` and `height` would pass the right-angled case. Away from 90 they are
    different numbers for the same arc, and this says so.
    """
    for angle in (60.0, 120.0):
        rad_a = math.radians(angle)
        same = _pts(radius=5.0, mask_angle=angle, fn=64)
        assert _pts(joint=5.0, mask_angle=angle, fn=64) != same
        assert _pts(height=5.0, mask_angle=angle, fn=64) != same
        assert abs(5.0 / math.tan(rad_a / 2) - 5.0) > 1.0
    square = _pts(radius=5.0, fn=64)
    for spelling in ({"joint": 5.0}, {"height": 5.0}):
        same = _pts(fn=64, **spelling)
        assert max(math.dist(p, q) for p, q in zip(square, same, strict=True)) < 1e-12


@pytest.mark.parametrize(
    "spellings",
    [
        {"radius": 4.0, "joint": 4.0},
        {"radius": 4.0, "cut": 1.0},
        {"diameter": 8.0, "joint": 4.0},
        {"cut": 1.0, "joint": 4.0},
    ],
)
def test_two_spellings_of_the_circle_are_refused_naming_the_conflict(spellings: dict[str, float]) -> None:
    """Two measures of one circle cannot both be honoured, so the call fails naming both (E-2/E-4)."""
    with pytest.raises(Bosl2ValueError) as caught:
        _pts(**spellings)
    message = str(caught.value)
    for name in spellings:
        assert name in message or (name == "diameter" and "radius" in message), message
    assert "conflict" in message


def test_no_size_at_all_says_which_words_to_use() -> None:
    """Upstream fails this inside `arc()` with "Must specify r= or d= when corner= is given".

    Which names neither the callable the caller wrote nor four of the five words that would fix
    it. SPEC E-4 wants the message to name the fix.
    """
    with pytest.raises(Bosl2ValueError, match="give one of radius, diameter, height, cut or joint"):
        _pts()


# ── one relation, three ways round ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("mask_angle", [40.0, 60.0, 90.0, 120.0, 150.0])
@pytest.mark.parametrize("clip_angle", [20.0, 45.0, 70.0, 90.0])
def test_the_whole_resolution_is_one_relation(mask_angle: float, clip_angle: float) -> None:
    """``height = radius * (cos(mask_angle) + sin(clip_angle))``, from whichever two were given.

    This is the test the task turns on. Upstream resolves this in four branches and the relation
    is nowhere written down; if it were four separate rules then giving the radius and the clip
    angle, or the radius and the height, or the height and the clip angle, would not have to agree
    -- and no test of one branch would notice.
    """
    if not mask_angle - 90 < clip_angle <= 90:
        pytest.skip("that clip angle is off this edge's arc")
    radius = 7.0
    height = radius * (math.cos(math.radians(mask_angle)) + math.sin(math.radians(clip_angle)))
    if height <= 0:
        pytest.skip("that pair asks for a mask of no height")
    by_clip = _pts(radius=radius, mask_angle=mask_angle, clip_angle=clip_angle, excess=0.0, fn=128)
    by_height = _pts(radius=radius, mask_angle=mask_angle, height=height, excess=0.0, fn=128)
    assert len(by_clip) == len(by_height)
    assert max(math.dist(p, q) for p, q in zip(by_clip, by_height, strict=True)) < 1e-9
    # and the height it names is the height the mask actually stands
    assert max(p[1] for p in by_clip) == pytest.approx(height, abs=1e-9)


def test_the_third_side_of_the_relation_is_derived_not_demanded() -> None:
    """Giving the height and the clip angle derives the radius, which no other mask would allow.

    Every other 2-D mask treats two spellings of its size as a conflict, and the roundover does
    too for `radius`/`cut`/`joint`. `height` is the exception precisely because `clip_angle` is
    the third side: two of the three determine it, all three over-determine it.
    """
    radius, mask_angle, clip_angle = 7.0, 120.0, 70.0
    height = radius * (math.cos(math.radians(mask_angle)) + math.sin(math.radians(clip_angle)))
    from_two = _pts(height=height, mask_angle=mask_angle, clip_angle=clip_angle, excess=0.0, fn=128)
    from_radius = _pts(radius=radius, mask_angle=mask_angle, clip_angle=clip_angle, excess=0.0, fn=128)
    assert max(math.dist(p, q) for p, q in zip(from_two, from_radius, strict=True)) < 1e-9
    with pytest.raises(Bosl2ValueError, match="exactly one of radius, diameter, height, cut and joint"):
        _pts(radius=radius, height=height, mask_angle=mask_angle, clip_angle=clip_angle)
    with pytest.raises(Bosl2ValueError, match="exactly one of radius, diameter, height, cut and joint"):
        _pts(mask_angle=mask_angle, clip_angle=clip_angle)


def test_a_height_taller_than_the_whole_arc_is_refused_with_the_number() -> None:
    """``radius * (1 + cos(mask_angle))`` is the tallest the arc gets; above it there is no clip."""
    for mask_angle in (60.0, 90.0, 135.0):
        tall = 10.0 * (1.0 + math.cos(math.radians(mask_angle)))
        with pytest.raises(Bosl2ValueError, match="height must be at most"):
            _pts(radius=10.0, height=tall * 1.001, mask_angle=mask_angle)
        assert _pts(radius=10.0, height=tall * 0.999, mask_angle=mask_angle)


def test_asking_for_exactly_the_full_height_gives_exactly_the_unclipped_profile() -> None:
    """A boundary that `asin` gets wrong on its own, so it is snapped rather than computed.

    ``height == radius * (1 + cos(mask_angle))`` is the whole arc, and the derived clip angle
    should be 90. ``cos(90 degrees)`` is 6e-17 rather than 0, so `asin` lands a hair under 90, the
    profile picks up a cut of around 1e-16 and the vertex count changes -- a visible difference
    from an invisible one. Upstream rejects this boundary outright, for the same float reason.
    """
    for mask_angle in (60.0, 90.0, 135.0):
        tall = 10.0 * (1.0 + math.cos(math.radians(mask_angle)))
        assert _pts(radius=10.0, height=tall, mask_angle=mask_angle, fn=64) == _pts(
            radius=10.0, mask_angle=mask_angle, fn=64
        )


# ── height is the one that matches across edges ─────────────────────────────────────────────────


@pytest.mark.parametrize("mask_angle", [30.0, 45.0, 60.0, 90.0, 120.0, 150.0, 170.0])
def test_height_is_one_height_on_every_edge(mask_angle: float) -> None:
    """Which is the whole reason the spelling exists, and neither radius nor joint can do it.

    Upstream's note: *"it may appear that matching joint would also work, but it does not because
    the joint distances are measured in different directions"*. So this asserts the height is
    exact across the range, and that the radius it comes from is not.
    """
    tall = _pts(height=5.0, mask_angle=mask_angle, excess=0.0, fn=128)
    assert max(p[1] for p in tall) == pytest.approx(5.0, abs=1e-9)
    radius = 5.0 / (1.0 + math.cos(math.radians(mask_angle)))
    if abs(mask_angle - 90.0) > 1.0:
        assert abs(radius - 5.0) > 0.1, "a fixed height needs a different radius on each edge"


@pytest.mark.parametrize("mask_angle", [40.0, 60.0, 89.0, 90.0, 120.0, 150.0])
@pytest.mark.parametrize("flat_top", [True, False])
def test_the_top_of_the_mask_is_where_height_says_whatever_flat_top_does(mask_angle: float, flat_top: bool) -> None:
    """The reason the height correction exists, and the reason its condition is what it is.

    `height` is measured to the top of the mask, and *which point that is* depends on the other
    options. `flat_top` carries the far side back horizontally, and an obtuse edge throws the
    perpendicular offset downwards, so in both of those the arc's own top is the highest point.
    On an acute edge without `flat_top` the offset goes **up** instead, by
    ``inset.x * cos(mask_angle)``, and the arc has to start that much lower.

    Pinned as an equality rather than as "the two differ", because the profile moves either way
    when the correction is dropped and a difference test passes without it.
    """
    inset = (2.0, 1.0)
    path = _pts(height=6.0, mask_angle=mask_angle, inset=inset, flat_top=flat_top, excess=0.0, fn=64)
    assert max(p[1] for p in path) == pytest.approx(inset[1] + 6.0, abs=1e-9)
    acute_and_angled = mask_angle < 90.0 and not flat_top
    far, arc_top = path[2], path[_ARC]
    if acute_and_angled:
        assert far[1] > arc_top[1], "on an acute angled top the offset corner is the high point"
        assert far[1] - arc_top[1] == pytest.approx(inset[0] * math.cos(math.radians(mask_angle)), abs=1e-9)
    else:
        assert arc_top[1] >= far[1] - 1e-9, "otherwise the arc's own top is the high point"


def test_the_height_correction_is_not_the_teardrops() -> None:
    """Opposite sign and opposite condition, measured, so nobody unifies the two helpers.

    T170 built `_teardrop_dimensions`, which adds ``inset.x * cos(mask_angle)`` *when* `flat_top`.
    The roundover subtracts it when **not** `flat_top` and the edge is acute. The two profiles
    measure their height to different points, so sharing one helper would silently move one of
    them.
    """
    inset, height, mask_angle = (2.0, 1.0), 6.0, 50.0
    lift = inset[0] * math.cos(math.radians(mask_angle))
    kw = {"height": height, "mask_angle": mask_angle, "inset": inset, "excess": 0.0, "fn": 64}
    flat = _pts(flat_top=True, **kw)  # type: ignore[arg-type]
    angled = _pts(flat_top=False, **kw)  # type: ignore[arg-type]
    # Both profiles make their own two forms agree on where the top is -- and then agree on a
    # *different* top. The roundover lowers the angled arc to the squared-off one's height:
    assert max(p[1] for p in flat) == pytest.approx(inset[1] + height, abs=1e-9)
    assert max(p[1] for p in angled) == pytest.approx(inset[1] + height, abs=1e-9)
    assert abs(flat[_ARC][1] - angled[_ARC][1]) == pytest.approx(lift, abs=1e-9)
    # The teardrop lifts the squared-off arc to the angled one's instead, so its top stands
    # `inset.x * cos(mask_angle)` higher from the same arguments. One helper could not do both.
    for flat_top in (False, True):
        tear = Mask2D.tear(
            height=height, mask_angle=mask_angle, inset=inset, excess=0.0, fn=64, flat_top=flat_top
        ).to_list
        assert max(p[1] for p in tear) == pytest.approx(inset[1] + height + lift, abs=1e-9)


# ── clip_angle ──────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("mask_angle", [60.0, 90.0, 120.0, 135.0])
@pytest.mark.parametrize("clip_angle", [0.0, 10.0, 30.0, 45.0, 75.0])
@pytest.mark.parametrize("fn", [64, 256, 1024])
def test_clip_angle_is_the_circles_own_lean_from_vertical(mask_angle: float, clip_angle: float, fn: int) -> None:
    """The cut lands where the circle's tangent leans `clip_angle` from vertical. Exactly.

    Fitted from three points of the kept arc rather than from anything the implementation
    computed, so a resolution that got the clip height from some other relation would move it.
    """
    if not mask_angle - 90 < clip_angle <= 90:
        pytest.skip("that clip angle is off this edge's arc")
    path = _pts(radius=10.0, mask_angle=mask_angle, clip_angle=clip_angle, fn=fn)
    arc = path[_ARC:]
    kept = arc[:-1]
    if len(kept) < 3:
        pytest.skip("too few vertices survive the cut to fit a circle through")
    centre, radius = _circle(kept[0], kept[len(kept) // 2], kept[-1])
    assert radius == pytest.approx(10.0, rel=1e-6)
    # The cut point sits `clip_angle` round from the bottom of the circle, where the tangent has
    # turned that far off the vertical.
    turned = math.degrees(math.acos((centre[1] - arc[-1][1]) / radius))
    assert 90.0 - turned == pytest.approx(clip_angle, abs=1e-6)


def test_the_limit_holds_at_every_resolution_and_on_every_edge() -> None:
    """No segment of the kept profile leans further from vertical than was asked for.

    The point of the option: a bottom rounding a printer can manage. A limit that the default
    resolution exceeds is not a limit, so this sweeps the coarse resolutions too -- the default,
    and `fn=8`, where the whole arc is two or three segments.
    """
    over = []
    checked = 0
    for mask_angle, clip_angle, fn in itertools.product(
        (30.0, 45.0, 60.0, 90.0, 120.0, 135.0, 150.0),
        (-25.0, -10.0, 0.0, 10.0, 30.0, 45.0, 60.0, 75.0, 89.0, 90.0),
        (None, 8, 16, 32, 64, 256),
    ):
        if not mask_angle - 90 < clip_angle <= 90:
            continue
        kw: dict[str, object] = {"radius": 10.0, "mask_angle": mask_angle, "clip_angle": clip_angle}
        if fn is not None:
            kw["fn"] = fn
        leans = _leans(_pts(**kw))
        checked += 1
        if leans and max(leans) > clip_angle + 1e-9:
            over.append((mask_angle, clip_angle, fn, max(leans)))
    assert checked == 294, "the sweep itself changed shape"
    assert not over, f"segments leaning past the limit: {over}"


def test_upstreams_chord_overshoots_the_limit_it_was_given() -> None:
    """The deliberate deviation, computed both ways rather than claimed.

    Upstream cuts the arc where the **chord** between the two vertices either side of the cut
    height crosses it. A chord of this arc runs outside the circle, so its crossing sits further
    out than the circle's own point and the last segment leaves steeper than `clip_angle` asked
    for. This port solves the cut on the circle. Both rules are worked out here on the same
    unclipped arc, so the test fails if either the overshoot or the fix stops being real.
    """
    worst = 0.0
    for mask_angle, clip_angle, fn in (
        (90.0, 30.0, 64),
        (90.0, 30.0, 256),
        (120.0, 45.0, 32),
        (60.0, 10.0, 32),
    ):
        radius = 10.0
        whole = _pts(radius=radius, mask_angle=mask_angle, fn=fn)[_ARC:]
        line = radius * (1.0 - math.sin(math.radians(clip_angle)))
        below = next(i for i, point in enumerate(whole) if point[1] < line)
        before, after = whole[below - 1], whole[below]
        along = (line - before[1]) / (after[1] - before[1])
        theirs = _lean(before, [before[0] + along * (after[0] - before[0]), line])
        assert theirs > clip_angle, f"upstream's chord was within the limit at {mask_angle}/{fn}"
        worst = max(worst, theirs - clip_angle)
        ours = max(_leans(_pts(radius=radius, mask_angle=mask_angle, clip_angle=clip_angle, fn=fn)))
        assert ours < clip_angle
    assert worst > 2.0, "the overshoot used to reach three degrees; it should still be worth fixing"


def test_the_clipped_profile_closes_vertically_onto_the_face() -> None:
    """What is left after the cut goes straight down, which is what caps the overhang.

    The cut edge and the skirt point under it share an x, so the last side of the outline is
    vertical -- nothing shallower than `clip_angle` is left anywhere on the profile.
    """
    for mask_angle, clip_angle in ((90.0, 45.0), (60.0, 0.0), (135.0, 60.0)):
        path = _pts(radius=10.0, mask_angle=mask_angle, clip_angle=clip_angle, inset=1.0, fn=64)
        assert path[-1][0] == pytest.approx(path[0][0], abs=1e-12)
        assert path[-1][1] == pytest.approx(1.0, abs=1e-9), "and it lands on the inset face"


def test_the_cut_slides_the_whole_rounding_down_the_second_face() -> None:
    """Clipping does not just shorten the arc; the rest of the mask follows it down.

    The kept arc, and `_mask_skirt`'s far point with it, move by
    ``radius * (1 - sin(clip_angle))`` down and that much over the second face's slope, so the cut
    edge ends up on the face rather than floating above it. Measured against the unclipped
    profile's own top.
    """
    radius, mask_angle, clip_angle = 10.0, 120.0, 45.0
    rad_a = math.radians(mask_angle)
    drop = radius * (1.0 - math.sin(math.radians(clip_angle)))
    whole = _pts(radius=radius, mask_angle=mask_angle, excess=0.0, fn=256)
    clipped = _pts(radius=radius, mask_angle=mask_angle, clip_angle=clip_angle, excess=0.0, fn=256)
    assert whole[_ARC][1] - clipped[_ARC][1] == pytest.approx(drop, abs=1e-9)
    assert whole[_ARC][0] - clipped[_ARC][0] == pytest.approx(drop / math.tan(rad_a), abs=1e-9)


@pytest.mark.parametrize(
    ("mask_angle", "clip_angle"),
    [(90.0, 0.0), (90.0, -1.0), (120.0, 30.0), (120.0, 25.0), (60.0, -30.0), (90.0, 90.1), (90.0, 95.0)],
)
def test_clip_angle_is_bounded_by_the_edge_it_cuts(mask_angle: float, clip_angle: float) -> None:
    """``mask_angle - 90 < clip_angle <= 90``, which is the teardrop's bound one profile over.

    The floor is negative on an acute edge, where the arc leans back over the corner before it
    turns, so zero and negative clip angles are ordinary there and only obtuse edges feel the
    limit. 90 is the whole arc, which is why the top of the range is closed here and open on the
    teardrop -- a teardrop has to cut somewhere.
    """
    with pytest.raises(Bosl2ValueError, match="clip_angle must be above"):
        _pts(radius=10.0, mask_angle=mask_angle, clip_angle=clip_angle)


def test_an_acute_edge_takes_a_zero_or_even_negative_clip_angle() -> None:
    """And the result is a real profile, not an empty one -- the other half of the bound."""
    for clip_angle in (0.0, -10.0, -25.0):
        path = _pts(radius=10.0, mask_angle=60.0, clip_angle=clip_angle, fn=128)
        assert _area(path) > 0.01
        assert max(_leans(path)) <= clip_angle + 1e-9


def test_a_clip_angle_of_ninety_is_the_unclipped_arc() -> None:
    """The documented default, which has to be a no-op rather than a cut of length zero."""
    for mask_angle in (60.0, 90.0, 135.0):
        assert _pts(radius=10.0, mask_angle=mask_angle, clip_angle=90.0, fn=64) == _pts(
            radius=10.0, mask_angle=mask_angle, fn=64
        )


# ── quarter_round ───────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("mask_angle", [30.0, 50.0, 90.0, 120.0, 150.0])
@pytest.mark.parametrize("radius", [3.0, 5.0, 11.0])
def test_quarter_round_is_one_radius_tall_whatever_the_edge(mask_angle: float, radius: float) -> None:
    """The option's whole claim: an angle-independent height, with no height calculation.

    Exact, not approximate -- the arc is a quarter circle resting on the face it cuts, so its top
    is one radius above it however the two faces meet.
    """
    path = _pts(radius=radius, mask_angle=mask_angle, quarter_round=True, excess=0.0, fn=128)
    assert max(p[1] for p in path) == pytest.approx(radius, abs=1e-9)
    inset = _pts(radius=radius, mask_angle=mask_angle, quarter_round=True, inset=1.5, excess=0.0, fn=128)
    assert max(p[1] for p in inset) == pytest.approx(1.5 + radius, abs=1e-9)


@pytest.mark.parametrize("mask_angle", [30.0, 50.0, 90.0, 120.0, 150.0])
def test_quarter_rounds_arc_really_is_a_quarter_circle(mask_angle: float) -> None:
    """A quarter and not some other fraction, on every edge, which the height alone would not show.

    An arc of the right radius with the wrong sweep could still stand one radius tall. So this
    measures the sweep: the arc starts where the circle's tangent is vertical and ends where it is
    horizontal, which is 90 degrees of turn and no more.
    """
    radius = 7.0
    arc = _pts(radius=radius, mask_angle=mask_angle, quarter_round=True, fn=128)[_ARC:]
    centre, fitted = _circle(arc[0], arc[len(arc) // 2], arc[-1])
    assert fitted == pytest.approx(radius, rel=1e-9)
    assert centre[1] - arc[-1][1] == pytest.approx(radius, abs=1e-9), "it lands on the face below the centre"
    assert centre[0] - arc[0][0] == pytest.approx(radius, abs=1e-9), "and starts one radius to its left"
    assert max(_leans(arc)) < 90.0
    assert _lean(arc[0], arc[1]) > 0.0, "a quarter round never leans back over the corner"


@pytest.mark.parametrize("mask_angle", [95.0, 100.0, 120.0, 150.0, 175.0])
@pytest.mark.parametrize("radius", [3.0, 5.0, 11.0])
def test_the_obtuse_quarter_round_clears_the_face_it_would_otherwise_touch(mask_angle: float, radius: float) -> None:
    """Why the obtuse case is shifted, and by how much.

    Placed from the vertex, a quarter circle's top point lands exactly *on* an obtuse second face,
    touching it from the inside and leaving the mask a neck of no width. Upstream pushes the
    circle to where the face is tangent to it from outside -- ``radius / sin(mask_angle) -
    radius`` -- and then a twentieth of the radius further, so the face clears the circle by
    ``radius / 20 * sin(mask_angle)`` instead of grazing it.
    """
    arc = _pts(radius=radius, mask_angle=mask_angle, quarter_round=True, fn=128)[_ARC:]
    centre = (arc[-1][0], arc[-1][1] + radius)
    rad_a = math.radians(mask_angle)
    # The second face runs from the origin at mask_angle; with no inset the vertex is the origin.
    reach = abs(centre[0] * math.sin(rad_a) - centre[1] * math.cos(rad_a))
    assert reach - radius == pytest.approx(radius / 20.0 * math.sin(rad_a), abs=1e-9)


@pytest.mark.parametrize("mask_angle", [30.0, 60.0, 89.0])
def test_an_acute_quarter_round_is_not_shifted_because_it_does_not_need_to_be(mask_angle: float) -> None:
    """The other half of the condition: on an acute edge the face cuts through the circle anyway.

    So the centre sits ``radius * sin(mask_angle)`` from the face -- inside it -- and there is no
    tangency to break. A shift applied here would move the mask for no reason.
    """
    radius = 5.0
    arc = _pts(radius=radius, mask_angle=mask_angle, quarter_round=True, fn=128)[_ARC:]
    centre = (arc[-1][0], arc[-1][1] + radius)
    rad_a = math.radians(mask_angle)
    reach = abs(centre[0] * math.sin(rad_a) - centre[1] * math.cos(rad_a))
    assert reach == pytest.approx(radius * math.sin(rad_a), abs=1e-9)
    assert reach < radius


@pytest.mark.parametrize("mask_angle", [30.0, 60.0, 90.0, 120.0, 150.0])
def test_quarter_rounds_resolution_follows_its_own_sweep(mask_angle: float) -> None:
    """A quarter circle always turns 90 degrees, so it always gets a quarter of the fragments.

    Nothing about the *shape* depends on this, which is why it needs its own test: the corner the
    arc fills is right-angled either way, so a sweep taken from `mask_angle` would still draw a
    quarter circle -- with a twelfth of a circle's fragments on a 150-degree edge and five
    twelfths on a 30-degree one. A negative control that swapped the sweep for ``180 -
    mask_angle`` passed every other test in this file.
    """
    assert len(_pts(radius=7.0, mask_angle=mask_angle, quarter_round=True, fn=64)[_ARC:]) == 17
    tangent = _pts(radius=7.0, mask_angle=mask_angle, fn=64)[_ARC:]
    assert len(tangent) == max(1, int(64 * (180.0 - mask_angle) / 360.0)) + 1


def test_quarter_round_turns_flat_top_on_by_itself() -> None:
    """Upstream's default for `flat_top` is "true if quarter_round is set", and it matters here.

    With an inset and an angled top the quarter round's far corner lifts off the face it is meant
    to meet, which is why upstream pairs the two. The default is the pairing; it is not the only
    way to call it.
    """
    square = _pts(radius=5.0, mask_angle=50.0, quarter_round=True, inset=1.5, fn=64)
    assert square == _pts(radius=5.0, mask_angle=50.0, quarter_round=True, inset=1.5, flat_top=True, fn=64)
    angled = _pts(radius=5.0, mask_angle=50.0, quarter_round=True, inset=1.5, flat_top=False, fn=64)
    assert angled != square
    assert max(p[1] for p in angled) > max(p[1] for p in square)


def test_quarter_round_refuses_the_spellings_that_do_not_measure_it() -> None:
    """`cut` and `joint` do not describe a quarter circle, and `height` is already fixed at the radius.

    Upstream refuses the first and allows the second, where it then resolves `height` through the
    *tangent* arc's relation. Measured under OpenSCAD against the pinned tree, that gives a mask
    9.07 units tall when 2 was asked for on a 135-degree edge, and on a 50-degree edge it fails
    inside `line_intersection` with an internal assertion. Neither is behaviour to replicate, so
    the combination is refused here and the message says which option to drop (SPEC E-4, B-9).
    """
    for spelling in ({"joint": 10.0}, {"cut": 3.0}):
        with pytest.raises(Bosl2ValueError, match="quarter_round needs radius or diameter"):
            _pts(quarter_round=True, **spelling)
    for mask_angle in (50.0, 90.0, 135.0):
        with pytest.raises(Bosl2ValueError, match="quarter_round already makes the mask one radius tall"):
            _pts(radius=10.0, height=2.0, mask_angle=mask_angle, quarter_round=True)
    # clip_angle, by contrast, is a cut of the quarter circle and works on it
    assert _pts(radius=10.0, mask_angle=50.0, quarter_round=True, clip_angle=30.0, fn=64)


def test_quarter_rounds_clip_angle_is_measured_off_its_own_arc() -> None:
    """Its floor is 0, not ``mask_angle - 90``, because the arc it cuts is always a full quarter.

    An obtuse edge's tangent rounding starts out already leaning, so its clip angle cannot go
    below ``mask_angle - 90``; a quarter round on the same edge starts vertical, so it can be cut
    anywhere down to 0. Upstream's bound says so and the two are tested against each other here.
    """
    with pytest.raises(Bosl2ValueError, match="clip_angle must be above 30.0"):
        _pts(radius=10.0, mask_angle=120.0, clip_angle=10.0)
    assert _pts(radius=10.0, mask_angle=120.0, quarter_round=True, clip_angle=10.0, fn=64)
    with pytest.raises(Bosl2ValueError, match="clip_angle must be above 0.0"):
        _pts(radius=10.0, mask_angle=120.0, quarter_round=True, clip_angle=-1.0)


# ── the shape as a whole ────────────────────────────────────────────────────────────────────────


def test_the_inset_cannot_push_the_mask_behind_the_corner() -> None:
    """Upstream's own assert, which an obtuse edge reaches with a modest second inset.

    ``inset.y / tan(mask_angle)`` is negative above 90 degrees, so the whole corner slides left;
    far enough and the mask would start behind the corner it is cutting and remove material on
    the wrong side of it.
    """
    for quarter_round in (False, True):
        with pytest.raises(Bosl2ValueError, match="is too large for a rounding"):
            _pts(radius=4.0, mask_angle=150.0, inset=(1.0, 2.0), quarter_round=quarter_round)
    assert _pts(radius=4.0, mask_angle=150.0, inset=(1.0, 0.5), quarter_round=False, fn=64)


def test_excess_must_be_non_negative() -> None:
    """A negative skirt would pull the mask back inside the faces and leave a film (E-4)."""
    with pytest.raises(Bosl2ValueError, match="excess must be non-negative"):
        _pts(radius=4.0, excess=-1.0)
    assert _pts(radius=4.0, excess=0.0, fn=64)


def test_the_profile_is_a_simple_polygon_wherever_upstreams_is() -> None:
    """324 combinations of the six arguments, and the four that fold are upstream's four.

    A self-intersecting outline has no interior to subtract, so this is the one property worth
    sweeping. The folds are all one case -- a 150-degree edge with a large asymmetric inset and an
    angled top, where the far corner dips below the face -- and **upstream folds on exactly those
    and no others**, checked under OpenSCAD against the pinned tree. Replicated rather than
    guarded: a guard would be a deviation from BOSL2 and belongs to a task that chooses it.
    """
    folds = set()
    checked = 0
    for mask_angle, inset, flat_top, quarter_round, clip_angle in itertools.product(
        (30.0, 60.0, 90.0, 120.0, 150.0),
        (0.0, 1.0, (2.0, 1.0), (1.0, 2.0)),
        (None, True, False),
        (False, True),
        (None, 45.0, 80.0),
    ):
        if clip_angle is not None and not mask_angle - 90 < clip_angle <= 90:
            continue
        kw: dict[str, object] = {
            "radius": 4.0,
            "mask_angle": mask_angle,
            "inset": inset,
            "quarter_round": quarter_round,
            "fn": 64,
        }
        if flat_top is not None:
            kw["flat_top"] = flat_top
        if clip_angle is not None:
            kw["clip_angle"] = clip_angle
        try:
            path = _pts(**kw)
        except Bosl2ValueError:
            continue  # the inset-behind-the-corner refusal above, which upstream makes too
        checked += 1
        if not _simple(path):
            folds.add((mask_angle, inset, bool(flat_top), quarter_round))
    assert checked == 324, "the sweep itself changed shape"
    assert folds == {(150.0, (2.0, 1.0), False, False)}, folds


def test_the_roundovers_row_closed_in_the_argument_scan() -> None:
    """Six gaps, the largest row left in `masks.scad` after T170, down to none.

    `h` and `height` are one feature reached two ways -- the port spells it out and `EXPANSIONS`
    carries the abbreviation -- so building `height` closes both rows at once.

    The two file-wide figures belong to whichever task last moved them, not to this one: T171 took
    `masks.scad` from 24 to 18 and the triaged total from 112 to 106, and T172 took the cove's four
    to leave 14 and 102. What is T171's own is the row above -- `mask2d_roundover` reaching zero.
    """
    from docs._argcovgen import TRIAGED, residue

    found = residue()
    assert "masks.scad:mask2d_roundover" not in found, "all six are reachable now"
    masks = sum(len(v) for k, v in found.items() if k.split(":")[0] == "masks.scad")
    assert masks == 14, "24 before T171, 18 after it, 14 once T172 closed the cove's four"
    assert sum(len(v) for k, v in found.items() if k.split(":")[0] in TRIAGED) == 102
