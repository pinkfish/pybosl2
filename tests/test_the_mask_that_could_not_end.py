# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""T173 -- the mask that could not end (SPEC B2-1 / C-21 / B-3).

`rounding_edge_mask` could round an edge and taper the rounding along it, and it could not stop.
Its cut ran at full depth into whatever face the edge terminated at and left a step there, because
the six arguments that treat the cutter's own two ends -- `rounding`, `rounding1`, `rounding2`,
`chamfer`, `chamfer1`, `chamfer2` -- were the largest row left in `masks.scad`, and the same six
were the whole of `shapes3d.scad:fillet`'s row, since `fillet` is this function forwarded. Twelve
gaps, two rows, one feature.

**What an end treatment does is bend the rounded face towards the cutter's own axis.** Over the
last `rounding` of the cutter's length the face turns inwards, so the cut runs *out* as it reaches
the terminating face instead of stopping against it: the rounding of the vertical edge blends into
a rounding of the end face's own edge, which is what lets a masked edge meet a `cuboid(rounding=)`
or a `mask2d_roundover` applied with `edge_profile`. Measured end to end, through a real boolean,
the nearest material to the edge on the terminating face moves out from `r/sin(a/2) - r` to
`r/sin(a/2) - r + rounding`, exactly the treatment and nothing else.

**Around the arc that bend is a quarter torus about the cutter's axis.** Written as distance from
that axis against height, every point of a rounded end sits exactly `rounding` from
`(radius - rounding, length/2 - rounding)` -- to 1e-9 here -- and a chamfered end is the straight
line between the same two endpoints, passing `radius - chamfer/2` from the axis where the rounding
passes `radius - chamfer + chamfer*sqrt(3)/2`. A surface of revolution about the axis is not an
extrusion of any cross-section, which is why the treated cutter is built from its rulings as a
mesh, as upstream builds it, and the untreated one keeps the tapered extrusion it always had.

**The construction change is confined to calls that use the new arguments.** All eight cutters
captured from the pre-T173 tree come back identical to twelve decimals, and with no end treatment
the mesh reproduces the extrusion's own volume to 4e-7 -- the mesher's noise -- at every angle
tried. The one place the two constructions disagree is a *tapered* cutter, by 2.6% to 3.7%, and
the extrusion is the one in the wrong: it scales the excess skirt along with the rounding, so a
cutter tapering 8 to 3 clears its own faces by 0.0375 at the narrow end instead of the 0.1 it was
given. That is recorded in TASKS.md and not fixed here, because fixing it changes shipped output
for every tapered cutter and this task's six arguments do not.

**`flat`-spelling holes in upstream's own guard, found here (SPEC B-3).** Upstream asserts
`rounding` against `chamfer`, `rounding1` against `chamfer1` and `rounding2` against `chamfer2`,
and two of the four ways to ask for both get past all three: `rounding=2, chamfer1=1` and
`rounding=2, chamfer2=1` are accepted, the end takes both numbers, and `getarc` tests the chamfer
first -- so the rounding is silently dropped and the end is chamfered. Verified against real
BOSL2: the bottom ruling of `rounding_edge_mask(l=20, r=5, rounding=2, chamfer1=1)` comes back
with the two points of a chamfer of 1 while the top has the five of a rounding of 2. This port
checks the two numbers an end actually ends up with, which catches all four. It is the other way
round for `rounding1=0, chamfer1=2`: upstream counts arguments that are *defined* rather than
non-zero and refuses that, where zero rounding plainly means no rounding, and this port takes it.

**Against real BOSL2 v2.0.791** (tree ``8158a70535ac``), 16 parameter sets through OpenSCAD with
the module's own `pathlist` echoed: 13 agree ruling for ruling and point for point to 3.3e-6
relative, which is the six significant digits an echo carries. The other three differ by one
ruling and nothing else -- the floor-versus-ceiling fragment count T171 recorded, now visible in a
fourth profile; the end treatments' own point counts match upstream exactly, because they are new
and have no shipped output to keep, so they use upstream's `ceil(segs(r)/4) + 1`.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np
import pytest

from pybosl2 import Anchor, use_backend
from pybosl2._helpers import frag_count, quantup
from pybosl2.exceptions import Bosl2ValueError, UnsupportedByBackendError
from pybosl2.masking import _rounding_edge_mesh, _rounding_edge_rulings, rounding_edge_mask
from pybosl2.shapes3d import fillet
from pybosl2.solid import cuboid
from pybosl2.vnf import VNF

# The eight cutters captured from the tree as it stood before this task, by the volume the mesher
# gives them. Nothing here passes an end treatment, so every one of them must come back untouched.
_SHIPPED: dict[str, tuple[dict[str, float], float]] = {
    "plain": ({"length": 20, "radius": 5}, 137.516568024619),
    "acute": ({"length": 20, "radius": 5, "angle": 60}, 392.592026279254),
    "obtuse": ({"length": 20, "radius": 5, "angle": 120}, 50.337610349197),
    "growing": ({"length": 20, "radius1": 3, "radius2": 8}, 159.295327924278),
    "shrinking": ({"length": 20, "radius1": 8, "radius2": 3}, 159.295327924278),
    "deep excess": ({"length": 30, "radius": 6, "excess": 1.0}, 635.654115318671),
    "to a point": ({"length": 12, "radius1": 0, "radius2": 6}, 37.593882115207),
    "fine and obtuse": ({"length": 40, "radius": 10, "angle": 100, "fn": 32}, 649.816131328404),
}

