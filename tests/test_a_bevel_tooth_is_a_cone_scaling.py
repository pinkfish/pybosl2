# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""What a bevel tooth actually is, and what that costs (T156, SPEC S-46a, E-8).

T155 measured why `BevelGear` and `WormGear` have no SDF form and recorded the route that would
close them: *"one loft per tooth, between planar sections, unioned -- a loft whose sections lie in
arbitrary planes, and `teeth` times the field."* **This file measures that route, and it is priced
wrong in both directions.**

*Cheaper than recorded, because the `teeth` lofts are not needed.* Written in coordinates centred
on the cone apex, a ring is not `teeth` transformed profiles at all -- it is **one** fixed planar
profile under `u(v) * zrot(theta(v))`, repeated `teeth` times by a plain turn about Z. Checked
against the part's own transform chain over six argument sets at **7e-15**. So the azimuth folds
modulo `360/teeth` and one profile test serves every tooth: `teeth` leaves the cost entirely, and
`slices` with it, since the two-parameter motion is smooth and the ring stack is its tessellation
(SPEC B-9).

*Dearer than recorded, because what is left is not an algebraic solve.* The sections of one tooth
are planar, as T155 said, but consecutive ones are not parallel -- 1.36 degrees apart on a bevel
gear and 6.00 on a worm gear -- so the station a loft field needs is not the pencil ratio between
the two bounding planes. Keying it there is an approximation: a median of 0.0001-0.09mm, better
than the 0.55mm sphere route T155 rejected, but on `mod=2, teeth=12, pitch_angle=60` a **p95 of
1.59mm**, because that slab's two section planes meet *inside* the slab. Three further facts say
the slab is not a polyhedron either: its side faces stand 0.04-1.41mm out of plane, the sections
are not scalings about any common point (residual up to 1.03mm), and a tooth section carries
exactly two reflex corners, where each flank meets the root land.

With the structure known, membership is **one scalar equation** -- `n . zrot(-theta(u)) X = u * d`
for the fixed profile's own plane `(n, d)` -- and `theta(u)` is closed form, from the law of
cosines on the cutter circle. It is still transcendental in `u`, because `theta(u)` enters inside
a cosine. **The spiral is the whole obstacle**: `theta` swings 14.47 degrees across the default
gear's face width, and were it constant the field would be exact, cheap, and per *gear* rather
than per tooth.

So the refusal stands, on a reason that is now characterised rather than estimated, and E-8's
second clause -- record the limit where no check is possible -- is what this file discharges.
See `tests/test_the_gear_ring_is_not_a_section.py` for the measurements it builds on.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np
import pytest
from test_the_gear_ring_is_not_a_section import _out_of_plane, _rings

if TYPE_CHECKING:
    from numpy.typing import NDArray

from pybosl2.caps import CapType
from pybosl2.parts.gears import (
    BevelGear,
    WormGear,
    _circular_pitch,
    _law_of_cosines,
    _opp_ang_to_hyp,
    _pitch_radius,
    _polar_xy,
    _root_radius_basic,
    _simple_tooth,
)
from pybosl2.path3d import Path3D
from pybosl2.vnf import VNF

#: Argument sets, with the tooth count each carries. The same six as T155, so the two files'
#: numbers are comparable, plus the steep cone that is the one the recorded route fails on.
CASES: list[tuple[dict[str, float], int]] = [
    ({"mod": 5, "teeth": 20}, 20),
    ({"mod": 5, "teeth": 30, "pitch_angle": 30}, 30),
    ({"mod": 2, "teeth": 12, "pitch_angle": 60}, 12),
    ({"mod": 5, "teeth": 20, "spiral_angle": 0}, 20),
    ({"mod": 5, "teeth": 20, "slices": 12}, 20),
    ({"mod": 3, "teeth": 40, "face_width": 20}, 40),
]
IDS = ["default", "30deg", "60deg-small", "straight", "12-slices", "40-teeth"]

#: Building a gear means meshing it, so the ring stacks are read once and shared.
_RING_CACHE: dict[str, list[NDArray[np.float64]]] = {}


def _cached_rings(part: object, kwargs: dict[str, float]) -> list[NDArray[np.float64]]:
    """Return the ring stack for one argument set, building it at most once per session."""
    key = f"{getattr(part, '__name__', part)}:{sorted(kwargs.items())}"
    if key not in _RING_CACHE:
        _RING_CACHE[key] = _rings(part, **kwargs)
    return _RING_CACHE[key]


