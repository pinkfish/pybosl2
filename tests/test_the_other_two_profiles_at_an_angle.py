# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""T166 gave the roundover any edge angle; the cove and the chamfer were still right-angled.

The corner helpers T166 built are general, so what was left was each treatment's own curve --
and the three differ in exactly one thing, *how far along each face they meet it*:

| treatment | meets each face at | because |
|---|---|---|
| roundover | `radius / tan(a/2)` | its arc is tangent to both faces |
| cove | `radius` | its arc is centred on the vertex itself |
| chamfer | its two leg lengths | the caller gives them, and they are independent |

That is the whole of `_mask_corner`'s `joint` argument, and the test named for it --
`test_each_treatment_meets_the_face_where_its_own_geometry_says` -- is the one here that states
it. The rest check each curve against a closed form: a cove encloses the circular sector
`pi r^2 a/360`, and a chamfer the triangle `w h sin(a) / 2` whose slant obeys the law of cosines.

`inset` came with the shared helper and is new on both, so it is measured rather than assumed --
upstream's `_inset_corner` moves the vertex by `inset.x/sin(a) + inset.y/tan(a)`, and the test
recomputes that independently and checks the treatment still meets the faces from there.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from pybosl2._helpers import frag_count, quantup
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.masking import Mask2D, mask2d_chamfer, mask2d_cove

#: Two acute, the right angle, two obtuse.
ANGLES = (30.0, 60.0, 90.0, 120.0, 150.0)


def _vertex(mask_angle: float, inset: float | tuple[float, float]) -> tuple[float, float]:
    """Return where an inset carries the corner, recomputed from upstream's own expression."""
    ins_x, ins_y = inset if isinstance(inset, tuple) else (inset, inset)
    rad = math.radians(mask_angle)
    along = ins_y / math.tan(rad) if mask_angle != 90 else 0.0
    return ins_x / math.sin(rad) + along, ins_y


# ── that nothing already built has moved ────────────────────────────────────────────────────────


