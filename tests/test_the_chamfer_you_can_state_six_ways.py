# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""BOSL2 states a chamfer six ways, and they are four quantities rather than two under two names.

| spelling | measures | relation to the legs |
|---|---|---|
| `x`, `y` | the set-backs **along each face** | the legs themselves |
| `width` | the slanted face's horizontal **run** | `x = width + y*cos(a)` |
| `height` | the slanted face's vertical **rise** | `y = height/sin(a)` |
| `edge` | the slanted face's **length** | law of cosines |
| `angle` | the slant's lean from **vertical** | law of sines; defaults to `a/2` |

`cos(90) == 0` and `sin(90) == 1`, so at a right angle `width == x` and `height == y`. That is the
whole reason this profile could call its two legs `width`/`height` and be right: a right angle was
the only edge it could build until T167, which made `mask_angle` general and in doing so turned
one true identity into two false ones -- in the port's own names, and in the argument scan's
rename table, which asserted that upstream's `w` "is upstream's own second spelling of `x`".

The scan could not have caught it. It compares *names*, and the names still matched; what changed
underneath was what they denote. So `test_the_names_denote_four_different_quantities` is the test
that would have failed, and it is written against the relations above rather than against this
port's arithmetic.
"""

from __future__ import annotations

import inspect
import math

import numpy as np
import pytest

from pybosl2.exceptions import Bosl2ValueError
from pybosl2.masking import Mask2D, mask2d_chamfer

#: Two acute, the right angle, two obtuse.
ANGLES = (30.0, 60.0, 90.0, 120.0, 150.0)


def _legs(path: list[list[float]]) -> tuple[float, float]:
    """Return the two set-backs, measured from the corner the profile was built on."""
    second, first = path[-2], path[-1]
    return math.hypot(*first), math.hypot(*second)


def _slant(path: list[list[float]]) -> float:
    """Return the length of the slanted face."""
    second, first = path[-2], path[-1]
    return math.hypot(first[0] - second[0], first[1] - second[1])


# ── that nothing already released has moved ─────────────────────────────────────────────────────


@pytest.mark.parametrize(("width", "height"), [(4.0, None), (6.0, 2.0), (1.5, 3.0), (10.0, 10.0)])
def test_the_right_angled_chamfer_is_unchanged(width: float, height: float | None) -> None:
    """Against a transcription of the construction this replaced, not against the new formulae.

    This is the claim that makes the rename safe. `width`/`height` used to mean the legs and now
    mean the slant's run and rise, but at `mask_angle=90` -- the only angle any released version
    could build -- those are the same two numbers, so every call that was possible before builds
    exactly what it built.
    """
    excess = 0.01
    high = width if height is None else height
    want = np.asarray(
        [[width, -excess], [-excess, -excess], [-excess, high], [0.0, high], [width, 0.0]],
        dtype=float,
    )
    got = np.asarray(Mask2D.chamfer(width, height).to_list, dtype=float)
    assert got.shape == want.shape, f"point count changed: {got.shape} against {want.shape}"
    np.testing.assert_allclose(got, want, atol=1e-12)


def test_the_two_pairs_coincide_at_a_right_angle_and_only_there() -> None:
    """Why one name could carry both meanings for as long as it did -- and why it cannot now."""
    x_leg, y_leg = 6.0, 4.0
    for angle in ANGLES:
        rad = math.radians(angle)
        width = x_leg - y_leg * math.cos(rad)
        height = y_leg * math.sin(rad)
        same = abs(width - x_leg) < 1e-12 and abs(height - y_leg) < 1e-12
        assert same == (angle == 90.0), f"at mask_angle={angle} the pairs should differ"


# ── the four quantities ─────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", ANGLES)
def test_the_names_denote_four_different_quantities(angle: float) -> None:
    """The test that would have caught T167's naming, written against upstream's own relations.

    Build the chamfer by its legs, measure the slant's run and rise off the outline, and ask for
    the same chamfer again by *those* numbers. It has to come back the same shape -- which it
    cannot if `width` is quietly the leg.
    """
    x_leg, y_leg = 6.0, 4.0
    if not x_leg > y_leg * math.cos(math.radians(angle)):
        pytest.skip(f"legs {x_leg}/{y_leg} do not fit on a {angle}-degree edge")
    by_legs = Mask2D.chamfer(x=x_leg, y=y_leg, mask_angle=angle, excess=0.0)
    second, first = by_legs.to_list[-2], by_legs.to_list[-1]
    run, rise = abs(first[0] - second[0]), abs(first[1] - second[1])
    # upstream's own expressions, recomputed here rather than read out of the implementation
    rad = math.radians(angle)
    assert run == pytest.approx(x_leg - y_leg * math.cos(rad), abs=1e-9)
    assert rise == pytest.approx(y_leg * math.sin(rad), abs=1e-9)
    by_slant = Mask2D.chamfer(width=run, height=rise, mask_angle=angle, excess=0.0)
    np.testing.assert_allclose(
        np.asarray(by_slant.to_list, dtype=float),
        np.asarray(by_legs.to_list, dtype=float),
        atol=1e-9,
    )


@pytest.mark.parametrize("angle", ANGLES)
@pytest.mark.parametrize("known", ["x", "y"])
def test_an_edge_length_closes_the_triangle_by_the_law_of_cosines(angle: float, known: str) -> None:
    """One leg plus the slant's length determines the other -- up to which of two triangles.

    `edge^2 = x^2 + y^2 - 2xy*cos(a)` is a *quadratic* in the unknown leg, and both roots are
    genuine triangles on the same two lengths. Upstream takes the larger, so asking for a chamfer
    by `x` and `edge` does not always hand back the `y` you started from: at `mask_angle=30` with
    `x=6, y=4` the roots are 4.0 and 6.3923, and it is 6.3923 that comes back. The claim that
    holds for both is the law of cosines itself, so that is what is asserted; the root choice is
    pinned separately below.
    """
    x_leg, y_leg = 6.0, 4.0
    if not x_leg > y_leg * math.cos(math.radians(angle)):
        pytest.skip(f"legs {x_leg}/{y_leg} do not fit on a {angle}-degree edge")
    rad = math.radians(angle)
    edge = math.sqrt(x_leg**2 + y_leg**2 - 2 * x_leg * y_leg * math.cos(rad))
    given = x_leg if known == "x" else y_leg
    got = Mask2D.chamfer(edge=edge, mask_angle=angle, excess=0.0, **{known: given})
    first, second = _legs(got.to_list)
    assert _slant(got.to_list) == pytest.approx(edge, abs=1e-9), "the slant is not the edge given"
    closed = math.sqrt(first**2 + second**2 - 2 * first * second * math.cos(rad))
    assert closed == pytest.approx(edge, abs=1e-9), "the triangle does not close on the edge"
    kept = first if known == "x" else second
    assert kept == pytest.approx(given, abs=1e-9), f"{known} was not kept as given"


@pytest.mark.parametrize("angle", ANGLES)
def test_the_larger_of_the_two_triangles_is_the_one_built(angle: float) -> None:
    """Upstream's `max(quadratic_roots(...))`, which is the whole of the ambiguity's resolution."""
    x_leg, edge = 6.0, 6.0
    rad = math.radians(angle)
    floor = abs(x_leg * math.sin(rad))
    if edge < floor:
        pytest.skip(f"an edge of {edge} does not span a {angle}-degree corner from x={x_leg}")
    roots = [x_leg * math.cos(rad) + s * math.sqrt(edge**2 - floor**2) for s in (1, -1)]
    if not max(roots) > 0 or not x_leg > max(roots) * math.cos(rad):
        pytest.skip(f"no chamfer fits at mask_angle={angle}")
    _, second = _legs(Mask2D.chamfer(x=x_leg, edge=edge, mask_angle=angle, excess=0.0).to_list)
    assert second == pytest.approx(max(roots), abs=1e-9), f"roots were {roots}"


@pytest.mark.parametrize("angle", ANGLES)
@pytest.mark.parametrize("lean", [30.0, 45.0, 60.0])
def test_the_angle_is_the_slants_lean_away_from_vertical(angle: float, lean: float) -> None:
    """Upstream documents `angle` as "away from vertical", which is a claim about the outline."""
    if not lean > angle - 90:
        pytest.skip(f"a lean of {lean} does not fit on a {angle}-degree edge")
    path = Mask2D.chamfer(x=10.0, angle=lean, mask_angle=angle, excess=0.0).to_list
    second, first = path[-2], path[-1]
    measured = math.degrees(math.atan2(abs(first[0] - second[0]), abs(first[1] - second[1])))
    assert measured == pytest.approx(lean, abs=1e-9)


@pytest.mark.parametrize("angle", ANGLES)
def test_an_edge_on_its_own_is_the_symmetric_chamfer(angle: float) -> None:
    """`angle` defaults to `mask_angle/2`, which is the chamfer that sets back equally."""
    got = Mask2D.chamfer(edge=6.0, mask_angle=angle, excess=0.0)
    first, second = _legs(got.to_list)
    assert first == pytest.approx(second, abs=1e-9), f"not symmetric at mask_angle={angle}"
    assert _slant(got.to_list) == pytest.approx(6.0, abs=1e-9), "the slant is not the edge given"


@pytest.mark.parametrize("angle", ANGLES)
def test_a_width_on_its_own_keeps_the_run_it_was_given(angle: float) -> None:
    """And is *not* symmetric off a right angle, unlike the `edge`-only spelling above.

    Upstream resolves this one as `y = width/tan(angle)` with the same default lean, then
    `x = width + y*cos(a)`. The run survives by construction -- it is `x - y*cos(a)` -- but the
    two set-backs come out unequal at any other angle (5.0 and 8.66 at `mask_angle=60`), so the
    default lean does not mean the same thing here as it does for `edge`. That is upstream's
    behaviour, replicated rather than tidied, and worth a test precisely because the two
    "symmetric by default" spellings disagree.
    """
    got = Mask2D.chamfer(width=5.0, mask_angle=angle, excess=0.0)
    second, first = got.to_list[-2], got.to_list[-1]
    assert abs(first[0] - second[0]) == pytest.approx(5.0, abs=1e-9), "the run is not the width"
    first_leg, second_leg = _legs(got.to_list)
    symmetric = abs(first_leg - second_leg) < 1e-9
    assert symmetric == (angle == 90.0), f"legs {first_leg}/{second_leg} at mask_angle={angle}"


@pytest.mark.parametrize("angle", ANGLES)
@pytest.mark.parametrize("lean", [30.0, 50.0])
def test_an_edge_and_a_lean_together_fix_the_slant_outright(angle: float, lean: float) -> None:
    """Both halves of the slanted face at once: its length and its direction, no leg involved."""
    if not lean > angle - 90:
        pytest.skip(f"a lean of {lean} does not fit on a {angle}-degree edge")
    path = Mask2D.chamfer(edge=6.0, angle=lean, mask_angle=angle, excess=0.0).to_list
    second, first = path[-2], path[-1]
    assert _slant(path) == pytest.approx(6.0, abs=1e-9), "the slant is not the edge given"
    measured = math.degrees(math.atan2(abs(first[0] - second[0]), abs(first[1] - second[1])))
    assert measured == pytest.approx(lean, abs=1e-9), "the slant does not lean as asked"


@pytest.mark.parametrize("angle", ANGLES)
def test_a_height_and_a_lean_keep_the_rise_and_the_lean(angle: float) -> None:
    """`height` is the rise whatever the angle, which is the half of it `y` cannot state."""
    lean = 40.0
    if not lean > angle - 90:
        pytest.skip(f"a lean of {lean} does not fit on a {angle}-degree edge")
    path = Mask2D.chamfer(height=4.0, angle=lean, mask_angle=angle, excess=0.0).to_list
    second, first = path[-2], path[-1]
    rise = abs(first[1] - second[1])
    assert rise == pytest.approx(4.0, abs=1e-9), "the rise is not the height given"
    measured = math.degrees(math.atan2(abs(first[0] - second[0]), rise))
    assert measured == pytest.approx(lean, abs=1e-9), "the slant does not lean as asked"


# ── what the six spellings refuse ───────────────────────────────────────────────────────────────


def test_giving_nothing_says_what_to_give() -> None:
    """Every dimension is optional now, so the empty call has to name the whole menu (SPEC D-2)."""
    with pytest.raises(Bosl2ValueError, match=r"width, height, x, y or edge"):
        Mask2D.chamfer()


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"width": 4.0, "x": 4.0}, r"give width or x, not both"),
        ({"height": 4.0, "y": 4.0}, r"give height or y, not both"),
        ({"width": 4.0, "edge": 6.0}, r"give width or edge, not both"),
        ({"width": 4.0, "y": 3.0, "angle": 40.0}, r"over-determine"),
        ({"x": 4.0, "y": 3.0, "edge": 6.0}, r"at most one of y \(or height\), edge and angle"),
        ({"x": 4.0, "y": 3.0, "angle": 40.0}, r"at most one of y \(or height\), edge and angle"),
        ({"x": 4.0, "edge": 6.0, "angle": 40.0}, r"at most one of y \(or height\), edge and angle"),
        ({"y": 4.0, "edge": 6.0, "angle": 40.0}, r"give edge or angle to fix the other, not both"),
    ],
)
def test_an_over_determined_chamfer_is_refused_naming_the_conflict(kwargs: dict[str, float], match: str) -> None:
    """Upstream's own conflict checks: each pairing fixes the chamfer twice over (SPEC E-4)."""
    with pytest.raises(Bosl2ValueError, match=match):
        Mask2D.chamfer(**kwargs)