class _Bevel:
    """The bevel gear's own geometry, re-derived from its arguments rather than read off the mesh.

    The point of this file is to check a claim about the *shape*, so the claim is rebuilt from the
    published arguments and compared against what the part builds. Reading the numbers back out of
    the mesh would only check the mesh against itself.
    """

    def __init__(
        self,
        teeth: int,
        mod: float = 5,
        pitch_angle: float = 45,
        face_width: float | None = None,
        pressure_angle: float = 20,
        cutter_radius: float = 30,
        spiral_angle: float = 35,
        slices: int = 5,
    ) -> None:
        circular = _circular_pitch(None, mod, None, None)
        self.teeth = teeth
        self.slices = 1 if cutter_radius == 0 else slices
        self.pitch_angle = math.radians(pitch_angle)
        pitch_radius = _pitch_radius(circular, teeth)
        root = _root_radius_basic(circular, teeth, None, False, 0, 0)
        self.pitchoff = (pitch_radius - root) * math.sin(self.pitch_angle)
        self.pitch_radius = pitch_radius
        self.ocone = _opp_ang_to_hyp(pitch_radius, pitch_angle)
        icone = self.ocone - (circular if face_width is None else face_width)
        self.cutter = 1000 if cutter_radius == 0 else cutter_radius
        self.centre = np.array([0.0, (icone + self.ocone) / 2]) + _polar_xy(self.cutter, 180 + spiral_angle)
        self.ncp = float(np.linalg.norm(self.centre))
        self.centre_angle = math.degrees(math.atan2(self.centre[1], self.centre[0]))
        self.start = self.centre_angle - (180 - _law_of_cosines(self.cutter, self.ncp, self.ocone))
        self.end = self.centre_angle - (180 - _law_of_cosines(self.cutter, self.ncp, icone))
        #: The apex of the pitch cone, derived (not fitted): see T155's `_apex_height`.
        self.apex = pitch_radius / math.tan(self.pitch_angle) + self.pitchoff
        #: The flat outline the part itself extrudes, kept so the comparison uses the same points.
        profile = _simple_tooth(circular, teeth, pressure_angle, None, 0.0, False, center=True)
        self.flat = [[x, y, 0.0] for x, y in profile]
        #: The one fixed planar profile the whole gear is made of, in apex coordinates.
        self.profile = np.array(
            [
                [
                    q1,
                    q2 * math.cos(self.pitch_angle) + pitch_radius,
                    q2 * math.sin(self.pitch_angle) - pitch_radius / math.tan(self.pitch_angle),
                ]
                for q1, q2 in profile
            ]
        )

    def station(self, fraction: float) -> tuple[float, float]:
        """Return `(u, theta)` -- the scale about the apex and the turn about Z -- at a station."""
        point = self.centre + _polar_xy(self.cutter, self.start + (self.end - self.start) * fraction)
        scale = float(np.linalg.norm(point)) / self.ocone
        turn = (math.degrees(math.atan2(point[1], point[0])) - 90) / math.sin(self.pitch_angle)
        return scale, turn

    def turn_from_scale(self, scale: float) -> float:
        """Return `theta` from `u` alone, in closed form -- the step that needs no mesh and no fit.

        The station's distance from the gear centre is `u * ocone`, and the cutter arc is a circle
        of known radius about a known centre, so the law of cosines gives the arc's own angle and
        with it the station point. This is what makes the remaining solve *one* equation in `u`.
        """
        distance = scale * self.ocone
        cosine = (self.cutter**2 + self.ncp**2 - distance**2) / (2 * self.cutter * self.ncp)
        arc = self.centre_angle - 180 + math.degrees(math.acos(float(np.clip(cosine, -1.0, 1.0))))
        point = self.centre + _polar_xy(self.cutter, arc)
        return (math.degrees(math.atan2(point[1], point[0])) - 90) / math.sin(self.pitch_angle)

    def ring(self, fraction: float) -> NDArray[np.float64]:
        """Return one tooth's section at a station, as the claim says it is built."""
        scale, turn = self.station(fraction)
        cosine, sine = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        about_z = np.array([[cosine, -sine, 0.0], [sine, cosine, 0.0], [0.0, 0.0, 1.0]])
        return np.asarray(scale * (self.profile @ about_z.T), dtype=float)


