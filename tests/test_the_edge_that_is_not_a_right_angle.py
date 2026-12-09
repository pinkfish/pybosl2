# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""BOSL2 rounds an edge of any angle; this port built the right-angled one and refused the rest.

`rounding_edge_mask` takes `ang`, `mask2d_roundover` takes `mask_angle`, and `fillet` takes
`angle` -- one quantity, the dihedral angle of the edge being rounded, and T165 recorded all three
as gaps. `fillet` did not merely lack it: it *refused* by name, so a prismoid's sloped edge or a
pie slice's apex could not be rounded by this library at all.

The geometry is one substitution. For a corner of angle `a`, the rounding of radius `r` meets each
face at `joint = r / tan(a/2)` and its arc is centred `r / sin(a/2)` along the bisector; at
`a == 90` those are `r` and `r*sqrt(2)`, which is what the old hardcoded construction wrote out.
So the right-angled mask has to come out **bit-for-bit unchanged**, and that is the first test
here -- against a transcription of the implementation this replaced, not against itself.

| Test | Why it is not one of the others |
|---|---|
| `test_the_right_angled_mask_is_unchanged` | that this task moved no existing geometry |
| `test_the_rounding_meets_each_face_at_the_joint` | the one number the whole construction turns on |
| `test_the_bend_is_exactly_one_radius_from_its_centre` | tangency, which the joint alone does not give |
| `test_the_mask_rounds_the_wedge_it_is_aimed_at` | end-to-end, on the solid, through a real boolean |
| `test_a_mask_of_the_wrong_angle_leaves_the_edge_wrong` | the negative control for that, both ways |
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from pybosl2 import Anchor, use_backend
from pybosl2._helpers import frag_count, quantup
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.masking import Mask2D, mask2d_roundover, rounding_edge_mask
from pybosl2.shapes3d import fillet
from pybosl2.solid import pie_slice
from pybosl2.vnf import VNF

#: The angles the measurements sweep: two acute, the right angle, two obtuse.
ANGLES = (45.0, 70.0, 90.0, 120.0, 150.0)


def _joint(radius: float, angle: float) -> float:
    """Return how far along each face the rounding meets it."""
    return radius / math.tan(math.radians(angle / 2))


def _arc_centre(radius: float, angle: float) -> tuple[float, float]:
    """Return the centre of the rounding arc: along the bisector, ``r / sin(a/2)`` out."""
    out = radius / math.sin(math.radians(angle / 2))
    half = math.radians(angle / 2)
    return out * math.cos(half), out * math.sin(half)


# ── that nothing already built has moved ────────────────────────────────────────────────────────