_ANGLES = (45.0, 60.0, 90.0, 110.0, 140.0)
_FORMS: tuple[tuple[str, dict[str, float]], ...] = (
    ("rounding", {"rounding": 2.0}),
    ("chamfer", {"chamfer": 2.0}),
    ("bottom only", {"rounding1": 2.0}),
    ("top only", {"chamfer2": 2.0}),
    ("one of each", {"chamfer1": 1.0, "rounding2": 3.0}),
)


def _mesh(**kw: float) -> VNF:
    """Return the cutter as a mesh, which is how a 3-D cutter is measured here."""
    return VNF.from_solid(rounding_edge_mask(**kw))  # type: ignore[arg-type]


def _points(**kw: float) -> np.ndarray:
    """Return the cutter's vertices."""
    return np.asarray(_mesh(**kw).vertices, dtype=float)


def _axis(radius: float, angle: float) -> np.ndarray:
    """Return the XY point the cutter's rounded face is swept about: the arc's own centre."""
    return np.array([radius / math.tan(math.radians(angle) / 2.0), radius])


def _profile(radius: float, angle: float, **kw: float) -> np.ndarray:
    """Return the cutter's vertices as ``(distance from the axis, height)`` pairs.

    The frame an end treatment is actually built in: the rounded face is a surface of revolution
    about the cutter's axis, so in these two coordinates the whole of it is one curve, whatever
    the angle between the faces and wherever round the arc the point came from.
    """
    pts = _points(radius=radius, angle=angle, **kw)
    here = _axis(radius, angle)
    return np.column_stack([np.hypot(pts[:, 0] - here[0], pts[:, 1] - here[1]), pts[:, 2]])


def _unpaired(vnf: VNF) -> int:
    """Return how many of the mesh's directed edges have no partner running the other way."""
    seen: Counter[tuple[int, int]] = Counter()
    for face in vnf.faces:
        for a, b in zip(face, [*face[1:], face[0]], strict=True):
            seen[(a, b)] += 1
    return sum(1 for a, b in seen if (b, a) not in seen)


@pytest.mark.parametrize("name", list(_SHIPPED))
def test_every_cutter_that_shipped_is_unchanged_to_the_last_digit(name: str) -> None:
    """The branch is what keeps this true: no end treatment, no new construction.

    A cutter with square ends is still the tapered extrusion of one cross-section, so every call
    that could be made before this task comes back with the solid it came back with before --
    including the acute and obtuse angles T166 built, the taper, the deep excess, and the taper to
    a point. Captured from the tree as it stood at the merge of T172.
    """
    kw, volume = _SHIPPED[name]
    assert _mesh(**kw).volume() == pytest.approx(volume, abs=1e-9)


@pytest.mark.parametrize("name", list(_SHIPPED))
def test_asking_for_an_end_changes_that_cutter_and_nothing_else_does(name: str) -> None:
    """The other half of the pin: the new arguments have to actually do something.

    A pin that cannot move proves only that the test was written against the code. Every one of
    the eight moves once an end treatment is asked for, and the acute cutter moves most in
    proportion because an acute corner holds more material per unit of rounding.
    """
    kw, volume = _SHIPPED[name]
    treated = _mesh(**kw, rounding2=1.0)
    assert treated.volume() != pytest.approx(volume, abs=1e-6)


@pytest.mark.parametrize("angle", _ANGLES)
@pytest.mark.parametrize("rounding", [1.0, 2.0, 3.5])
def test_the_rounded_end_is_a_quarter_torus_about_the_cutters_own_axis(angle: float, rounding: float) -> None:
    """The defining measurement, and it is exact.

    In ``(distance from the axis, height)`` every point of the treated band is `rounding` from
    ``(radius - rounding, length/2 - rounding)``: a circle of the end rounding's own radius, swept
    about the cutter's axis. That is a quarter torus, which is the thing no extrusion of a 2-D
    cross-section can be, and the reason this form is built as a mesh.
    """
    radius, length = 5.0, 20.0
    prof = _profile(radius, angle, length=length, excess=0.1, fn=32, rounding2=rounding)
    top = length / 2.0
    band = prof[(prof[:, 1] > top - rounding - 1e-9) & (prof[:, 1] <= top + 1e-9) & (prof[:, 0] > 1e-6)]
    assert len(band) >= 8, "the treated band has to hold the arc, or nothing is being measured"
    centre = np.array([radius - rounding, top - rounding])
    assert np.hypot(band[:, 0] - centre[0], band[:, 1] - centre[1]) == pytest.approx(rounding, abs=1e-9)


