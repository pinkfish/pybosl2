# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""T172: the cove that could not keep its height (SPEC B2-1, C-21, B-3).

`mask2d_cove` was the last `mask2d_*` row in the argument scan, at four: `bulge`,
`quarter_round`, and the `h`/`height` spelling of its size. **All four exist for one problem.**
Coves cut along the edges of one face only mate if they are all the same height, and a plain
scoop's height is ``radius * sin(mask_angle)`` -- so on a prismoid's top, where every edge meets
at its own angle, one radius gives a different height on every edge. `height` says what the
height is and lets the radius follow; `flat_top`, `quarter_round` and `bulge` are three different
answers to what is left over, which is that a vertex-centred arc on an **obtuse** edge reaches
its greatest height in the *middle* of the scoop rather than at the end, so a cove of the right
height still will not meet its neighbour.

One relation underpins the first of them, and it is nowhere written down upstream::

    height = radius * sin(mask_angle)        a plain scoop, which crests at its own end
    height = radius                          the flat-topped and quarter-round forms, and any
                                             vertex-centred scoop on an obtuse edge, which crest
                                             where the arc passes through the vertical

Both come out the same way round: **the finished mask's highest point is ``inset.y + height``**,
whatever the angle and whichever form is used -- the same guarantee T171 established for
`Mask2D.roundover`, reached through a different construction. The acute inset correction is the
roundover's too, with the same sign and the same condition, and the opposite of the teardrop's.

`flat_top` was already declared here, and on an obtuse edge it did the one thing it exists to
prevent: it turned the skirt horizontal but left the scoop alone, so the "flat top" sat at
``radius * sin(mask_angle)`` while the profile's own crest stood at ``radius`` -- 29% higher on a
135-degree edge and 83% higher on a 170-degree one. A mask whose highest point is in the middle
of its arc is exactly what `flat_top` is for (SPEC B-3: a declared option that quietly does
something else). Upstream replaces the scoop with the 90-degree arc from the top of the circle
and runs a straight segment out to the corner; this does too now, and those two profiles are the
only outputs this port already shipped that moved -- of fifteen captured from the pre-T172 tree,
the other thirteen are identical and ten of them are pinned below.