@pytest.mark.parametrize("radius", [1.0, 2.5, 6.0, 25.0])
@pytest.mark.parametrize("inset", [0.0, (1.0, 2.0)])
def test_the_right_angled_mask_is_unchanged(radius: float, inset: float | tuple[float, float]) -> None:
    """The 90-degree profile, against a transcription of the construction this replaced.

    The old body was hardcoded to the right angle: three skirt points, then a quarter circle about
    `(r + inset_x, r + inset_y)` swept from 180 to 270 degrees in `quantup(frag_count(r), 4) // 4`
    steps. Written out here so the generalisation is checked against what it replaced rather than
    against itself -- the whole claim of this task is that the default case did not move, and a
    test that re-derives the new formula would pass however far it had.
    """
    excess = 0.01
    ins_x, ins_y = inset if isinstance(inset, tuple) else (inset, inset)
    steps = max(1, int(quantup(frag_count(radius, None, None, None), 4) // 4))
    want = [
        [radius + ins_x, -excess],
        [-excess, -excess],
        [-excess, radius + ins_y],
    ]
    for i in range(steps + 1):
        theta = math.radians(180 + i * (90.0 / steps))
        want.append([radius + ins_x + radius * math.cos(theta), radius + ins_y + radius * math.sin(theta)])
    got = np.asarray(Mask2D.roundover(radius, inset=inset).to_list, dtype=float)
    assert got.shape == (len(want), 2), f"point count changed: {got.shape[0]} against {len(want)}"
    np.testing.assert_allclose(got, np.asarray(want, dtype=float), atol=1e-12)


def test_flat_top_is_a_no_op_at_a_right_angle() -> None:
    """Carrying the skirt perpendicular to the second face and squaring it off are the same point.

    Only at 90 degrees, which is why the argument could be absent for as long as the mask was.
    """
    plain = np.asarray(Mask2D.roundover(5.0).to_list, dtype=float)
    flat = np.asarray(Mask2D.roundover(5.0, flat_top=True).to_list, dtype=float)
    np.testing.assert_allclose(flat, plain, atol=1e-12)


# ── the 2-D geometry ────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", ANGLES)
def test_the_rounding_meets_each_face_at_the_joint(angle: float) -> None:
    """``joint = r / tan(a/2)`` along each face -- the number the whole construction turns on.

    An acute edge therefore needs a *wider* mask for the same radius: at 45 degrees the rounding
    reaches 2.41 radii along each face, where at 150 it reaches 0.27 of one.
    """
    radius = 8.0
    bend = Mask2D.roundover(radius, mask_angle=angle, excess=0.0, fn=128).to_list[3:]
    want = _joint(radius, angle)
    # The arc ends on the first face (+X) and starts on the second, `mask_angle` round from it.
    assert bend[-1] == pytest.approx([want, 0.0], abs=1e-9)
    second = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    assert bend[0] == pytest.approx([want * second[0], want * second[1]], abs=1e-9)


@pytest.mark.parametrize("angle", ANGLES)
def test_the_bend_is_exactly_one_radius_from_its_centre(angle: float) -> None:
    """Tangency: every point of the bend is *r* from a centre ``r / sin(a/2)`` along the bisector.

    The joint distance alone does not say this -- a chord or a shallower curve would meet the
    faces in the same two places -- so this is what makes the rounding a rounding.
    """
    radius = 8.0
    cx, cy = _arc_centre(radius, angle)
    bend = Mask2D.roundover(radius, mask_angle=angle, excess=0.0, fn=128).to_list[3:]
    off = [abs(math.hypot(px - cx, py - cy) - radius) for px, py in bend]
    assert max(off) < 1e-9, f"worst deviation from the radius: {max(off)}"


@pytest.mark.parametrize("angle", ANGLES)
def test_the_enclosed_area_converges_to_the_closed_form(angle: float) -> None:
    """The region is the tangent kite less the circular sector, and refining the arc converges to it.

    `joint * r` is the kite between the two tangent points and the centre (right angles at both
    tangents); the sector it encloses spans `180 - a`. A polygonal arc cuts the sector short, so
    the measured area is a little *larger* and must shrink towards the closed form as the facet
    count rises -- which a wrong constant would not do.
    """
    radius = 8.0
    want = _joint(radius, angle) * radius - math.pi * radius**2 * (180.0 - angle) / 360.0
    coarse = abs(Mask2D.roundover(radius, mask_angle=angle, excess=0.0, fn=16).area() - want)
    fine = abs(Mask2D.roundover(radius, mask_angle=angle, excess=0.0, fn=512).area() - want)
    assert fine < coarse, f"refining the arc did not converge: {coarse} then {fine}"
    assert fine < 1e-3 * max(want, 1.0), f"off the closed form by {fine} at fn=512"


@pytest.mark.parametrize("angle", ANGLES)
def test_the_skirt_stands_exactly_the_excess_off_both_faces(angle: float) -> None:
    """Where the flat sides run past the faces, which is the only thing the joint distance sets.

    This test exists because the first version of this file did not have it, and a deliberately
    broken implementation -- the joint distance taken as the radius itself -- passed all seventy
    other cases. `arc(corner=...)` reads only the *directions* of the two legs, so getting their
    lengths wrong leaves the bend, the tangency, the area and the solid all correct and moves only
    the skirt. With `excess=0` even that collapses onto the face, and every other geometry
    measurement here uses `excess=0` to keep the closed forms clean.

    The two points pinned: the one under the first face is the mitred corner of *both* faces
    offset outward by the excess, and the one past the second face stands the excess off it
    perpendicularly, directly out from the tangent point where the bend meets it.
    """
    radius, excess = 8.0, 0.35
    path = Mask2D.roundover(radius, mask_angle=angle, excess=excess, fn=128).to_list
    under, past, bend_start = path[1], path[2], path[3]
    # Outward normals, pointing out of the material: the first face is the +X ray with the
    # material above it, the second is `mask_angle` round with the material clockwise of it.
    out_1 = (0.0, -1.0)
    out_2 = (-math.sin(math.radians(angle)), math.cos(math.radians(angle)))

    def outside(point: list[float], normal: tuple[float, float]) -> float:
        """Signed distance of *point* outside the face through the origin with that normal."""
        return point[0] * normal[0] + point[1] * normal[1]

    # The skirt under the first face: the excess below it, and the excess outside the second too,
    # which is what makes it the mitred corner of the two offset faces rather than a dropped point.
    assert outside(under, out_1) == pytest.approx(excess, abs=1e-9)
    assert outside(under, out_2) == pytest.approx(excess, abs=1e-9)

    # The skirt past the second face: the excess out along its normal, from the tangent point.
    assert outside(past, out_2) == pytest.approx(excess, abs=1e-9)
    foot = [past[0] - excess * out_2[0], past[1] - excess * out_2[1]]
    assert foot == pytest.approx(bend_start, abs=1e-9)


@pytest.mark.parametrize("angle", ANGLES)
def test_the_profile_is_a_simple_polygon(angle: float) -> None:
    """A cutter that crosses itself has no interior, which is how T89 and T90 found two of these."""
    path = Mask2D.roundover(6.0, mask_angle=angle)
    assert path.is_simple(), f"the mask_angle={angle} profile crosses itself"
    assert path.area() > 0


# ── the 3-D cutter ──────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", ANGLES)
def test_the_cutter_reaches_the_joint_distance_along_the_first_face(angle: float) -> None:
    """The extruded cutter inherits the cross-section, so its reach is the joint distance."""
    radius = 20.0
    box = rounding_edge_mask(length=50, radius=radius, angle=angle).bounds()
    assert box.max_x == pytest.approx(_joint(radius, angle), abs=0.01)
    assert box.size[2] == pytest.approx(50.0, abs=0.01)


@pytest.mark.parametrize("angle", ANGLES)
def test_the_anchor_box_follows_the_angle(angle: float) -> None:
    """`anchor=RIGHT` is the far end of the first face, which moved when the angle did.

    T165 transcribed upstream's 27-entry override table at the right angle, where the joint
    distance happens to equal the radius. Every entry is really a function of `joint`, so an
    anchor table left at 90 degrees would put `anchor=RIGHT` 2.4 radii adrift on a 45-degree edge.
    """
    radius = 20.0
    joint = _joint(radius, angle)
    plain = rounding_edge_mask(length=50, radius=radius, angle=angle).bounds()
    right = rounding_edge_mask(length=50, radius=radius, angle=angle, anchor=Anchor.RIGHT).bounds()
    assert right.max_x - plain.max_x == pytest.approx(-joint, abs=1e-6)
    second = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    back = rounding_edge_mask(length=50, radius=radius, angle=angle, anchor=Anchor.BACK).bounds()
    assert back.max_y - plain.max_y == pytest.approx(-joint * second[1], abs=1e-6)


#: `(wedge angle, mask angle)` -> does the mask round that wedge? Only on the diagonal.
_WEDGES = [(w, m) for w in (70.0, 90.0, 120.0) for m in (70.0, 90.0, 120.0)]


def _apex_clearance(wedge_angle: float, mask_angle: float) -> float:
    """Return how far the rounded wedge's nearest material sits from the edge it was rounded on."""
    radius, height = 20.0, 50.0
    wedge = pie_slice(angle=wedge_angle, height=height, diameter=100, center=True)
    mask = rounding_edge_mask(length=height + 2, radius=radius, angle=mask_angle, excess=0.1, fn=128)
    points = np.asarray(VNF.from_solid(wedge - mask).vertices, dtype=float)
    return float(np.hypot(points[:, 0], points[:, 1]).min())


@pytest.mark.parametrize("angle", [70.0, 90.0, 120.0])
def test_the_mask_rounds_the_wedge_it_is_aimed_at(angle: float) -> None:
    """End-to-end, through a real boolean: BOSL2's own documented use of `ang`.

    Its example is ``difference() { pie_slice(ang=70, h=50, d=100); rounding_edge_mask(h=51,
    r=20, ang=70); }``, which this library could not express at all -- `fillet` refused the angle
    by name and `rounding_edge_mask` had no such argument.

    What is measured is the *apex clearance*: round a corner of angle `a` with radius `r` and the
    nearest remaining material sits ``r/sin(a/2) - r`` from the edge, because the arc's closest
    approach is its centre less its radius. A cross-section check cannot see whether the cutter
    was aimed correctly in the solid; this can.
    """
    radius = 20.0
    want = radius / math.sin(math.radians(angle / 2)) - radius
    assert _apex_clearance(angle, angle) == pytest.approx(want, abs=0.06)


@pytest.mark.parametrize(("wedge_angle", "mask_angle"), [p for p in _WEDGES if p[0] != p[1]])
def test_a_mask_of_the_wrong_angle_leaves_the_edge_wrong(wedge_angle: float, mask_angle: float) -> None:
    """The negative control, and it has to fail in *both* directions.

    A mask too wide for its corner cuts past the faces and leaves a sliver of the original sharp
    edge, so the clearance collapses towards zero; one too narrow does not reach the faces and
    leaves the clearance short. Neither shows up in "does the cutter fit inside the solid", which
    a narrower mask always does -- which is why that was not the measurement chosen.
    """
    radius = 20.0
    correct = radius / math.sin(math.radians(wedge_angle / 2)) - radius
    assert _apex_clearance(wedge_angle, mask_angle) != pytest.approx(correct, abs=0.06)


def test_the_two_backends_build_the_same_angled_cutter() -> None:
    """The cutter goes through the facade, so the angle must not depend on who built it (PAR-5)."""
    with use_backend("csg"):
        on_csg = rounding_edge_mask(length=40, radius=12, angle=70).bounds()
    with use_backend("sdf"):
        on_sdf = rounding_edge_mask(length=40, radius=12, angle=70).bounds()
    assert on_csg.max_x == pytest.approx(on_sdf.max_x, abs=0.1)
    assert on_csg.size[2] == pytest.approx(on_sdf.size[2], abs=0.1)


# ── fillet, which used to refuse ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", ANGLES)
def test_fillet_builds_the_angle_it_used_to_refuse(angle: float) -> None:
    """`fillet(angle=120)` raised "only 90-degree edges are supported in this port" until T166."""
    built = fillet(length=50, radius=20, angle=angle, excess=0.1).bounds()
    mask = rounding_edge_mask(length=50, radius=20, angle=angle, excess=0.1).bounds()
    assert list(built.size) == pytest.approx(list(mask.size), abs=1e-9)
    assert list(built.center) == pytest.approx(list(mask.center), abs=1e-9)


# ── the refusals that remain ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("angle", [0.0, 180.0, -30.0, 200.0, 360.0])
@pytest.mark.parametrize(
    ("call", "param"),
    [
        (lambda a: rounding_edge_mask(length=10, radius=2, angle=a), "angle"),
        (lambda a: fillet(length=10, radius=2, angle=a), "angle"),
        (lambda a: mask2d_roundover(2, mask_angle=a), "mask_angle"),
    ],
    ids=["rounding_edge_mask", "fillet", "mask2d_roundover"],
)
def test_an_angle_that_is_not_an_edge_is_refused_naming_the_argument_the_caller_wrote(
    call: object, param: str, angle: float
) -> None:
    """0 and 180 are not edges, and the message must name the spelling the caller used (SPEC E-2).

    One quantity reached through three different argument names: a message naming `mask_angle` to
    somebody who wrote `angle=` is a message they cannot act on.
    """
    with pytest.raises(Bosl2ValueError) as caught:
        call(angle)  # type: ignore[operator]
    assert param in str(caught.value), f"the message does not name {param}: {caught.value}"
    assert str(angle) in str(caught.value) or f"{angle:g}" in str(caught.value)


def test_the_scan_no_longer_reports_the_angle() -> None:
    """The measurement that opened the task, closed -- asserted against the scan, not the signatures."""
    from docs._argcovgen import residue

    found = residue()
    assert "ang" not in found.get("masks.scad:rounding_edge_mask", [])
    assert not {"mask_angle", "flat_top"} & set(found.get("masks.scad:mask2d_roundover", []))