@pytest.mark.parametrize("angle", _ANGLES)
@pytest.mark.parametrize("chamfer", [1.0, 2.0, 3.5])
def test_the_chamfered_end_is_the_straight_cut_between_the_rounding_s_two_endpoints(
    angle: float, chamfer: float
) -> None:
    """A chamfer reaches the same two points and takes the straight way between them.

    Which is what makes the pair meaningful: they agree about where the treatment starts on the
    face and where it ends on the end plane, and differ only in the path. In these coordinates the
    chamfer is two points and nothing between them.
    """
    radius, length = 5.0, 20.0
    prof = _profile(radius, angle, length=length, excess=0.1, fn=32, chamfer2=chamfer)
    top = length / 2.0
    band = prof[(prof[:, 1] > top - chamfer - 1e-9) & (prof[:, 1] <= top + 1e-9) & (prof[:, 0] > 1e-6)]
    corners = {(round(r, 6), round(z, 6)) for r, z in band}
    assert corners == {(round(radius, 6), round(top - chamfer, 6)), (round(radius - chamfer, 6), round(top, 6))}


@pytest.mark.parametrize("angle", _ANGLES)
def test_the_rounding_and_the_chamfer_part_company_between_those_two_points(angle: float) -> None:
    """Halfway up the treatment the two are a measurable distance apart.

    The arc stands ``radius - chamfer + chamfer*sqrt(3)/2`` from the axis there and the flat cut
    ``radius - chamfer/2`` -- 4.7320508 against 4.0 for a treatment of 2 on a radius of 5. Without
    this the two tests above would both pass on a cutter that drew one and called it the other,
    since they agree at the endpoints by construction.
    """
    radius, length, size = 5.0, 20.0, 2.0
    top, middle = length / 2.0, length / 2.0 - 1.0
    reach = {}
    for kind, kw in (("rounding", {"rounding2": size}), ("chamfer", {"chamfer2": size})):
        prof = _profile(radius, angle, length=length, excess=0.1, fn=32, **kw)
        band = prof[(prof[:, 1] > top - size - 1e-9) & (prof[:, 1] <= top + 1e-9) & (prof[:, 0] > 1e-6)]
        order = np.argsort(band[:, 1])
        reach[kind] = float(np.interp(middle, band[order, 1], band[order, 0]))
    # Read off the polygon, the rounding comes in 0.0097 short of its own curve: a chord between
    # two vertices undercuts the arc by one fragment's sagitta, which is the tolerance T172
    # settled on for the same reason. The gap being measured is 0.73, seventy times that.
    assert reach["rounding"] == pytest.approx(radius - size + size * math.sqrt(3) / 2, abs=0.02)
    assert reach["chamfer"] == pytest.approx(radius - size / 2.0, abs=1e-6)
    assert reach["rounding"] - reach["chamfer"] == pytest.approx(size * (math.sqrt(3) - 1) / 2, abs=0.02)


@pytest.mark.parametrize("angle", _ANGLES)
@pytest.mark.parametrize(("kind", "size"), [("rounding2", 1.0), ("rounding2", 3.0), ("chamfer2", 2.0)])
def test_the_rounded_face_stops_exactly_the_treatment_short_of_the_end(angle: float, kind: str, size: float) -> None:
    """Where the treatment begins: the full-radius face runs to ``length/2 - size`` and no higher.

    This is the measurement the name of the task is about. Before T173 the face ran to `length/2`
    at full radius whatever was asked for, because nothing could be asked for.
    """
    radius, length = 5.0, 20.0
    prof = _profile(radius, angle, length=length, excess=0.1, fn=32, **{kind: size})
    on_face = prof[np.abs(prof[:, 0] - radius) < 1e-9]
    assert on_face[:, 1].max() == pytest.approx(length / 2.0 - size, abs=1e-9)
    assert on_face[:, 1].min() == pytest.approx(-length / 2.0, abs=1e-9), "the untreated end is untouched"


@pytest.mark.parametrize("excess", [0.01, 0.1, 1.0])
def test_a_treated_end_runs_the_excess_past_its_own_end_plane_and_a_square_one_does_not(excess: float) -> None:
    """`excess` grows a second job when an end is treated, and upstream says so in one line.

    "The `excess` parameter will add extra length to the mask when you use these settings" -- the
    flat sides run `excess` beyond the end plane, so the cut still clears the terminating face at
    the point where the rounding has pulled the cutting face away from it. An untreated end keeps
    its square stop at `length/2`, which is what makes the anchor box stay put.
    """
    length = 20.0
    plain = _points(length=length, radius=5, excess=excess, fn=32)
    assert plain[:, 2].max() == pytest.approx(length / 2, abs=1e-9)
    assert plain[:, 2].min() == pytest.approx(-length / 2, abs=1e-9)
    treated = _points(length=length, radius=5, excess=excess, fn=32, rounding2=2.0)
    assert treated[:, 2].max() == pytest.approx(length / 2 + excess, abs=1e-9)
    assert treated[:, 2].min() == pytest.approx(-length / 2, abs=1e-9), "only the treated end grows"
    both = _points(length=length, radius=5, excess=excess, fn=32, rounding=2.0)
    assert both[:, 2].max() == pytest.approx(length / 2 + excess, abs=1e-9)
    assert both[:, 2].min() == pytest.approx(-length / 2 - excess, abs=1e-9)