def _plane(points: NDArray[np.float64]) -> tuple[NDArray[np.float64], float]:
    """Return the unit normal and offset of a point set's best-fit plane."""
    centre = points.mean(axis=0)
    normal = np.linalg.svd(points - centre)[2][2]
    if normal[2] < 0:
        normal = -normal
    return normal, float(np.dot(normal, centre))


def _pencil_error(rings: list[NDArray[np.float64]], face: int) -> tuple[float, float, float]:
    """Return median, p95 and worst error of keying a tooth's loft on its section-plane pencil.

    A loft field recovers the station from the point. For sections at *heights* that is exact --
    the station is linear in `z`. For sections in tilted planes the natural reading is the pencil
    ratio between the two bounding planes, and that is a reparametrisation of the ruling, not the
    ruling: it agrees only where the two planes stand the same distance apart at both ends of a
    rib. This measures the gap at points known to be on the surface.
    """
    errors: list[float] = []
    for index in range(len(rings) - 1):
        lower, upper = rings[index][:face], rings[index + 1][:face]
        low_normal, low_offset = _plane(lower)
        high_normal, high_offset = _plane(upper)
        middle = 0.5 * (lower.mean(axis=0) + upper.mean(axis=0))
        low_sign = math.copysign(1.0, float(np.dot(low_normal, middle)) - low_offset)
        high_sign = math.copysign(1.0, float(np.dot(high_normal, middle)) - high_offset)
        for rib in range(face):
            segment = upper[rib] - lower[rib]
            length = float(np.linalg.norm(segment))
            if length < 1e-12:
                continue
            for true in np.linspace(0.05, 0.95, 19):
                point = lower[rib] + true * segment
                below = low_sign * (float(np.dot(low_normal, point)) - low_offset)
                above = high_sign * (float(np.dot(high_normal, point)) - high_offset)
                errors.append(abs(below / (below + above) - true) * length)
    array = np.array(errors)
    return float(np.median(array)), float(np.percentile(array, 95)), float(array.max())


def _volume(mesh: VNF) -> float:
    """Return a closed VNF's volume by the divergence theorem."""
    points = np.asarray(mesh.vertices, dtype=float)
    total = 0.0
    for face in mesh.faces:
        for corner in range(1, len(face) - 1):
            total += float(np.dot(points[face[0]], np.cross(points[face[corner]], points[face[corner + 1]])))
    return abs(total) / 6.0


def _loft(sections: list[NDArray[np.float64]]) -> VNF:
    """Return the skin of a stack of corresponding rings, closed at both ends."""
    return VNF.vertex_array(
        [Path3D([[float(c) for c in point] for point in section]) for section in sections],
        caps=CapType.BUTT,
        col_wrap=True,
    )


@pytest.mark.parametrize(("kwargs", "teeth"), CASES, ids=IDS)
def test_a_bevel_tooth_is_one_profile_scaled_about_the_apex_and_turned(kwargs: dict[str, float], teeth: int) -> None:
    """The structural claim, against the part's own transform chain: exact, not approximate.

    T155 described a ring as "`teeth` copies of a flat profile, each carried by its own
    transform". That is true and it is not the cheapest true description. Every one of those
    transforms is `u * zrot(theta)` about the cone apex applied to **one** profile, so the whole
    gear is a one-parameter motion of a single planar region, turned `teeth` times.
    """
    _ = teeth
    from pybosl2.parts.gears import _apply, _m_back, _m_scale, _m_up, _m_xrot, _m_zrot

    bevel = _Bevel(**kwargs)  # type: ignore[arg-type]
    worst = 0.0
    for step in range(bevel.slices + 1):
        fraction = step / bevel.slices
        scale, turn = bevel.station(fraction)
        # The part's own chain, written out from its own parameters -- `pitchoff` and not the apex,
        # so that the apex appears on one side of the comparison only and has to be right.
        chain = (
            _m_up((1 - scale) * bevel.pitch_radius / math.tan(bevel.pitch_angle))
            @ _m_up(bevel.pitchoff)
            @ _m_zrot(turn)
            @ _m_back(scale * bevel.pitch_radius)
            @ _m_xrot(math.degrees(bevel.pitch_angle))
            @ _m_scale(scale)
        )
        built = np.asarray(_apply(chain, bevel.flat), dtype=float) - np.array([0.0, 0.0, bevel.apex])
        worst = max(worst, float(np.abs(bevel.ring(fraction) - built).max()))
    assert worst < 1e-9, (
        f"a tooth section is not `u * zrot(theta)` of one profile about the apex after all -- "
        f"worst departure {worst:.3e}mm. The refusal's cost rests on this, because it is what "
        f"takes `teeth` out of the price."
    )