@pytest.mark.parametrize("radius", [1.0, 2.5, 6.0, 25.0])
def test_the_right_angled_cove_is_unchanged(radius: float) -> None:
    """Against a transcription of the construction this replaced, not against the new formula.

    The old body swept a quarter circle about the origin from 90 to 0 degrees in
    `quantup(frag_count(r), 4) // 4` steps, after three hardcoded skirt points.
    """
    excess = 0.01
    steps = max(1, int(quantup(frag_count(radius, None, None, None), 4) // 4))
    want = [[radius, -excess], [-excess, -excess], [-excess, radius]]
    for i in range(steps + 1):
        theta = math.radians(90.0 - (90.0 * i / steps))
        want.append([radius * math.cos(theta), radius * math.sin(theta)])
    got = np.asarray(Mask2D.cove(radius).to_list, dtype=float)
    assert got.shape == (len(want), 2), f"point count changed: {got.shape[0]} against {len(want)}"
    np.testing.assert_allclose(got, np.asarray(want, dtype=float), atol=1e-12)


@pytest.mark.parametrize(("width", "height"), [(4.0, None), (6.0, 2.0), (1.5, 3.0)])
def test_the_right_angled_chamfer_is_unchanged(width: float, height: float | None) -> None:
    """The same, for the chamfer: a five-point path, three of them the skirt."""
    excess = 0.01
    high = width if height is None else height
    want = np.asarray(
        [[width, -excess], [-excess, -excess], [-excess, high], [0.0, high], [width, 0.0]],
        dtype=float,
    )
    np.testing.assert_allclose(np.asarray(Mask2D.chamfer(width, height).to_list, dtype=float), want, atol=1e-12)


@pytest.mark.parametrize("flat_top", [True, False])
def test_flat_top_is_a_no_op_at_a_right_angle_for_both(flat_top: bool) -> None:
    """At 90 degrees, squaring the far side off and carrying it out perpendicular coincide."""
    np.testing.assert_allclose(
        np.asarray(Mask2D.cove(5.0, flat_top=flat_top).to_list, dtype=float),
        np.asarray(Mask2D.cove(5.0).to_list, dtype=float),
        atol=1e-12,
    )
    np.testing.assert_allclose(
        np.asarray(Mask2D.chamfer(5.0, 3.0, flat_top=flat_top).to_list, dtype=float),
        np.asarray(Mask2D.chamfer(5.0, 3.0).to_list, dtype=float),
        atol=1e-12,
    )


# ── what separates the three treatments ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", ANGLES)
def test_each_treatment_meets_the_face_where_its_own_geometry_says(angle: float) -> None:
    """The one difference between the three, and the whole of `_mask_corner`'s `joint` argument.

    A roundover's arc is tangent to both faces, so it meets them at the tangent distance
    `r / tan(a/2)`. A cove's arc is centred on the vertex, so it meets them at `r` exactly,
    whatever the angle. A chamfer is told each leg. Getting this wrong is invisible in the bend
    itself -- `arc()` reads only the faces' directions -- which is what T166 found when a
    deliberately wrong joint distance passed every test it had.
    """
    radius = 8.0
    # Each profile's last point is where it meets the first face, the +X axis.
    assert Mask2D.roundover(radius, mask_angle=angle, excess=0.0, fn=128).to_list[-1][0] == pytest.approx(
        radius / math.tan(math.radians(angle / 2)), abs=1e-9
    )
    assert Mask2D.cove(radius, mask_angle=angle, excess=0.0, fn=128).to_list[-1][0] == pytest.approx(radius, abs=1e-9)
    chamfer = Mask2D.chamfer(x=radius, y=3.0, mask_angle=angle, excess=0.0)
    assert chamfer.to_list[-1][0] == pytest.approx(radius, abs=1e-9)


# ── the cove ────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", ANGLES)
def test_the_cove_encloses_the_circular_sector(angle: float) -> None:
    """A cove is the sector of the disc the two faces cut off, so its area is `pi r^2 a/360`.

    Refining the arc has to converge *down* onto that: a polygonal arc is inscribed in the sector
    and so encloses a little less, which a wrong constant would not do.
    """
    radius = 8.0
    want = math.pi * radius**2 * angle / 360.0
    coarse = abs(Mask2D.cove(radius, mask_angle=angle, excess=0.0, fn=16).area() - want)
    fine = abs(Mask2D.cove(radius, mask_angle=angle, excess=0.0, fn=512).area() - want)
    assert fine < coarse, f"refining did not converge: {coarse} then {fine}"
    assert fine < 1e-3 * want, f"off the sector by {fine} at fn=512"


@pytest.mark.parametrize("angle", ANGLES)
def test_every_point_of_the_scoop_is_one_radius_from_the_corner(angle: float) -> None:
    """The scoop is centred on the vertex -- that is what makes it a cove and not a roundover."""
    radius = 8.0
    scoop = Mask2D.cove(radius, mask_angle=angle, excess=0.0, fn=128).to_list[3:]
    off = [abs(math.hypot(x, y) - radius) for x, y in scoop]
    assert max(off) < 1e-9, f"worst deviation from the radius: {max(off)}"


@pytest.mark.parametrize("angle", [60.0, 90.0, 120.0])
@pytest.mark.parametrize("inset", [1.5, (2.0, 1.0)])
def test_an_inset_cove_still_scoops_a_radius_from_the_corner_it_moved_to(
    angle: float, inset: float | tuple[float, float]
) -> None:
    """`inset` is new on this profile, so where it puts the vertex is measured, not assumed."""
    radius = 5.0
    vx, vy = _vertex(angle, inset)
    scoop = Mask2D.cove(radius, mask_angle=angle, excess=0.0, inset=inset, fn=256).to_list[3:]
    off = [abs(math.hypot(x - vx, y - vy) - radius) for x, y in scoop]
    assert max(off) < 1e-9, f"worst deviation from the moved vertex: {max(off)}"


def test_the_cove_takes_a_diameter_as_well_as_a_radius() -> None:
    """SPEC D-5: `roundover` has taken both spellings for releases and this took only the radius."""
    np.testing.assert_allclose(
        np.asarray(Mask2D.cove(diameter=9.0).to_list, dtype=float),
        np.asarray(Mask2D.cove(4.5).to_list, dtype=float),
        atol=1e-12,
    )
    with pytest.raises(Bosl2ValueError):
        Mask2D.cove(4.5, diameter=9.0)
    # T172 added `height` as a third way to say how big the scoop is, so the message names all
    # three rather than the two spellings of the radius.
    with pytest.raises(Bosl2ValueError, match=r"give radius, diameter or height"):
        Mask2D.cove()


# ── the chamfer ─────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", ANGLES)
def test_the_chamfer_encloses_the_triangle_its_two_legs_make(angle: float) -> None:
    """Exactly, not approximately: a chamfer is a polygon, so there is no arc to discretise."""
    width, high = 6.0, 4.0
    if not width > high * math.cos(math.radians(angle)):
        pytest.skip(f"a {width} by {high} chamfer does not fit on a {angle}-degree edge")
    got = Mask2D.chamfer(x=width, y=high, mask_angle=angle, excess=0.0).area()
    assert got == pytest.approx(width * high * math.sin(math.radians(angle)) / 2, abs=1e-9)


@pytest.mark.parametrize("angle", ANGLES)
def test_the_chamfers_slant_obeys_the_law_of_cosines(angle: float) -> None:
    """The slanted face closes a triangle on two known legs and the angle between them.

    Which is a different claim from the area: a sheared quadrilateral could enclose the same area
    with the wrong slant.
    """
    width, high = 6.0, 4.0
    if not width > high * math.cos(math.radians(angle)):
        pytest.skip(f"a {width} by {high} chamfer does not fit on a {angle}-degree edge")
    path = Mask2D.chamfer(x=width, y=high, mask_angle=angle, excess=0.0).to_list
    on_second, on_first = path[-2], path[-1]
    slant = math.hypot(on_first[0] - on_second[0], on_first[1] - on_second[1])
    want = math.sqrt(width**2 + high**2 - 2 * width * high * math.cos(math.radians(angle)))
    assert slant == pytest.approx(want, abs=1e-9)


@pytest.mark.parametrize("angle", [60.0, 90.0, 120.0])
def test_an_inset_chamfer_keeps_both_leg_lengths_from_the_corner_it_moved_to(angle: float) -> None:
    """`inset` is new here too, and the two legs are what it must not disturb."""
    width, high = 6.0, 4.0
    vx, vy = _vertex(angle, (2.0, 1.0))
    path = Mask2D.chamfer(x=width, y=high, mask_angle=angle, excess=0.0, inset=(2.0, 1.0)).to_list
    on_second, on_first = path[-2], path[-1]
    assert math.hypot(on_first[0] - vx, on_first[1] - vy) == pytest.approx(width, abs=1e-9)
    assert math.hypot(on_second[0] - vx, on_second[1] - vy) == pytest.approx(high, abs=1e-9)


#: `(width, height, mask_angle)` and whether upstream's own condition says it fits.
_FITS = [
    (1.5, 3.0, 30.0),
    (6.0, 4.0, 30.0),
    (2.0, 4.0, 45.0),
    (4.0, 4.0, 60.0),
    (4.0, 4.0, 90.0),
    (4.0, 4.0, 120.0),
    (1.0, 5.0, 20.0),
    (0.5, 4.0, 150.0),
]


@pytest.mark.parametrize(("width", "height", "angle"), _FITS)
def test_a_chamfer_that_cannot_fit_is_refused_on_upstreams_own_condition(
    width: float, height: float, angle: float
) -> None:
    """`x > y * cos(mask_angle)`, or the slanted face doubles back across the corner.

    It is automatic at a right angle, where that term is zero, and at any obtuse angle, where it
    is negative -- so a port that built only right angles never needed it, and the first version
    of this change guarded the wrong thing and built four shapes upstream refuses. Each came out
    with a positive area and a simple outline, so nothing but this condition distinguishes them.
    """
    fits = width > height * math.cos(math.radians(angle))
    if fits:
        assert Mask2D.chamfer(x=width, y=height, mask_angle=angle, excess=0.0).area() > 0
    else:
        with pytest.raises(Bosl2ValueError, match=r"doubles back across the corner"):
            Mask2D.chamfer(x=width, y=height, mask_angle=angle, excess=0.0)


def test_an_inset_that_swallows_the_chamfer_is_refused_separately() -> None:
    """Upstream's second fit check, which only bites on an obtuse edge.

    There `inset.y / tan(mask_angle)` is negative, so a large enough y inset carries the corner
    back past the origin and there is no chamfer left to cut.
    """
    with pytest.raises(Bosl2ValueError, match=r"back past the origin"):
        Mask2D.chamfer(x=4.0, y=4.0, mask_angle=135, inset=(0.0, 20.0))


# ── the shared vocabulary ───────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", [0.0, 180.0, -30.0, 200.0])
@pytest.mark.parametrize(
    ("call", "who"),
    [
        (lambda a: mask2d_cove(4, mask_angle=a), "Mask2D.cove()"),
        (lambda a: mask2d_chamfer(x=4, mask_angle=a), "Mask2D.chamfer()"),
    ],
    ids=["cove", "chamfer"],
)
def test_an_angle_that_is_not_an_edge_is_refused_naming_the_caller(call: object, who: str, angle: float) -> None:
    """One shared check, and the message names the constructor the caller reached for (SPEC E-2)."""
    with pytest.raises(Bosl2ValueError) as caught:
        call(angle)  # type: ignore[operator]
    assert who in str(caught.value), f"the message does not name {who}: {caught.value}"
    assert "mask_angle" in str(caught.value)


@pytest.mark.parametrize("angle", ANGLES)
def test_both_profiles_stay_simple_polygons(angle: float) -> None:
    """A cutter that crosses itself has no interior, which is how T89 and T90 found two of these."""
    cove = Mask2D.cove(6.0, mask_angle=angle)
    assert cove.is_simple(), f"the cove at mask_angle={angle} crosses itself"
    assert cove.area() > 0
    chamfer = Mask2D.chamfer(x=6.0, y=2.0, mask_angle=angle)
    assert chamfer.is_simple(), f"the chamfer at mask_angle={angle} crosses itself"
    assert chamfer.area() > 0


@pytest.mark.parametrize("angle", ANGLES)
def test_the_three_treatments_are_still_three_different_shapes(angle: float) -> None:
    """At one radius and one angle, no two of them are the same outline.

    T89 found the cove and the roundover coming out as the same polygon, differing only by two
    duplicated vertices, so `cove_edges` rounded rather than coved. Generalising both to any angle
    is a chance to make that mistake again at a different angle, so it is asserted at each.
    """
    radius = 6.0
    # A fine arc, because the closed forms below are the *true* sector and corner areas and an
    # inscribed polygon falls short of them by the discretisation -- 0.011 at fn=128, which is
    # larger than the tolerance a claim about pi deserves.
    shapes = {
        "roundover": Mask2D.roundover(radius, mask_angle=angle, excess=0.0, fn=512),
        "cove": Mask2D.cove(radius, mask_angle=angle, excess=0.0, fn=512),
        "chamfer": Mask2D.chamfer(x=radius, y=radius, mask_angle=angle, excess=0.0),
    }
    areas = {name: shape.area() for name, shape in shapes.items()}
    assert len({round(a, 6) for a in areas.values()}) == 3, f"two of the three agree: {areas}"
    # And a cove takes more off a right-angled corner than a roundover of the same radius does:
    # the quarter disc against the corner left outside it.
    if angle == 90.0:
        assert areas["cove"] == pytest.approx(math.pi * radius**2 / 4, abs=0.01)
        assert areas["roundover"] == pytest.approx(radius**2 - math.pi * radius**2 / 4, abs=0.01)


def test_the_scan_no_longer_reports_the_angle_on_either() -> None:
    """The measurement that opened the task, closed."""
    from docs._argcovgen import residue

    found = residue()
    for key in ("masks.scad:mask2d_cove", "masks.scad:mask2d_chamfer"):
        assert not {"mask_angle", "flat_top", "inset"} & set(found.get(key, [])), key
    assert "d" not in found.get("masks.scad:mask2d_cove", [])