def test_one_argument_sets_both_ends_and_a_numbered_one_overrides_that_end() -> None:
    """Upstream's `first_defined` chain, measured rather than read.

    `rounding=2` is `rounding1=2, rounding2=2`; `rounding=2, rounding2=4` leaves the bottom at 2
    and takes the top to 4. The measurement is where the full-radius face stops at each end, which
    is the treatment's own size, so each end can be read on its own.
    """
    radius, length = 5.0, 20.0

    def stops(**kw: float) -> tuple[float, float]:
        prof = _profile(radius, 90.0, length=length, excess=0.1, fn=32, **kw)
        face = prof[np.abs(prof[:, 0] - radius) < 1e-9]
        return float(length / 2 - face[:, 1].max()), float(face[:, 1].min() + length / 2)

    assert stops(rounding=2.0) == pytest.approx((2.0, 2.0), abs=1e-9)
    assert stops(rounding=2.0, rounding2=4.0) == pytest.approx((4.0, 2.0), abs=1e-9)
    assert stops(rounding=2.0, rounding1=0.0) == pytest.approx((2.0, 0.0), abs=1e-9)
    assert stops(rounding1=3.0) == pytest.approx((0.0, 3.0), abs=1e-9)
    assert stops(chamfer=1.5, chamfer1=3.0) == pytest.approx((1.5, 3.0), abs=1e-9)


def test_the_two_ends_are_independent_and_their_volumes_add() -> None:
    """Treating both ends costs exactly twice treating one, which is a strong structural check.

    A cutter of one radius is symmetric about its own middle, so the bottom treatment and the top
    treatment take the same volume and neither can reach the other while `2 * rounding < length`.
    They add to the last digit here: 130.0194 plain, 138.1525 with one end, 146.2857 with both.
    If the two ends shared a construction, or a treatment reached past the middle, this is where
    it would show.
    """
    base = {"length": 20.0, "radius": 5.0, "excess": 0.1, "fn": 32}
    plain = _mesh(**base).volume()
    one = _mesh(**base, rounding2=2.0).volume()
    other = _mesh(**base, rounding1=2.0).volume()
    both = _mesh(**base, rounding=2.0).volume()
    assert one == pytest.approx(other, abs=1e-9), "a cutter of one radius is symmetric"
    assert both - plain == pytest.approx(2.0 * (one - plain), abs=1e-6)


@pytest.mark.parametrize("size", [1.0, 2.0, 4.0])
@pytest.mark.parametrize("kind", ["rounding2", "chamfer2"])
def test_the_cut_runs_out_by_exactly_the_treatment_at_the_face_it_stops_at(kind: str, size: float) -> None:
    """End to end, through a real boolean, which is the only place the point of this is visible.

    Round a 90-degree edge of a cube with radius `r` and the nearest remaining material to that
    edge sits ``r/sin(45) - r`` away, at every height including the top face -- the cut arrives at
    the top at full depth and leaves a step. With an end treatment of `size` the clearance at the
    top face is ``r/sin(45) - r + size``: the cut has run out by exactly the treatment, which is
    what blends it into the face. A rounding and a chamfer of the same size agree here and differ
    in between, as the cross-section tests show.

    **The relation has a ceiling, which the sizes here stay under.** The treatment pulls the
    rounded face in towards the axis, and the section closes from the face's end back to the
    skirt; once ``radius/sin(a/2) - radius + size`` passes ``radius/tan(a/2)`` it is that closing
    run and not the arc that stands nearest the edge, so the clearance stops following the
    treatment and sticks at `radius`. For a radius of 8 on a right angle the turn is at 4.686,
    and a treatment past it blends nothing -- it cuts a flat.
    """
    radius, side = 8.0, 40.0
    corner = Anchor.LEFT + Anchor.FRONT + Anchor.BOTTOM
    block = cuboid([side, side, side], anchor=corner)
    cut = block - rounding_edge_mask(length=side, radius=radius, anchor=Anchor.BOTTOM, fn=64, **{kind: size})
    pts = np.asarray(VNF.from_solid(cut).vertices, dtype=float)
    top = pts[np.abs(pts[:, 2] - side) < 1e-6]
    plain = radius / math.sin(math.radians(45)) - radius
    assert float(np.hypot(top[:, 0], top[:, 1]).min()) == pytest.approx(plain + size, abs=1e-4)