Measured against real BOSL2 v2.0.791 under OpenSCAD over 37 parameter sets: every case whose
vertex count matches agrees to 5.9e-05, the floor of `echo`'s six significant figures, and every
mismatch is the one systematic difference T171 recorded -- this port takes the floor of an arc's
fragment share where BOSL2's `segs()` takes the ceiling, so each profile has one vertex fewer.
Five of those were taken to ``$fn=2048`` and converge to 1e-05.
"""

from __future__ import annotations

import math

import pytest

from pybosl2 import Mask2D
from pybosl2.exceptions import Bosl2ValueError

#: Where the arc starts in the returned path: the point below the first face, then the two skirt
#: points, then the scoop itself.
_ARC = 3

#: The angles the sweeps below run over: four acute, the right angle, four obtuse.
_ANGLES = (15.0, 30.0, 55.0, 75.0, 90.0, 110.0, 135.0, 150.0, 175.0)


def _pts(**kw: object) -> list[list[float]]:
    """Return a cove profile in its own frame, with no excess unless asked for."""
    kw.setdefault("excess", 0.0)
    kw.setdefault("anchor", (0.0, 0.0))
    return Mask2D.cove(**kw).to_list  # type: ignore[arg-type]


def _round(path: list[list[float]], places: int = 12) -> list[list[float]]:
    """Return *path* rounded, because a pinned vertex is only as exact as how it was captured."""
    return [[round(x, places), round(y, places)] for x, y in path]


def _vertex(inset: tuple[float, float], mask_angle: float) -> tuple[float, float]:
    """Return the corner the scoop is cut from, which an inset moves out of the material."""
    rad = math.radians(mask_angle)
    return (inset[0] / math.sin(rad) + inset[1] / math.tan(rad), inset[1])


def _circle(p: list[float], q: list[float], r: list[float]) -> tuple[tuple[float, float], float]:
    """Return the centre and radius of the circle through three points."""
    det = 2 * (p[0] * (q[1] - r[1]) + q[0] * (r[1] - p[1]) + r[0] * (p[1] - q[1]))
    sq = [v[0] * v[0] + v[1] * v[1] for v in (p, q, r)]
    cx = (sq[0] * (q[1] - r[1]) + sq[1] * (r[1] - p[1]) + sq[2] * (p[1] - q[1])) / det
    cy = (sq[0] * (r[0] - q[0]) + sq[1] * (p[0] - r[0]) + sq[2] * (q[0] - p[0])) / det
    return (cx, cy), math.hypot(p[0] - cx, p[1] - cy)


def _area(path: list[list[float]]) -> float:
    """Return the enclosed area, by the shoelace formula."""
    n = len(path)
    return abs(sum(path[i][0] * path[(i + 1) % n][1] - path[(i + 1) % n][0] * path[i][1] for i in range(n))) / 2.0


def _crosses(a: list[float], b: list[float], c: list[float], d: list[float]) -> bool:
    """Whether segment a-b properly crosses segment c-d."""

    def side(p: list[float], q: list[float], x: list[float]) -> float:
        return (q[0] - p[0]) * (x[1] - p[1]) - (q[1] - p[1]) * (x[0] - p[0])

    return ((side(c, d, a) > 0) != (side(c, d, b) > 0)) and ((side(a, b, c) > 0) != (side(a, b, d) > 0))


def _simple(path: list[list[float]]) -> bool:
    """Whether the closed outline crosses itself anywhere."""
    n = len(path)
    for i in range(n):
        for j in range(i + 1, n):
            if (j + 1) % n == i or (i + 1) % n == j:
                continue
            if _crosses(path[i], path[(i + 1) % n], path[j], path[(j + 1) % n]):
                return False
    return True


# ── nothing that already worked moved ───────────────────────────────────────────────────────────

#: Profiles this port shipped before T172, pinned to twelve decimal places as they came out then.
_SHIPPED: tuple[tuple[dict[str, object], list[list[float]]], ...] = (
    (
        {"radius": 4.0},
        [
            [4.0, -0.01],
            [-0.01, -0.01],
            [-0.01, 4.0],
            [0.0, 4.0],
            [1.53073372946, 3.695518130045],
            [2.828427124746, 2.828427124746],
            [3.695518130045, 1.53073372946],
            [4.0, 0.0],
        ],
    ),
    (
        {"radius": 5.0},
        [
            [5.0, -0.01],
            [-0.01, -0.01],
            [-0.01, 5.0],
            [0.0, 5.0],
            [1.913417161825, 4.619397662556],
            [3.535533905933, 3.535533905933],
            [4.619397662556, 1.913417161825],
            [5.0, 0.0],
        ],
    ),
    (
        {"radius": 4.0, "mask_angle": 60.0},
        [
            [4.0, -0.01],
            [-0.017320508076, -0.01],
            [1.991339745962, 3.469101615138],
            [2.0, 3.464101615138],
            [3.464101615138, 2.0],
            [4.0, 0.0],
        ],
    ),
    (
        {"radius": 4.0, "mask_angle": 120.0},
        [
            [4.0, -0.01],
            [-0.005773502692, -0.01],
            [-2.008660254038, 3.459101615138],
            [-2.0, 3.464101615138],
            [-0.418113853071, 3.978087581473],
            [1.2360679775, 3.804226065181],
            [2.676522425435, 2.97257930191],
            [3.65418183057, 1.626946572303],
            [4.0, 0.0],
        ],
    ),
    (
        {"radius": 4.0, "mask_angle": 135.0, "inset": (2.0, 1.0)},
        [
            [5.828427124746, -0.01],
            [-0.004142135624, -0.01],
            [-2.421284630185, 2.407142494561],
            [-1.0, 3.828427124746],
            [0.297693395286, 4.695518130045],
            [1.828427124746, 5.0],
            [3.359160854207, 4.695518130045],
            [4.656854249492, 3.828427124746],
            [5.523945254791, 2.53073372946],
            [5.828427124746, 1.0],
        ],
    ),
    (
        {"radius": 4.0, "mask_angle": 60.0, "inset": (2.0, 1.0)},
        [
            [6.886751345948, -0.01],
            [-0.017320508076, -0.01],
            [3.146040284341, 5.469101615138],
            [4.886751345948, 4.464101615138],
            [6.350852961086, 3.0],
            [6.886751345948, 1.0],
        ],
    ),
    (
        {"radius": 5.0, "flat_top": True},
        [
            [5.0, -0.01],
            [-0.01, -0.01],
            [-0.01, 5.0],
            [0.0, 5.0],
            [1.913417161825, 4.619397662556],
            [3.535533905933, 3.535533905933],
            [4.619397662556, 1.913417161825],
            [5.0, 0.0],
        ],
    ),
    (
        {"radius": 4.0, "mask_angle": 60.0, "flat_top": True},
        [
            [4.0, -0.01],
            [-0.017320508076, -0.01],
            [1.988452994616, 3.464101615138],
            [2.0, 3.464101615138],
            [3.464101615138, 2.0],
            [4.0, 0.0],
        ],
    ),
    (
        {"radius": 6.0, "mask_angle": 75.0, "excess": 2.0, "inset": 3.0},
        [
            [9.909676118524, -2.0],
            [-2.606450745682, -2.0],
            [0.632961257693, 10.089650183247],
            [5.462590389139, 8.795554957734],
            [7.243097516641, 7.988817673815],
            [8.669796160271, 6.652568574052],
            [9.591256895494, 4.928636791819],
            [9.909676118524, 3.0],
        ],
    ),
    (
        {"radius": 4.0, "mask_angle": 90.0, "fn": 16},
        [
            [4.0, -0.01],
            [-0.01, -0.01],
            [-0.01, 4.0],
            [0.0, 4.0],
            [1.53073372946, 3.695518130045],
            [2.828427124746, 2.828427124746],
            [3.695518130045, 1.53073372946],
            [4.0, 0.0],
        ],
    ),
)


@pytest.mark.parametrize(("kwargs", "want"), _SHIPPED)
def test_the_shipped_profiles_are_unchanged_to_the_last_digit(
    kwargs: dict[str, object], want: list[list[float]]
) -> None:
    """Four arguments were added and, outside the obtuse flat top, no vertex moved.

    The new size resolution has to come out where the old code's radius did, the new corner
    selection has to fall through to the plain scoop unless a flat-topped form was asked for, and
    `bulge` and `quarter_round` default off. Ten profiles across the angles, insets, excesses and
    resolutions this port already built, captured from the pre-T172 tree with `git stash` and
    pinned at twelve decimal places.
    """
    assert _round(Mask2D.cove(**kwargs).to_list) == want  # type: ignore[arg-type]


def test_the_only_profiles_that_changed_are_the_ones_flat_top_got_wrong() -> None:
    """Two of the twelve captured profiles moved, and both are obtuse flat tops (SPEC B-3).

    The pre-T172 shape is transcribed here rather than described: a 135-degree edge gave a
    profile whose "flat top" ran at ``radius * sin(135) = 2.828`` while its own arc crested at
    ``radius = 4``. The flat section was 29% below the top of the mask it was flattening.
    """
    old_left_corner = [-2.828427124746, 2.828427124746]
    got = _round(Mask2D.cove(radius=4.0, mask_angle=135.0, flat_top=True, fn=64).to_list)
    assert old_left_corner not in got, "the old construction's corner is gone"
    crest = max(y for _, y in got)
    assert crest == pytest.approx(4.0, abs=1e-12)
    # The flat run now sits *at* the crest rather than 1.17 below it.
    assert got[2][1] == pytest.approx(crest, abs=1e-12)
    assert got[3][1] == pytest.approx(crest, abs=1e-12)
    assert got[2][0] < got[3][0], "and it runs left from the top of the circle"


# ── height: one relation, two forms, one guarantee ──────────────────────────────────────────────


@pytest.mark.parametrize("mask_angle", _ANGLES)
@pytest.mark.parametrize("inset", [(0.0, 0.0), (2.0, 1.0), (0.0, 1.5), (1.0, 0.0)])
@pytest.mark.parametrize("flat_top", [False, True])
def test_the_top_of_the_mask_is_where_height_says(
    mask_angle: float, inset: tuple[float, float], flat_top: bool
) -> None:
    """``height`` means the same thing in every branch: the mask's top is ``inset.y + height``.

    This is the whole purpose of the argument -- coves on edges of different angles only mate if
    their heights agree -- and it is the claim upstream's four-way `let` never states. Nothing
    here is told the radius; the top is measured off the returned profile.

    Where the crest *is* differs, so this is measured in two ways. Everywhere the scoop crests at
    its own end, the top is a vertex and lands on the figure exactly. On an obtuse edge without a
    flat top the arc sweeps through the vertical and crests between two vertices, so the figure
    the curve reaches is read off the circle fitted to the returned points -- and the polygon's
    own maximum undercuts it by one fragment's sagitta, which is also checked, since a test that
    accepted any undercut would accept a mask of the wrong height.

    The excess is zero, because the excess deliberately runs *past* the faces: without a flat top
    it leaves the corner perpendicular to the second face, which on an acute edge rises, so a
    profile with excess is taller than `height` by ``excess * cos(mask_angle)`` by design.
    """
    height, fn = 4.0, 256
    rad = math.radians(mask_angle)
    lift = 0.0 if flat_top or mask_angle >= 90 else inset[0] * math.cos(rad)
    if height - lift <= 0:
        pytest.skip("the inset leaves no height to give; refused, and tested as such below")
    radius = (height - lift) if mask_angle > 90 else (height - lift) / math.sin(rad)
    if _vertex(inset, mask_angle)[0] + radius < 0:
        pytest.skip("the inset is too large for the scoop at this angle; refused, and tested below")
    path = _pts(height=height, mask_angle=mask_angle, inset=inset, flat_top=flat_top, fn=fn)
    highest = max(y for _, y in path)
    if mask_angle > 90 and not flat_top:
        scoop = path[_ARC:]
        centre, fitted = _circle(scoop[0], scoop[len(scoop) // 2], scoop[-1])
        assert centre[1] + fitted == pytest.approx(inset[1] + height, abs=1e-9)
        fragment = math.radians(mask_angle) / (len(scoop) - 1)
        assert highest == pytest.approx(inset[1] + height, abs=fitted * (1 - math.cos(fragment / 2)) + 1e-12)
    else:
        assert highest == pytest.approx(inset[1] + height, abs=1e-9)


@pytest.mark.parametrize("mask_angle", _ANGLES)
def test_the_quarter_round_keeps_that_promise_too(mask_angle: float) -> None:
    """And so does `quarter_round`, which is the form whose height is the radius at every angle."""
    assert max(y for _, y in _pts(height=4.0, mask_angle=mask_angle, quarter_round=True, fn=256)) == pytest.approx(
        4.0, abs=1e-9
    )
    assert max(y for _, y in _pts(radius=4.0, mask_angle=mask_angle, quarter_round=True, fn=256)) == pytest.approx(
        4.0, abs=1e-9
    )


@pytest.mark.parametrize("mask_angle", _ANGLES)
@pytest.mark.parametrize("flat_top", [False, True])
def test_height_and_radius_are_two_measures_of_one_scoop(mask_angle: float, flat_top: bool) -> None:
    """Asking by height gives the profile that radius would have, through the relation itself.

    ``radius = height`` where the scoop crests in the vertical -- the flat-topped forms, and any
    vertex-centred arc on an obtuse edge -- and ``radius = height / sin(mask_angle)`` otherwise.
    Both are checked by building the profile the other way round and comparing vertex for vertex,
    so a sign error in either branch has nowhere to hide.
    """
    radius = 6.0
    rad = math.radians(mask_angle)
    # Which branch applies turns on the angle alone: past 90 degrees a vertex-centred arc sweeps
    # through the vertical and so crests at the radius, flat top or not.
    height = radius if mask_angle > 90 else radius * math.sin(rad)
    by_height = _pts(height=height, mask_angle=mask_angle, flat_top=flat_top, fn=128)
    by_radius = _pts(radius=radius, mask_angle=mask_angle, flat_top=flat_top, fn=128)
    assert len(by_height) == len(by_radius)
    assert max(math.dist(a, b) for a, b in zip(by_height, by_radius, strict=False)) < 1e-9


@pytest.mark.parametrize("mask_angle", [15.0, 30.0, 55.0, 75.0, 89.0])
def test_the_acute_height_correction_is_the_roundovers_and_not_the_teardrops(mask_angle: float) -> None:
    """The same sign and the same condition as T171's, and the opposite of T170's.

    Without a flat top the skirt leaves the far corner perpendicular to the second face, which on
    an **acute** edge rises; so for the finished mask to be `height` tall the arc has to start
    ``inset.x * cos(mask_angle)`` lower. A cove and a roundover both lower their arc to match
    their squared-off form, and both land at ``inset.y + height``. A teardrop does the opposite:
    it *lifts* its squared-off arc to match its angled one, so its top is ``inset.x *
    cos(mask_angle)`` higher. Opposite sign and opposite condition -- which is why this is
    measured on all three rather than assumed from one.
    """
    inset, height = (2.0, 1.0), 5.0
    shared: dict[str, object] = {
        "height": height,
        "mask_angle": mask_angle,
        "inset": inset,
        "excess": 0.0,
        "anchor": (0.0, 0.0),
        "fn": 256,
    }
    lift = inset[0] * math.cos(math.radians(mask_angle))
    assert max(y for _, y in Mask2D.cove(**shared).to_list) == pytest.approx(inset[1] + height, abs=1e-9)
    assert max(y for _, y in Mask2D.roundover(**shared).to_list) == pytest.approx(inset[1] + height, abs=1e-9)
    assert max(y for _, y in Mask2D.tear(**shared).to_list) == pytest.approx(inset[1] + height + lift, abs=1e-9)
    assert lift > 1e-3, "the three would agree if the correction were zero, which proves nothing"


@pytest.mark.parametrize("mask_angle", [110.0, 135.0, 150.0, 175.0])
def test_a_plain_obtuse_cove_reaches_its_height_in_the_middle_which_is_why_the_other_three_exist(
    mask_angle: float,
) -> None:
    """The problem `flat_top`, `quarter_round` and `bulge` each solve, stated as a measurement.

    A vertex-centred arc on an obtuse edge sweeps through the vertical, so its highest point is
    an interior vertex and the end that should meet the neighbouring mask is ``radius *
    sin(mask_angle)`` lower. All three of the other forms move the crest to the end of the scoop,
    which is what lets two masks of different angles meet.
    """
    height, fn = 10.0, 72
    plain = _pts(height=height, mask_angle=mask_angle, fn=fn)[_ARC:]
    peak = max(range(len(plain)), key=lambda i: plain[i][1])
    assert 0 < peak < len(plain) - 1, "the crest is interior"
    assert plain[0][1] == pytest.approx(height * math.sin(math.radians(mask_angle)), abs=1e-9)
    for fix in ({"flat_top": True}, {"quarter_round": True}, {"bulge": 1.0}):
        scoop = _pts(height=height, mask_angle=mask_angle, fn=fn, **fix)[_ARC:]
        top = max(y for _, y in scoop)
        assert scoop[0][1] == pytest.approx(top, abs=1e-9), f"{fix} should crest at the end"


# ── flat_top: on an obtuse edge it is a construction, not a skirt ────────────────────────────────


@pytest.mark.parametrize("mask_angle", [100.0, 110.0, 135.0, 150.0, 175.0])
@pytest.mark.parametrize("inset", [(0.0, 0.0), (2.0, 1.0)])
def test_the_obtuse_flat_top_is_a_quarter_circle_about_the_vertex_and_a_straight_run_to_the_corner(
    mask_angle: float, inset: tuple[float, float]
) -> None:
    """What `flat_top` builds now, measured rather than described (SPEC B-3).

    The scoop keeps the vertex as its centre and the radius it was given, but it starts at the
    *top* of that circle rather than out along the second face, so it sweeps exactly 90 degrees
    whatever the edge angle; the flat run from the second face to there is the rest of the mask.
    Both halves are checked, because keeping the arc and only moving the skirt is what the port
    did before -- and that passes a test that looks only at the skirt.
    """
    radius = 5.0
    path = _pts(radius=radius, mask_angle=mask_angle, flat_top=True, inset=inset, fn=64)
    vertex = _vertex(inset, mask_angle)
    scoop = path[_ARC:]
    off = [abs(math.hypot(x - vertex[0], y - vertex[1]) - radius) for x, y in scoop]
    assert max(off) < 1e-9, f"every point of the scoop is one radius from the vertex: {max(off)}"
    start = math.degrees(math.atan2(scoop[0][1] - vertex[1], scoop[0][0] - vertex[0]))
    end = math.degrees(math.atan2(scoop[-1][1] - vertex[1], scoop[-1][0] - vertex[0]))
    assert start - end == pytest.approx(90.0, abs=1e-9), "a quarter of the circle, not the sector"
    assert scoop[0][0] == pytest.approx(vertex[0], abs=1e-9), "starting straight above the vertex"
    assert scoop[0][1] == pytest.approx(vertex[1] + radius, abs=1e-9)
    # ...and the flat run reaches it from the point `radius` high on the second face.
    assert path[2][1] == pytest.approx(scoop[0][1], abs=1e-9)
    assert path[2][0] < scoop[0][0]


@pytest.mark.parametrize("mask_angle", [100.0, 120.0, 135.0, 150.0, 170.0])
def test_the_obtuse_flat_tops_area_is_the_quarter_disc_plus_the_triangle(mask_angle: float) -> None:
    """A closed form for the new construction, which the old one misses by up to 2.4 times.

    The mask is the quarter disc the scoop cuts plus the triangle the flat top adds between the
    second face and the top of the circle: ``pi r^2 / 4 + r^2 |cot(mask_angle)| / 2``. The old
    construction enclosed the sector ``pi r^2 a / 360`` instead -- 29.45 against 32.13 on a
    135-degree edge, and 37.09 against 90.53 on a 170-degree one. An area is not enough on its
    own (a sheared outline can enclose the same), which is why the arc is measured above as well.
    """
    radius = 5.0
    rad = math.radians(mask_angle)
    want = math.pi * radius**2 / 4 + radius**2 * abs(1 / math.tan(rad)) / 2
    got = _area(_pts(radius=radius, mask_angle=mask_angle, flat_top=True, fn=4096))
    assert got == pytest.approx(want, rel=2e-6)
    assert abs(got - math.pi * radius**2 * mask_angle / 360) > 0.02, "and it is not the sector"


@pytest.mark.parametrize("mask_angle", [15.0, 30.0, 55.0, 75.0, 90.0])
def test_on_an_acute_edge_flat_top_still_only_turns_the_skirt(mask_angle: float) -> None:
    """The new construction must not reach past the angles it belongs to.

    Below 90 degrees a vertex-centred arc already crests at its own end, so there is nothing to
    flatten and upstream leaves the scoop alone: `flat_top` only takes the excess straight back
    instead of perpendicular to the second face. Vertex for vertex, the scoop is the plain one.
    """
    plain = _pts(radius=5.0, mask_angle=mask_angle, fn=64)[_ARC:]
    flat = _pts(radius=5.0, mask_angle=mask_angle, flat_top=True, fn=64)[_ARC:]
    assert len(plain) == len(flat)
    assert max(math.dist(a, b) for a, b in zip(plain, flat, strict=False)) < 1e-12


def test_a_flat_top_with_a_bulge_keeps_the_bulged_arc() -> None:
    """`bulge` and the obtuse flat top are alternatives, and upstream lets `bulge` win.

    Both move the crest to the end of the scoop; asked for together, the arc is the bulged one
    and `flat_top` goes back to being only the skirt. Worth pinning because the implementation
    chooses the corner on three conditions at once, and this is the combination that distinguishes
    "flat top" from "flat-topped construction".
    """
    kw = {"radius": 5.0, "mask_angle": 135.0, "bulge": 2.0, "fn": 64, "excess": 0.25}
    with_flat = _pts(flat_top=True, **kw)
    without = _pts(flat_top=False, **kw)
    assert with_flat[_ARC:] == without[_ARC:], "the scoop is the same bulged arc either way"
    assert with_flat[2] != without[2], "and only the skirt point differs"
    # The bulged arc still starts out along the second face, where the flat-topped construction
    # would have started above the vertex.
    assert with_flat[_ARC][0] == pytest.approx(5.0 * math.cos(math.radians(135.0)), abs=1e-9)


# ── quarter_round: a quarter circle on a corner of its own ───────────────────────────────────────


@pytest.mark.parametrize("mask_angle", _ANGLES)
@pytest.mark.parametrize("inset", [(0.0, 0.0), (2.0, 1.0)])
def test_the_quarter_round_is_a_quarter_circle_of_the_given_radius_at_every_angle(
    mask_angle: float, inset: tuple[float, float]
) -> None:
    """Angle-independent by construction: a quarter circle, sitting on the first face.

    Its centre is one radius below its upper end, level with the inset corner, so the lower end
    comes down onto the face it cuts. That is what makes the mask exactly `radius` tall whatever
    the edge does -- the property the argument exists for, and the reason upstream recommends it
    for a prismoid's top, where the arcs then all terminate in one plane.
    """
    radius = 5.0
    scoop = _pts(radius=radius, mask_angle=mask_angle, quarter_round=True, inset=inset, fn=64)[_ARC:]
    centre = (scoop[0][0], inset[1])
    off = [abs(math.hypot(x - centre[0], y - centre[1]) - radius) for x, y in scoop]
    assert max(off) < 1e-9, f"worst deviation from its own centre: {max(off)}"
    assert scoop[0][1] == pytest.approx(inset[1] + radius, abs=1e-12)
    assert scoop[-1][1] == pytest.approx(inset[1], abs=1e-12)
    assert scoop[-1][0] == pytest.approx(centre[0] + radius, abs=1e-9)


@pytest.mark.parametrize("mask_angle", [95.0, 110.0, 130.0, 134.9])
def test_up_to_135_degrees_the_quarter_round_meets_the_first_face_out_along_it(mask_angle: float) -> None:
    """Where the quarter circle lands, and why 135 degrees is the hinge.

    Both of the quarter round's ends sit on the faces: the upper one ``radius / sin`` out along
    the second, the lower one ``radius + radius / tan`` along the first. On an obtuse edge the
    second term is negative, and at 135 degrees it reaches exactly ``-radius`` -- so that is the
    angle where the lower end arrives back at the corner, and past it the arc would land behind
    the corner, outside the material.
    """
    radius = 5.0
    reach = radius + radius / math.tan(math.radians(mask_angle))
    assert reach > 0
    scoop = _pts(radius=radius, mask_angle=mask_angle, quarter_round=True, fn=64)[_ARC:]
    assert scoop[-1][0] == pytest.approx(reach, abs=1e-9)
    assert scoop[0][0] == pytest.approx(radius / math.tan(math.radians(mask_angle)), abs=1e-9)


@pytest.mark.parametrize("mask_angle", [135.1, 140.0, 150.0, 165.0, 179.0])
def test_past_135_degrees_the_quarter_round_freezes_and_only_its_flat_top_grows(mask_angle: float) -> None:
    """The upstream fix nobody has written down: past 135 degrees the arc stops moving.

    Beyond that angle the arc slides along the first face by exactly as much as its lower end
    overshot, which puts that end **at the corner** -- and since the overshoot and the start both
    move by the same amount, the arc lands in the same place for every angle past 135: from
    ``(-radius, radius)`` to the corner. All that changes is the flat top, which has to reach
    further and further left to meet the second face.
    """
    radius = 5.0
    path = _pts(radius=radius, mask_angle=mask_angle, quarter_round=True, fn=64)
    scoop = path[_ARC:]
    assert scoop[-1][0] == pytest.approx(0.0, abs=1e-9), "the lower end is at the corner itself"
    assert scoop[0][0] == pytest.approx(-radius, abs=1e-9)
    assert scoop[0][1] == pytest.approx(radius, abs=1e-9)
    # The flat top is the only part that knows the angle.
    assert path[2][0] == pytest.approx(radius / math.tan(math.radians(mask_angle)), abs=1e-9)
    assert path[2][0] < -radius


def test_the_quarter_round_is_continuous_across_its_own_hinge() -> None:
    """A branch at 135 degrees is a discontinuity unless the two sides meet, so they are measured."""
    below = _pts(radius=5.0, mask_angle=135.0 - 1e-6, quarter_round=True, fn=64)
    above = _pts(radius=5.0, mask_angle=135.0 + 1e-6, quarter_round=True, fn=64)
    assert len(below) == len(above)
    assert max(math.dist(a, b) for a, b in zip(below, above, strict=False)) < 1e-6


@pytest.mark.parametrize("mask_angle", _ANGLES)
def test_each_form_is_cut_at_its_own_sweep_and_not_the_edges(mask_angle: float) -> None:
    """How finely a scoop is cut follows the arc it actually draws, which is a separate claim.

    A quarter round sweeps 90 degrees whatever the edge angle, so at ``fn=64`` it gets
    ``int(64 * 90 / 360) + 1 = 17`` points on every edge; the plain scoop sweeps the angle itself
    and so gets a count that moves with it -- 3 points on a 15-degree edge and 32 on a 175-degree
    one. `flat_top` follows whichever construction it actually produced, which is the quarter
    circle only on an obtuse edge and the plain sector below 90 degrees.

    Giving the flat-topped forms the sector's sweep instead leaves a *correct* shape at the wrong
    resolution: a quarter circle is a quarter circle however many fragments it has, so no
    measurement of the geometry can see it. T171 found the same blind spot in the roundover's
    quarter round, which is why this is pinned rather than inferred.
    """
    sector = max(1, int(64 * mask_angle / 360)) + 1
    assert len(_pts(radius=5.0, mask_angle=mask_angle, quarter_round=True, fn=64)) - _ARC == 17
    assert len(_pts(radius=5.0, mask_angle=mask_angle, fn=64)) - _ARC == sector
    assert len(_pts(radius=5.0, mask_angle=mask_angle, flat_top=True, fn=64)) - _ARC == (
        17 if mask_angle > 90 else sector
    )


@pytest.mark.parametrize("mask_angle", [55.0, 90.0, 145.0])
def test_quarter_round_turns_flat_top_on_unless_it_is_told_not_to(mask_angle: float) -> None:
    """BOSL2's default, and the only setting a quarter round is usable at: `flat_top` follows it.

    Giving `flat_top=False` is still allowed and still means something -- the skirt leaves
    perpendicular to the second face -- so the default is a default, not a pretence.
    """
    kw = {"radius": 5.0, "mask_angle": mask_angle, "quarter_round": True, "fn": 64, "excess": 0.25}
    assert _pts(**kw) == _pts(flat_top=True, **kw)
    if mask_angle != 90.0:
        assert _pts(**kw) != _pts(flat_top=False, **kw)


# ── bulge: a different curve, not a different measure ───────────────────────────────────────────


@pytest.mark.parametrize("mask_angle", _ANGLES)
@pytest.mark.parametrize("radius", [2.0, 5.0, 11.0])
def test_the_bulge_that_gives_the_circular_cove_back_is_the_sagitta(mask_angle: float, radius: float) -> None:
    """What `bulge` *is*, in one number: the sagitta of the arc it would otherwise be.

    `bulge` draws the scoop through the middle of the chord between its two ends, pushed that far
    away from the corner. The circular cove's own arc already stands ``radius * (1 -
    cos(mask_angle / 2))`` off that chord -- its sagitta -- so asking for exactly that puts the
    three points back on the vertex-centred circle and returns the plain cove to the last digit.
    Nothing upstream says this; it is what makes `bulge` a measure with a known zero.
    """
    sagitta = radius * (1 - math.cos(math.radians(mask_angle / 2)))
    scoop = _pts(radius=radius, mask_angle=mask_angle, bulge=sagitta, fn=64)[_ARC:]
    off = [abs(math.hypot(x, y) - radius) for x, y in scoop]
    assert max(off) < 1e-9 * radius, f"the sagitta's arc is the vertex-centred one: {max(off)}"
    plain = _pts(radius=radius, mask_angle=mask_angle, fn=64)[_ARC:]
    assert math.dist(scoop[0], plain[0]) < 1e-9 * radius
    assert math.dist(scoop[-1], plain[-1]) < 1e-9 * radius


@pytest.mark.parametrize("mask_angle", [55.0, 90.0, 120.0, 150.0])
def test_the_scoop_only_meets_the_faces_squarely_at_the_sagitta(mask_angle: float) -> None:
    """Upstream's one-line warning -- "the arc will not meet the sides at a 90 deg angle" -- measured.

    A circle centred on the vertex meets each face along one of its own radii, so it crosses them
    at a right angle. Any other bulge is an arc of a circle centred somewhere else, and the angle
    follows: the circle through the three points is fitted here and its tangent at the end
    compared with the first face. Exactly 90 degrees at the sagitta, and falling away on both
    sides of it -- 74.0 at seven tenths of the sagitta on a 120-degree edge, 72.1 at 1.4 times.
    """
    radius = 5.0
    sagitta = radius * (1 - math.cos(math.radians(mask_angle / 2)))

    def meeting_angle(bulge: float) -> float:
        scoop = _pts(radius=radius, mask_angle=mask_angle, bulge=bulge, fn=64)[_ARC:]
        centre, _ = _circle(scoop[0], scoop[len(scoop) // 2], scoop[-1])
        radial = (scoop[-1][0] - centre[0], scoop[-1][1] - centre[1])
        # The tangent is the radius turned a quarter turn, and the first face is +X.
        lean = abs(math.degrees(math.atan2(radial[0], radial[1])))
        return min(lean, 180.0 - lean)

    assert meeting_angle(sagitta) == pytest.approx(90.0, abs=1e-7)
    for fraction in (0.4, 0.7, 1.3, 1.8):
        assert meeting_angle(sagitta * fraction) < 89.0


@pytest.mark.parametrize("mask_angle", [55.0, 90.0, 135.0])
def test_a_smaller_bulge_is_a_shallower_scoop_tending_to_the_chamfer(mask_angle: float) -> None:
    """The scoop deepens with the bulge, and at zero it would be the straight chamfer.

    Zero is refused, because a chamfer is `Mask2D.chamfer`; but the limit is the thing that makes
    `bulge` readable, so it is measured -- the greatest distance from the chord down to the scoop
    goes to zero with the bulge, and the area removed rises monotonically with it.
    """
    radius = 5.0
    sagitta = radius * (1 - math.cos(math.radians(mask_angle / 2)))
    areas, sags = [], []
    for fraction in (0.001, 0.01, 0.1, 0.5, 1.0, 1.5, 2.5):
        scoop = _pts(radius=radius, mask_angle=mask_angle, bulge=sagitta * fraction, fn=256)[_ARC:]
        chord = (scoop[-1][0] - scoop[0][0], scoop[-1][1] - scoop[0][1])
        span = math.hypot(*chord)
        sags.append(max(abs((x - scoop[0][0]) * chord[1] - (y - scoop[0][1]) * chord[0]) / span for x, y in scoop))
        areas.append(_area(_pts(radius=radius, mask_angle=mask_angle, bulge=sagitta * fraction, fn=256)))
    assert sags[0] < 1e-2, f"a bulge of a thousandth of the sagitta is all but the chord: {sags[0]}"
    # The vertices undercut the curve by one fragment's own sagitta, which at fn=256 is 7e-4 of
    # the figure -- so this is `rel`, not an equality.
    assert sags[4] == pytest.approx(sagitta, rel=1e-3), "and the sagitta's scoop stands that far off it"
    assert sags == sorted(sags), f"deeper with every step: {sags}"
    assert areas == sorted(areas), f"and so is the area removed: {areas}"


def test_a_bulge_beyond_the_sagitta_can_stand_above_the_height_it_was_given() -> None:
    """The one place `height` does not mean the top of the mask, stated with the measurement.

    `bulge` moves the scoop off the circle `height` was solved on, so the guarantee becomes where
    the scoop *meets the second face*: that is at ``inset.y + height`` exactly, and the arc may
    then crest a little above it. On a 135-degree edge a bulge of 3 on a mask 10 tall tops out at
    10.0366 -- 0.37% over -- which is why the docstring says what it says.
    """
    scoop = _pts(height=10.0, mask_angle=135.0, bulge=3.0, fn=72)[_ARC:]
    assert scoop[0][1] == pytest.approx(10.0, abs=1e-9), "the contact is where height says"
    assert max(y for _, y in scoop) == pytest.approx(10.036646, abs=1e-5)


# ── what it refuses, and what upstream refuses with it ──────────────────────────────────────────


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({}, "give radius, diameter or height"),
        ({"radius": 5.0, "height": 5.0}, "not both"),
        ({"diameter": 10.0, "height": 5.0}, "not both"),
        ({"radius": 5.0, "mask_angle": 0.0}, "mask_angle must be between 0 and 180"),
        ({"radius": 5.0, "mask_angle": 180.0}, "mask_angle must be between 0 and 180"),
        ({"radius": 5.0, "mask_angle": 200.0}, "mask_angle must be between 0 and 180"),
        ({"radius": -5.0}, "radius must be positive"),
        ({"radius": 0.0}, "radius must be positive"),
        ({"diameter": -5.0}, "radius must be positive"),
        ({"height": 0.0}, "height must be positive"),
        ({"height": -5.0}, "height must be positive"),
        ({"radius": 5.0, "bulge": 0.0}, "bulge must be positive"),
        ({"radius": 5.0, "bulge": -1.0}, "bulge must be positive"),
        ({"height": 1.0, "inset": (5.0, 0.0), "mask_angle": 55.0}, "leaves nothing above the inset"),
        ({"radius": 2.0, "inset": (0.0, 5.0), "mask_angle": 150.0}, "too large for a scoop"),
        (
            {"radius": 10.0, "inset": (0.0, 5.0), "mask_angle": 145.0, "quarter_round": True},
            "too large for a scoop",
        ),
    ],
)
def test_the_calls_upstream_refuses_are_refused_here(kwargs: dict[str, object], message: str) -> None:
    """Every one of these was run against real BOSL2 one render at a time, and every one asserts.

    One render each because an OpenSCAD assertion aborts the whole file, so a batch would only
    ever report its first failure. The messages differ: upstream reports ``r=0`` as "Must define
    exactly one of" (its `one_defined` reading a zero as nothing given) and reports the acute
    height correction against "y inset" when it subtracts the **x** one. SPEC E-4 asks for the
    fix, so these name the argument the caller wrote and what to do about it.
    """
    with pytest.raises(Bosl2ValueError, match=message):
        Mask2D.cove(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"height": 1.0, "inset": (5.0, 0.0), "mask_angle": 55.0, "flat_top": True},
        {"radius": 5.0, "mask_angle": 90.0, "bulge": 1.0, "quarter_round": True},
        {"height": 5.0, "mask_angle": 145.0, "quarter_round": True, "bulge": 2.0},
        {"radius": 5.0, "inset": -2.0},
    ],
)
def test_the_calls_upstream_accepts_are_accepted_here(kwargs: dict[str, object]) -> None:
    """The other half of the refusal story, which is the half a guard gets wrong.

    A flat top skips the acute height correction, so a height an inset would otherwise eat is
    legal; `bulge` and `quarter_round` combine; and a negative inset -- the scoop pushed *into*
    the material -- is upstream's to allow. All four were rendered under OpenSCAD and all four
    come back with a path.
    """
    assert len(Mask2D.cove(**kwargs).to_list) > 3  # type: ignore[arg-type]


# ── the outline itself ──────────────────────────────────────────────────────────────────────────


#: The combinations of this file's angles, forms and insets whose outline crosses itself -- both
#: of them upstream's, checked in OpenSCAD, and neither of them about the scoop.
_FOLDS = {(175.0, "plain", (1.0, 0.5)), (175.0, "bulge", (1.0, 0.5))}

_FORMS: tuple[tuple[str, dict[str, object]], ...] = (
    ("plain", {}),
    ("flat", {"flat_top": True}),
    ("quarter", {"quarter_round": True}),
    ("bulge", {"bulge": 1.0}),
    ("bulge+flat", {"bulge": 1.0, "flat_top": True}),
)


@pytest.mark.parametrize("mask_angle", _ANGLES)
@pytest.mark.parametrize(("name", "form"), _FORMS)
@pytest.mark.parametrize("inset", [(0.0, 0.0), (1.0, 0.5)])
def test_the_profile_folds_over_itself_exactly_where_upstreams_does(
    mask_angle: float, name: str, form: dict[str, object], inset: tuple[float, float]
) -> None:
    """Ninety combinations: eighty-eight are simple outlines, and the two that are not are BOSL2's.

    Pinned in both directions, because "no fold anywhere" would be the wrong claim and "folds are
    fine" would hide a real one. Both exceptions are the same thing and neither involves the
    scoop: at 175 degrees, with an inset and without a flat top, the excess skirt leaves the far
    corner *perpendicular to the second face*, which by then points very nearly straight down --
    so it dips below the first face and crosses the skirt running under it. A flat top at the same
    angle and inset is simple, which is what identifies the cause. Both were rendered under real
    BOSL2 and fold there too.
    """
    path = Mask2D.cove(radius=4.0, mask_angle=mask_angle, inset=inset, fn=32, anchor=(0.0, 0.0), **form).to_list  # type: ignore[arg-type]
    assert _area(path) > 0.0
    assert _simple(path) is ((mask_angle, name, inset) not in _FOLDS)


@pytest.mark.parametrize("mask_angle", _ANGLES)
def test_the_mask_still_starts_below_the_first_face_and_the_scoop_still_lands_on_it(mask_angle: float) -> None:
    """The excess skirt is what makes a mask boolean come out clean, and it is easy to shift.

    The first point drops `excess` below the face at the x where the scoop meets it, and the arc's
    last point is on the face itself. Both are stated against the profile, so the four new
    arguments cannot quietly move the cut off the surface it is cutting.
    """
    for form in ({}, {"flat_top": True}, {"quarter_round": True}, {"bulge": 1.0}):
        path = Mask2D.cove(radius=4.0, mask_angle=mask_angle, excess=0.25, anchor=(0.0, 0.0), fn=32, **form).to_list  # type: ignore[arg-type]
        assert path[0][1] == pytest.approx(-0.25, abs=1e-12)
        assert path[-1][1] == pytest.approx(0.0, abs=1e-9), f"{form} should land on the first face"
        assert path[0][0] == pytest.approx(path[-1][0], abs=1e-9)


def test_the_coves_row_closed_in_the_argument_scan() -> None:
    """The instrument that found this task should now show nothing left of it (SPEC C-21).

    `mask2d_cove` was the last `mask2d_*` row with a gap: four arguments, down to zero. What
    remains in `masks.scad` is the 3-D cutters and the profile appliers, not the 2-D profiles.

    The file's own total was asserted here too, at 14, and T173 moved it to 8 by closing
    `rounding_edge_mask` -- so it has gone where the running history is kept, as T171's has
    (`test_the_callables_the_scan_cannot_see.py`). This task's own claim is the two lines below.
    """
    from docs._argcovgen import residue

    found = residue()
    assert "masks.scad:mask2d_cove" not in found
    assert not [name for name in found if name.startswith("masks.scad:mask2d_")]