@pytest.mark.parametrize(("kwargs", "teeth"), CASES, ids=IDS)
def test_the_gear_is_turns_of_a_single_tooth(kwargs: dict[str, float], teeth: int) -> None:
    """So the azimuth folds and one profile test serves every tooth -- `teeth` is not a cost.

    This is the half of T155's price that was too high: the recorded route unions `teeth` lofts,
    and a field would not have to, because the gear is its own rotational copy.
    """
    rings = _cached_rings(BevelGear, kwargs)
    face = rings[0].shape[0] // teeth
    step = math.radians(360.0 / teeth)
    cosine, sine = math.cos(step), math.sin(step)
    about_z = np.array([[cosine, -sine, 0.0], [sine, cosine, 0.0], [0.0, 0.0, 1.0]])
    worst = 0.0
    for ring in rings:
        first = ring[:face]
        for tooth in range(1, teeth):
            turned = first @ np.linalg.matrix_power(about_z, tooth).T
            worst = max(worst, float(np.abs(turned - ring[tooth * face : (tooth + 1) * face]).max()))
    assert worst < 1e-9, f"the teeth are not turns of one tooth -- worst departure {worst:.3e}mm"


@pytest.mark.parametrize(("kwargs", "teeth"), CASES, ids=IDS)
def test_the_cutter_azimuth_is_closed_form_in_the_station(kwargs: dict[str, float], teeth: int) -> None:
    """`theta(u)` needs no fit and no iteration, which is what leaves *one* unknown.

    The remaining solve is `n . zrot(-theta(u)) X = u * d`. That is one equation in one unknown
    only because `theta` is recoverable from `u` alone; if it were not, the station would be two
    coupled unknowns and the limit would be a different one.
    """
    _ = teeth
    bevel = _Bevel(**kwargs)  # type: ignore[arg-type]
    worst = 0.0
    for step in range(bevel.slices + 1):
        scale, turn = bevel.station(step / bevel.slices)
        worst = max(worst, abs(bevel.turn_from_scale(scale) - turn))
    assert worst < 1e-9, f"theta is not recoverable from u in closed form -- off by {worst:.3e} degrees"


def test_the_spiral_is_the_whole_obstacle() -> None:
    """`theta` is what makes the solve transcendental, and it is not a small correction.

    Were `theta` constant the station would come from the apex cone directly -- project the point
    along the ray from the apex onto the profile's own plane, read `u` off that plane's equation,
    and test one 2-D region. Exact, cheap and per gear. The spiral is the only thing in the way,
    so its size is the thing worth recording.
    """
    bevel = _Bevel(teeth=20, mod=5)
    turns = [bevel.station(step / bevel.slices)[1] for step in range(bevel.slices + 1)]
    swing = max(turns) - min(turns)
    assert swing > 10.0, (
        f"theta swings only {swing:.2f} degrees across the face width now. If it has become "
        f"constant, the exact field described above is available and the part should get one."
    )
    assert swing < 90.0, f"{swing:.2f} degrees is far more than the 14.47 measured -- something moved"


@pytest.mark.parametrize(("kwargs", "teeth"), CASES, ids=IDS)
def test_the_recorded_route_is_an_approximation(kwargs: dict[str, float], teeth: int) -> None:
    """T155's route keyed on the section-plane pencil, and that is not the ruling parameter.

    It is a good approximation on most gears -- better than the 0.55mm sphere route it was meant
    to replace -- and it is still an approximation, which is the finding. The accuracy is recorded
    as a band rather than a point so that a change in either direction shows up.
    """
    rings = _cached_rings(BevelGear, kwargs)
    face = rings[0].shape[0] // teeth
    median, p95, worst = _pencil_error(rings, face)
    assert median > 1e-6, (
        f"the pencil-keyed station is exact to {median:.3e}mm here, which would mean the sections "
        f"have become parallel and the loft route is available after all"
    )
    assert worst > 1e-5, f"worst pencil error {worst:.3e}mm -- see above"
    assert median < 0.5, f"median {median:.4f}mm is far worse than the 0.0001-0.09 measured"
    assert p95 < 2.0, f"p95 {p95:.4f}mm is worse than the 1.585 the steep cone measured"