def test_a_square_end_leaves_the_cut_running_into_the_face_at_full_depth() -> None:
    """The negative control for the measurement above, and the defect this task closed.

    Without an end treatment the clearance at the terminating face is the same
    ``r/sin(45) - r`` the cut has at every other height: the rounding arrives at full depth and
    stops dead. Every cutter this function could build before T173 did this.
    """
    radius, side = 8.0, 40.0
    corner = Anchor.LEFT + Anchor.FRONT + Anchor.BOTTOM
    block = cuboid([side, side, side], anchor=corner)
    cut = block - rounding_edge_mask(length=side, radius=radius, anchor=Anchor.BOTTOM, fn=64)
    pts = np.asarray(VNF.from_solid(cut).vertices, dtype=float)
    top = pts[np.abs(pts[:, 2] - side) < 1e-6]
    plain = radius / math.sin(math.radians(45)) - radius
    assert float(np.hypot(top[:, 0], top[:, 1]).min()) == pytest.approx(plain, abs=1e-4)


@pytest.mark.parametrize("angle", _ANGLES)
@pytest.mark.parametrize(("name", "kw"), _FORMS)
def test_every_treated_cutter_is_a_closed_mesh(angle: float, name: str, kw: dict[str, float]) -> None:
    """Watertight, and welded -- which it was not when the rulings were first assembled.

    Every ruling but the first and the last runs out to the *same* corner point, so that point
    arrives once per ruling and :meth:`VNF.vertex_array`, which welds twins only within a row
    (that is the loft idiom T154 gave it), leaves each face at the end planes holding its own
    copy. The surface closed geometrically and not topologically: 26 unpaired directed edges on a
    cutter whose volume was already right, which is the kind of defect a volume check cannot see.
    Upstream leaves the merge to OpenSCAD; `_weld_coincident` does it here.
    """
    vnf = _mesh(length=20.0, radius=5.0, angle=angle, excess=0.1, fn=32, **kw)
    assert vnf.is_watertight(), f"{name} at {angle} degrees is not closed"
    assert _unpaired(vnf) == 0
    assert vnf.volume() > 0


def test_the_weld_is_what_closes_it_and_the_volume_cannot_tell() -> None:
    """Named separately because it is the one defect here that measuring volume would have missed.

    The same rulings, assembled without the weld: the volume agrees to twelve decimals with the
    welded mesh and the surface has 26 edges with no partner. A mesh can be geometrically right
    and still not be a solid, and `is_watertight` is the question that notices.
    """
    from pybosl2.caps import CapType
    from pybosl2.masking import _weld_coincident
    from pybosl2.path3d import Path3D

    rulings = _rounding_edge_rulings((5.0, 5.0), ((2.0, 0.0), (2.0, 0.0)), 20.0, 90.0, 0.1, (9, 5, 5))
    raw = VNF.vertex_array([Path3D(r) for r in rulings], caps=CapType.BUTT, col_wrap=True)
    raw = raw if raw.volume() > 0 else raw.reverse()
    welded = _weld_coincident(raw)
    assert _unpaired(raw) == 26
    assert not raw.is_watertight()
    assert _unpaired(welded) == 0
    assert welded.is_watertight()
    assert welded.volume() == pytest.approx(raw.volume(), abs=1e-12)


@pytest.mark.parametrize("angle", _ANGLES)
def test_with_square_ends_the_mesh_and_the_extrusion_are_the_same_cutter(angle: float) -> None:
    """The two constructions have to agree where they overlap, or the branch hides a change.

    Built both ways with no end treatment, a cutter of one radius comes out with the same volume
    to 4e-7 -- the mesher's own noise on a solid of this size -- at every angle tried. That is
    what licenses the branch: the extrusion is kept for shipped calls not because the mesh would
    be wrong but because there is no reason to re-tessellate what already works.
    """
    extruded = _mesh(length=20.0, radius=5.0, angle=angle, excess=0.1, fn=32).volume()
    meshed = VNF.from_solid(
        _rounding_edge_mesh((5.0, 5.0), ((0.0, 0.0), (0.0, 0.0)), 20.0, angle, 0.1, (32, None, None))
    ).volume()
    assert meshed == pytest.approx(extruded, abs=1e-5)


@pytest.mark.parametrize(
    ("radius1", "radius2", "angle", "gap"),
    [
        (2.0, 9.0, 45.0, 0.0186),
        (3.0, 8.0, 70.0, 0.0256),
        (3.0, 8.0, 90.0, 0.0375),
        (8.0, 3.0, 120.0, 0.0735),
        (9.0, 2.0, 140.0, 0.1388),
    ],
)
def test_the_taper_is_the_one_place_the_two_constructions_disagree(
    radius1: float, radius2: float, angle: float, gap: float
) -> None:
    """Found and not fixed, pinned so it cannot be lost: the extrusion scales the excess skirt.

    A tapered cutter is extruded by scaling its whole cross-section, excess skirt included, so a
    cutter tapering 8 to 3 clears its faces by ``0.1 * 3/8 = 0.0375`` at the narrow end instead of
    the 0.1 it was given -- and clearing the face is the only thing the excess is for. Upstream
    holds the excess constant and the mesh here follows upstream, which is why the two differ on a
    taper and not at all on a cutter of one radius. The gap grows with the angle between the faces
    -- 1.9% at 45 degrees, 3.7% at a right angle, 13.9% at 140 -- because an obtuse cutter has
    less section for the skirt to be a share of.

    Fixing it changes shipped output for every tapered cutter, which is a task of its own; what
    this asserts is that the gap is real, that it is in the direction described, and that the mesh
    is the larger of the two because it keeps the full skirt at both ends.
    """
    extruded = _mesh(length=20.0, radius1=radius1, radius2=radius2, angle=angle, excess=0.1, fn=32).volume()
    meshed = VNF.from_solid(
        _rounding_edge_mesh((radius1, radius2), ((0.0, 0.0), (0.0, 0.0)), 20.0, angle, 0.1, (32, None, None))
    ).volume()
    assert meshed > extruded
    assert (meshed - extruded) / extruded == pytest.approx(gap, abs=0.0005)