@pytest.mark.parametrize("spelling", ["width", "height", "x", "y", "edge"])
@pytest.mark.parametrize("bad", [0.0, -3.0])
def test_every_dimension_must_be_positive(spelling: str, bad: float) -> None:
    with pytest.raises(Bosl2ValueError, match=rf"{spelling} must be positive"):
        Mask2D.chamfer(**{spelling: bad})


#: `(mask_angle, angle)` -- upstream refuses a lean at or below `mask_angle - 90`.
_LEANS = [
    (90.0, 30.0),
    (120.0, 25.0),
    (120.0, 30.0),
    (120.0, 35.0),
    (150.0, 55.0),
    (150.0, 60.0),
    (150.0, 65.0),
    (60.0, 5.0),
]


@pytest.mark.parametrize(("angle", "lean"), _LEANS)
def test_a_lean_the_edge_cannot_hold_is_refused_on_upstreams_own_condition(angle: float, lean: float) -> None:
    """`angle > mask_angle - 90`, which like the fit check is vacuous at and below a right angle.

    Asserted against the inequality over a table rather than against a hand-picked failure, for
    the reason T167 recorded: the shapes on the wrong side of it are not otherwise distinguishable
    from the ones on the right side.
    """
    fits = lean > angle - 90
    if fits:
        assert Mask2D.chamfer(x=10.0, angle=lean, mask_angle=angle, excess=0.0).area() > 0
    else:
        with pytest.raises(Bosl2ValueError, match=r"angle must be greater than"):
            Mask2D.chamfer(x=10.0, angle=lean, mask_angle=angle)