def test_the_recorded_route_fails_outright_on_a_steep_cone() -> None:
    """And on one of the six argument sets it is not even close, which settles the decision.

    `mod=2, teeth=12, pitch_angle=60` puts the two section planes of a slab close enough to
    meeting *inside* the slab that the pencil ratio is singular there. A field that is accurate to
    0.0066mm on one gear and 1.59mm at the 95th percentile on another is not a form this backend
    can carry, where everything else agrees with its mesh to about 1e-15.
    """
    rings = _cached_rings(BevelGear, {"mod": 2, "teeth": 12, "pitch_angle": 60})
    _median, p95, _worst = _pencil_error(rings, rings[0].shape[0] // 12)
    assert p95 > 1.0, (
        f"the steep cone's pencil error is down to a p95 of {p95:.4f}mm. If the singularity has "
        f"gone, re-price the loft route -- it was rejected on this number."
    )


@pytest.mark.parametrize(("kwargs", "teeth"), CASES, ids=IDS)
def test_a_loft_slab_is_not_bounded_by_planes(kwargs: dict[str, float], teeth: int) -> None:
    """The other way a slab could have been exact: an intersection of half-spaces. It is not.

    If the ruled side faces were planar, a slab would be a polyhedron and the field would be an
    intersection of half-spaces, no station needed. They are bilinear.
    """
    rings = _cached_rings(BevelGear, kwargs)
    face = rings[0].shape[0] // teeth
    worst = 0.0
    for index in range(len(rings) - 1):
        lower, upper = rings[index][:face], rings[index + 1][:face]
        for rib in range(face):
            nxt = (rib + 1) % face
            corner = lower[rib]
            normal = np.cross(lower[nxt] - corner, upper[nxt] - corner)
            length = float(np.linalg.norm(normal))
            if length < 1e-12:
                continue
            worst = max(worst, abs(float(np.dot(normal / length, upper[rib] - corner))))
    assert worst > 0.01, (
        f"the side faces are planar to {worst:.4g}mm, so a slab is a polyhedron and the field is "
        f"an intersection of half-spaces -- which would close this part"
    )


@pytest.mark.parametrize(("kwargs", "teeth"), CASES, ids=IDS)
def test_the_sections_are_not_scalings_about_a_common_point(kwargs: dict[str, float], teeth: int) -> None:
    """And not that way either: a pencil of scalings about one point would have an exact field.

    `u * zrot(theta)` is a scaling about the apex *and* a turn. Without the turn the consecutive
    sections would be scalings of each other about a fixed point, every side face would be planar,
    and the apex projection would read the station off directly. The turn is what spoils it, so
    the residual of the best such fit is the size of the spoiling.
    """
    rings = _cached_rings(BevelGear, kwargs)
    face = rings[0].shape[0] // teeth
    worst = 0.0
    for index in range(len(rings) - 1):
        lower, upper = rings[index][:face], rings[index + 1][:face]
        design = np.zeros((3 * face, 4))
        target = np.zeros(3 * face)
        for rib in range(face):
            for axis in range(3):
                design[3 * rib + axis, 0] = lower[rib, axis]
                design[3 * rib + axis, 1 + axis] = 1.0
                target[3 * rib + axis] = upper[rib, axis]
        fit = np.linalg.lstsq(design, target, rcond=None)[0]
        worst = max(worst, float(np.abs(design @ fit - target).max()))
    assert worst > 0.01, (
        f"consecutive sections are scalings about a common point to {worst:.4g}mm, which would "
        f"make the apex projection exact and close this part"
    )


@pytest.mark.parametrize(("kwargs", "teeth"), CASES, ids=IDS)
def test_a_tooth_section_is_not_convex(kwargs: dict[str, float], teeth: int) -> None:
    """Two reflex corners, where each flank meets the root land -- so no convex route either."""
    rings = _cached_rings(BevelGear, kwargs)
    face = rings[0].shape[0] // teeth
    section = rings[0][:face]
    centre = section.mean(axis=0)
    basis = np.linalg.svd(section - centre)[2]
    flat = np.column_stack([(section - centre) @ basis[0], (section - centre) @ basis[1]])

    def turn(before: NDArray[np.float64], here: NDArray[np.float64], after: NDArray[np.float64]) -> float:
        """Return the signed area of the corner at `here` -- negative where the polygon is reflex."""
        first, second = here - before, after - here
        return float(first[0] * second[1] - first[1] * second[0])

    turns = np.array([turn(flat[i - 1], flat[i], flat[(i + 1) % face]) for i in range(face)])
    majority = math.copysign(1.0, float(turns[int(np.argmax(np.abs(turns)))]))
    reflex = [i for i in range(face) if abs(turns[i]) > 1e-9 and math.copysign(1.0, float(turns[i])) != majority]
    assert len(reflex) == 2, f"expected the two root-land corners to be reflex, got {reflex}"


@pytest.mark.parametrize(
    ("part", "kwargs", "teeth"),
    [
        (BevelGear, {"mod": 5, "teeth": 20, "shaft_diam": 0}, 20),
        (BevelGear, {"mod": 2, "teeth": 12, "pitch_angle": 60, "shaft_diam": 0}, 12),
        (WormGear, {"mod": 5, "teeth": 30, "worm_diam": 30, "shaft_diam": 0}, 30),
    ],
    ids=["bevel-default", "bevel-steep", "worm"],
)
def test_the_blank_and_the_teeth_do_cover_the_gear(part: object, kwargs: dict[str, float], teeth: int) -> None:
    """The one premise of T155's route that holds, so it is held here rather than assumed.

    The gear *is* a flat-section blank -- the `2 * teeth`-gon of root-land endpoints, which do
    share a height at every station, so the existing `lofted_prism` builds it -- unioned with
    `teeth` tilted-section lofts. The remaining 0.2-1.5% is the shared chord between blank and
    tooth: a non-planar quad, which each side splits on its own diagonal, which is itself the
    reason the union cannot be exact. Two parametrisations of one interface leave a crack, and a
    crack is worse than a surface in the wrong place.
    """
    captured: list[VNF] = []
    original = VNF.polyhedron

    def spy(self: VNF, *args: object, **kwargs_: object) -> object:
        captured.append(self)
        return original(self, *args, **kwargs_)  # type: ignore[arg-type]

    VNF.polyhedron = spy  # type: ignore[assignment,method-assign]
    try:
        _ = part(**kwargs).shape  # type: ignore[operator]
    finally:
        VNF.polyhedron = original  # type: ignore[method-assign]
    whole = _volume(captured[0])

    rings = _cached_rings(part, kwargs)
    face = rings[0].shape[0] // teeth
    tooth_total = sum(_volume(_loft([ring[i * face : (i + 1) * face] for ring in rings])) for i in range(teeth))
    land = [index for i in range(teeth) for index in (i * face, (i + 1) * face - 1)]
    blank = _volume(_loft([ring[land] for ring in rings]))
    assert (tooth_total + blank) / whole == pytest.approx(1.0, abs=0.02), (
        f"the blank and the teeth no longer cover the gear: blank {blank:.3f} + teeth "
        f"{tooth_total:.3f} against {whole:.3f}. That decomposition is what makes the loft route "
        f"priceable at all, so if it has stopped holding the reason needs re-measuring."
    )


def test_the_whole_ring_is_still_not_planar() -> None:
    """T155's own measurement, kept alive here: a ring is not a section, in apex coordinates too.

    The change of coordinates is what makes the tooth cheap to describe; it does not make the ring
    flat, so T155's statement stands and this file only re-prices the route it recorded.
    """
    rings = _cached_rings(BevelGear, {"mod": 5, "teeth": 20})
    assert _out_of_plane(rings[0]) > 1.0


def test_both_gears_refuse_and_name_the_solve() -> None:
    """The refusal carries the characterised obstacle, not the estimate it replaced."""
    import pybosl2.sdf  # noqa: F401  -- registers the sdf backend
    from pybosl2._backend import use_backend
    from pybosl2.exceptions import UnsupportedByBackendError

    for part, kwargs in ((BevelGear, {"mod": 5, "teeth": 20}), (WormGear, {"mod": 5, "teeth": 30})):
        with use_backend("sdf"), pytest.raises(UnsupportedByBackendError) as excinfo:
            _ = part(**kwargs).shape  # type: ignore[operator,arg-type]
        message = str(excinfo.value)
        assert part.__name__ in message
        assert "transcendental" in message, f"{part.__name__}: the message no longer names the obstacle"