@pytest.mark.parametrize(("name", "kw"), _FORMS)
def test_fillet_carries_all_six_through(name: str, kw: dict[str, float]) -> None:
    """`fillet` is this cutter forwarded, which is why one row of six closed two rows of six.

    The scan reports the arguments a callable declares, so `shapes3d.scad:fillet` carried its own
    copy of the same six names; building them once closes both. Measured rather than read off the
    forward, because a forward that drops an argument looks exactly like a forward that keeps it.
    """
    through = fillet(length=20.0, radius=5.0, angle=90.0, excess=0.1, fn=32, **kw)  # type: ignore[arg-type]
    direct = rounding_edge_mask(length=20.0, radius=5.0, angle=90.0, excess=0.1, fn=32, **kw)  # type: ignore[arg-type]
    assert VNF.from_solid(through).volume() == pytest.approx(VNF.from_solid(direct).volume(), abs=1e-9), name
    assert VNF.from_solid(through).volume() != pytest.approx(
        VNF.from_solid(fillet(length=20.0, radius=5.0, angle=90.0, excess=0.1, fn=32)).volume(), abs=1e-6
    ), f"{name} made no difference through the forward"


@pytest.mark.parametrize(
    ("kw", "wanted"),
    [
        ({"rounding": 2.0, "chamfer": 1.0}, "both land on the bottom end"),
        ({"rounding1": 2.0, "chamfer1": 1.0}, "both land on the bottom end"),
        ({"rounding2": 2.0, "chamfer2": 1.0}, "both land on the top end"),
        ({"rounding": 2.0, "chamfer1": 1.0}, "both land on the bottom end"),
        ({"rounding": 2.0, "chamfer2": 1.0}, "both land on the top end"),
        ({"chamfer": 2.0, "rounding1": 1.0}, "both land on the bottom end"),
        ({"rounding": -1.0}, "rounding must be zero or more"),
        ({"chamfer": -1.0}, "chamfer must be zero or more"),
        ({"rounding1": -2.0}, "rounding1 must be zero or more"),
        ({"chamfer2": -0.5}, "chamfer2 must be zero or more"),
    ],
)
def test_a_contradictory_or_negative_end_is_refused_naming_the_arguments_written(
    kw: dict[str, float], wanted: str
) -> None:
    """Every refusal names the spelling the caller used, not the one it resolved to (SPEC E-2).

    The first three are upstream's own three asserts. The next three are the holes in them: an end
    reached by one spelling of a rounding and another spelling of a chamfer gets past all three
    upstream guards, takes both numbers, and is chamfered -- the rounding dropped without a word
    (SPEC B-3). The last four are upstream's non-negative assert, which fires under one message
    naming all four arguments whichever one was wrong; here the message names the one that was.
    """
    with pytest.raises(Bosl2ValueError, match=wanted):
        rounding_edge_mask(length=20.0, radius=5.0, **kw)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "kw",
    [
        {"rounding1": 0.0, "chamfer1": 2.0},
        {"rounding": 0.0, "chamfer": 2.0},
        {"rounding": 2.0, "chamfer2": 0.0},
        {"rounding": 0.0, "chamfer": 0.0},
        {"rounding": 0.0},
    ],
)
def test_a_zero_treatment_beside_a_real_one_is_not_a_contradiction(kw: dict[str, float]) -> None:
    """Upstream refuses these and this port takes them, which is the one place it is more liberal.

    Its guard counts arguments that are *defined* rather than ones that ask for anything, so
    `rounding1=0, chamfer1=2` -- plainly "no rounding at this end, chamfer it instead" -- is
    refused with "Cannot give both rounding1 and chamfer1". Zero is how this port's own masks spell
    "none" everywhere else, so it is read that way here, and an end with a zero rounding and a real
    chamfer gets the chamfer.
    """
    built = rounding_edge_mask(length=20.0, radius=5.0, excess=0.1, fn=32, **kw)  # type: ignore[arg-type]
    assert VNF.from_solid(built).volume() > 0


def test_a_zero_treatment_builds_the_cutter_with_square_ends() -> None:
    """And it has to come back down the shipped path, not the mesh one: zero is no treatment."""
    zeroed = _mesh(length=20.0, radius=5.0, excess=0.1, fn=32, rounding=0.0, chamfer=0.0)
    plain = _mesh(length=20.0, radius=5.0, excess=0.1, fn=32)
    assert zeroed.volume() == pytest.approx(plain.volume(), abs=1e-12)
    assert len(zeroed.vertices) == len(plain.vertices)