@pytest.mark.parametrize("angle", ANGLES)
def test_an_edge_too_short_to_span_the_corner_is_refused(angle: float) -> None:
    """Below `leg*sin(mask_angle)` the law of cosines has no real root: no triangle closes."""
    leg = 10.0
    floor = abs(leg * math.sin(math.radians(angle)))
    with pytest.raises(Bosl2ValueError, match=r"too short to reach across"):
        Mask2D.chamfer(x=leg, edge=floor * 0.9, mask_angle=angle)
    # Just above the floor the triangle closes, but only on an acute or right edge does it close
    # on the *near* side of the corner: `cos(mask_angle)` is negative beyond 90, so the larger
    # root is still negative there and upstream's second assert is what refuses it.
    rad = math.radians(angle)
    if math.cos(rad) > 0:
        assert Mask2D.chamfer(x=leg, edge=floor * 1.01, mask_angle=angle, excess=0.0).area() > 0
    else:
        with pytest.raises(Bosl2ValueError, match=r"closes no chamfer"):
            Mask2D.chamfer(x=leg, edge=floor * 1.01, mask_angle=angle)


# ── that the profile is still a profile ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", ANGLES)
@pytest.mark.parametrize(
    "kwargs",
    [{"width": 6.0}, {"height": 4.0}, {"x": 6.0}, {"y": 4.0}, {"edge": 6.0}],
    ids=["width", "height", "x", "y", "edge"],
)
def test_every_spelling_builds_a_simple_polygon(kwargs: dict[str, float], angle: float) -> None:
    """A cutter that crosses itself has no interior, which is how T89 and T90 found two of these."""
    got = Mask2D.chamfer(mask_angle=angle, **kwargs)
    assert got.is_simple(), f"{kwargs} at mask_angle={angle} crosses itself"
    assert got.area() > 0