def test_the_end_treatment_needs_a_backend_that_can_build_a_concave_mesh() -> None:
    """The cost of the construction, refused under its own name rather than quietly approximated.

    An SDF polyhedron is the intersection of its faces' half-spaces, so it can only be convex, and
    a rounding-edge cutter is not. The plain cutter still builds on either backend, because that
    one is still an extrusion -- so what the field backend loses is the end treatment, not the
    function (SPEC B-4, B-9).
    """
    with use_backend("sdf"):
        plain = rounding_edge_mask(length=20.0, radius=5.0, excess=0.1).bounds()
        assert plain.size[2] == pytest.approx(20.0, abs=0.1)
        assert plain.max_x == pytest.approx(5.0, abs=0.1)
        with pytest.raises(UnsupportedByBackendError, match="non-convex"):
            rounding_edge_mask(length=20.0, radius=5.0, rounding2=2.0)


@pytest.mark.parametrize("angle", _ANGLES)
@pytest.mark.parametrize("fn", [18, 22, 26, 30])
def test_the_end_arcs_are_cut_at_upstreams_own_fragment_count(angle: float, fn: int) -> None:
    """A rounding gets ``ceil(segs(r)/4) + 1`` points, counted off the cutter that was built.

    Upstream's count exactly, rather than the floor this port uses for a mask's own cross-section:
    that floor is there to keep output that already shipped (T171), and an end treatment has none
    to keep. The count does not follow the angle between the faces -- the treatment is a quarter
    turn whatever the corner is -- which is the difference between this and the cross-section,
    whose own sweep is `180 - angle`.

    **The fragment counts here are the ones where the two rules disagree.** This test first asked
    `_rounding_edge_rulings` for a count it had worked out itself, so the one thing it was named
    for -- which rule the cutter is built by -- was the one thing it could not see: swapping the
    ceiling for the floor left all 156 tests in this file passing. T172 found the same blind spot
    in the same place. It now counts the distinct heights in the treated band of a cutter built
    through the public function, at fragment counts that are not multiples of four.
    """
    rounding, radius, length = 2.0, 5.0, 20.0
    want = math.ceil(frag_count(rounding, fn, None, None) / 4) + 1
    assert want != int(frag_count(rounding, fn, None, None) / 4) + 1, "this fn would not tell the two apart"
    prof = _profile(radius, angle, length=length, excess=0.1, fn=fn, rounding2=rounding)
    band = prof[(prof[:, 1] > length / 2 - rounding - 1e-9) & (prof[:, 1] <= length / 2 + 1e-9) & (prof[:, 0] > 1e-6)]
    assert len(np.unique(band[:, 1].round(6))) == want
    # and the cross-section is still cut by the port's own rule, which is the floor of its share
    across = max(1, int(quantup(frag_count(radius, fn, None, None), 4) * (180.0 - angle) / 360.0)) + 1
    assert (
        len(
            _rounding_edge_rulings(
                (radius, radius), ((rounding, 0.0), (0.0, 0.0)), length, angle, 0.1, (across, want, 1)
            )
        )
        == across
    )


# Three rulings of `rounding_edge_mask(l=20, r1=3, r2=8, rounding=2, $fn=24)` as real BOSL2
# v2.0.791 echoes them: the first, the one on the bisector, and the last. Five decimals is what an
# OpenSCAD echo carries. This is the one case that pins the *shear* -- see the test below.
_UPSTREAM_TAPER: dict[int, list[list[float]]] = {
    0: [
        [-0.01000, 3.00000, -10.01000],
        [2.00000, 2.99750, -10.01000],
        [2.00000, 3.00000, -10.00000],
        [1.48236, 3.01704, -9.93185],
        [1.00000, 3.06699, -9.73205],
        [0.58579, 3.14645, -9.41421],
        [0.26795, 3.25000, -9.00000],
        [0.06815, 3.37059, -8.51764],
        [0.00000, 3.50000, -8.00000],
        [0.00000, 7.50000, 8.00000],
        [0.06815, 7.62941, 8.51764],
        [0.26795, 7.75000, 9.00000],
        [0.58579, 7.85355, 9.41421],
        [1.00000, 7.93301, 9.73205],
        [1.48236, 7.98296, 9.93185],
        [2.00000, 8.00000, 10.00000],
        [2.00000, 8.00250, 10.01000],
        [-0.01000, 8.00000, 10.01000],
    ],
    3: [
        [-0.01000, -0.01000, -10.01000],
        [2.44690, 2.44690, -10.01000],
        [2.44690, 2.44690, -10.00000],
        [2.05744, 2.05744, -9.92266],
        [1.69810, 1.69810, -9.69664],
        [1.39666, 1.39666, -9.33940],
        [1.17645, 1.17645, -8.87858],
        [1.05449, 1.05449, -8.34981],
        [1.04021, 1.04021, -7.79399],
        [2.21178, 2.21178, 8.20601],
        [2.28893, 2.28893, 8.68164],
        [2.44523, 2.44523, 9.11669],
        [2.67138, 2.67138, 9.48526],
        [2.95390, 2.95390, 9.76541],
        [3.27599, 3.27599, 9.94047],
        [3.61848, 3.61848, 10.00000],
        [3.61848, 3.61848, 10.01000],
        [-0.01000, -0.01000, 10.01000],
    ],
    6: [
        [3.00000, -0.01000, -10.01000],
        [2.99750, 2.00000, -10.01000],
        [3.00000, 2.00000, -10.00000],
        [3.01704, 1.48236, -9.93185],
        [3.06699, 1.00000, -9.73205],
        [3.14645, 0.58579, -9.41421],
        [3.25000, 0.26795, -9.00000],
        [3.37059, 0.06815, -8.51764],
        [3.50000, 0.00000, -8.00000],
        [7.50000, 0.00000, 8.00000],
        [7.62941, 0.06815, 8.51764],
        [7.75000, 0.26795, 9.00000],
        [7.85355, 0.58579, 9.41421],
        [7.93301, 1.00000, 9.73205],
        [7.98296, 1.48236, 9.93185],
        [8.00000, 2.00000, 10.00000],
        [8.00250, 2.00000, 10.01000],
        [8.00000, -0.01000, 10.01000],
    ],
}


@pytest.mark.parametrize("index", sorted(_UPSTREAM_TAPER))
def test_a_tapered_end_treatment_matches_real_bosl2_point_for_point(index: int) -> None:
    """The shear, which nothing else here can see, pinned against upstream's own numbers.

    An end treatment is a plain 2-D fillet between the face and the end plane -- in the *vertical*
    plane through the ruling and the axis. On a cutter of one radius that is the plane the ruling
    actually lies in and the construction stops there, which is why every other test in this file
    would pass on an implementation that stopped there too. On a tapered cutter the face is sloped,
    so the arc has to be sheared onto the plane through *both* ruling points and the axis, and the
    effect is plain in the numbers: ruling 3 of this cutter has its bottom treatment running from
    z=-10 to z=-7.794, which is 2.206 for a rounding of 2, because the arc leans with the face.

    Read off real BOSL2 v2.0.791 under OpenSCAD, `$fn=24`, five decimals of echo.
    """
    rulings = _rounding_edge_rulings((3.0, 8.0), ((2.0, 0.0), (2.0, 0.0)), 20.0, 90.0, 0.01, (7, 7, 7))
    assert len(rulings) == 7
    got = np.asarray(rulings[index], dtype=float)
    assert got == pytest.approx(np.asarray(_UPSTREAM_TAPER[index], dtype=float), abs=1e-5)


def test_the_leaning_arc_is_what_a_vertical_one_would_get_wrong() -> None:
    """The negative control for the shear, stated as a measurement rather than a pin.

    An arc built in the vertical plane and left there spans exactly `rounding` in height, because
    that is what a quarter turn of radius `rounding` between a vertical face and a horizontal end
    does. Sheared onto the ruling's own plane it spans more, and the figure is specific: 2.206 for
    a rounding of 2 on a cutter tapering 3 to 8 over a length of 20 at a right angle. A cutter of
    one radius has no lean and spans exactly 2, which is the other half of the check -- so this
    separates the two constructions on the port's own numbers, with no reference to upstream's.
    """
    rounding, count = 2.0, 7
    tapered = _rounding_edge_rulings((3.0, 8.0), ((rounding, 0.0), (0.0, 0.0)), 20.0, 90.0, 0.01, (count, count, 1))
    # index 0 is the skirt and index 1 the excess point above it; the arc itself is what follows.
    arc = np.asarray(tapered[3], dtype=float)[2 : 2 + count]
    span = float(arc[:, 2].max() - arc[:, 2].min())
    assert span == pytest.approx(2.20601, abs=1e-5)
    assert span > rounding, "a treatment left in the vertical plane spans exactly the rounding"
    straight = _rounding_edge_rulings((5.0, 5.0), ((rounding, 0.0), (0.0, 0.0)), 20.0, 90.0, 0.01, (count, count, 1))
    flat = np.asarray(straight[3], dtype=float)[2 : 2 + count]
    assert float(flat[:, 2].max() - flat[:, 2].min()) == pytest.approx(rounding, abs=1e-9)


def test_both_rows_closed_in_the_argument_scan() -> None:
    """Twelve gaps across two rows, and they were one feature: `fillet` forwards to the mask.

    `masks.scad:rounding_edge_mask` was the largest row left in the file after T172 and
    `shapes3d.scad:fillet` held the same six names, so the scan had already written down that the
    two were one gap. The project-wide totals this moved live in
    `test_the_callables_the_scan_cannot_see.py`, which carries their history.
    """
    from docs._argcovgen import residue

    found = residue()
    assert "masks.scad:rounding_edge_mask" not in found
    assert "shapes3d.scad:fillet" not in found