@pytest.mark.parametrize("angle", [60.0, 90.0, 120.0])
def test_an_inset_chamfer_keeps_its_legs_whichever_spelling_asked_for_it(angle: float) -> None:
    """`inset` moves the corner, and every spelling has to measure from where it moved to."""
    ins = (2.0, 1.0)
    rad = math.radians(angle)
    along = ins[1] / math.tan(rad) if angle != 90 else 0.0
    vx, vy = ins[0] / math.sin(rad) + along, ins[1]
    x_leg, y_leg = 6.0, 4.0
    run = x_leg - y_leg * math.cos(rad)
    rise = y_leg * math.sin(rad)
    for kwargs in ({"x": x_leg, "y": y_leg}, {"width": run, "height": rise}):
        path = Mask2D.chamfer(mask_angle=angle, excess=0.0, inset=ins, **kwargs).to_list
        second, first = path[-2], path[-1]
        assert math.hypot(first[0] - vx, first[1] - vy) == pytest.approx(x_leg, abs=1e-9), kwargs
        assert math.hypot(second[0] - vx, second[1] - vy) == pytest.approx(y_leg, abs=1e-9), kwargs


def test_the_free_function_takes_the_new_spellings_too() -> None:
    """`mask2d_chamfer` is the same callable under BOSL2's own name."""
    np.testing.assert_allclose(
        np.asarray(mask2d_chamfer(edge=6.0, mask_angle=70).to_list, dtype=float),
        np.asarray(Mask2D.chamfer(edge=6.0, mask_angle=70).to_list, dtype=float),
        atol=1e-12,
    )


# ── the instrument that could not see this ──────────────────────────────────────────────────────


def test_the_abbreviations_stay_out_of_the_signature() -> None:
    """Upstream's `w` and `h` reach their arguments by the full name (SPEC S-26c)."""
    parameters = inspect.signature(Mask2D.chamfer).parameters
    assert "w" not in parameters
    assert "h" not in parameters
    assert "width" in parameters
    assert "height" in parameters


def test_the_scan_no_longer_records_a_rename_that_is_not_one() -> None:
    """The table said upstream's `w` was "the same `width`" as `x`. It is not, off a right angle."""
    from docs._argcovgen import EXPANSIONS, RECORDED, residue

    assert "masks.scad:mask2d_chamfer" not in RECORDED, "the false identity is still recorded"
    assert EXPANSIONS["w"][0] == ("width",), "`w` should reach `width`, which it genuinely is"
    assert "masks.scad:mask2d_chamfer" not in residue(), "the chamfer still reports a gap"
