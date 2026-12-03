# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Why the last two parts refuse, measured rather than asserted (T155, SPEC S-46a, E-8).

`BevelGear` and `WormGear` are the last two of T14's parts with no SDF form, and their recorded
reason was *"a field reads a loft pointwise by recovering which station a point belongs to -- `z`
for a twisted prism, `atan2` for a helix -- and then undoing that station's transform. A
cone-swept tooth's station is recoverable from neither."*

**The first half of that is false, and this file measures it.** A bevel gear's station *is*
recoverable pointwise: the spherical radius about the cone apex at
``z = pr/tan(pitch_angle) + (pr - rr)*sin(pitch_angle)`` separates every section monotonically,
with gaps of +0.20mm to +3.00mm across six argument sets against section bands 0.10-0.56mm wide.
That makes eight of T14's eleven stated reasons that have not survived being checked.

**What is actually in the way is one step further in, and it is checkable.** A ring of one of
these lofts is not a *section*: it is the union of `teeth` copies of a flat profile, each carried
by a different transform about a different axis. Measured below -- a whole ring is **44mm out of
plane** on a bevel gear and 34mm on a worm gear, while **one tooth's ring is planar to 0.000000**.
So no scalar station function has level sets that coincide with these rings, and recovering a
station does not recover a section: keying the interpolation on the sphere that *does* separate
them misplaces the surface by a median of 0.09mm and up to 0.55mm, where this backend's other
forms agree with their meshes to 1e-15.

The route that follows from the same measurement was recorded here rather than taken: **one loft
per tooth**, each between genuinely planar sections, unioned -- a new primitive (a loft whose
sections lie in arbitrary planes rather than at heights) and `teeth` times the field. **T156
measured that route and it is priced wrong in both directions**, so read this file with
`tests/test_a_bevel_tooth_is_a_cone_scaling.py` beside it: the `teeth` lofts turn out to be
unnecessary (a ring is one profile under `u * zrot(theta)` about the cone apex, turned `teeth`
times, at 7e-15), and what is left is not an algebraic solve but a transcendental one. The
measurements below all stand; it is the conclusion drawn from them that T156 corrects.

E-8's second clause asks for the limit to be recorded where no check is possible; this file is
part of that record, and these tests fail if any of the four facts it rests on stops being true.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np
import pytest

if TYPE_CHECKING:
    from numpy.typing import NDArray

from pybosl2.parts.gears import (
    BevelGear,
    WormGear,
    _circular_pitch,
    _pitch_radius,
    _root_radius_basic,
)
from pybosl2.vnf import VNF

#: Argument sets for the bevel gear, with the number of teeth each one carries.
BEVEL_CASES: list[tuple[dict[str, float], int]] = [
    ({"mod": 5, "teeth": 20}, 20),
    ({"mod": 5, "teeth": 30, "pitch_angle": 30}, 30),
    ({"mod": 2, "teeth": 12, "pitch_angle": 60}, 12),
    ({"mod": 5, "teeth": 20, "spiral_angle": 0}, 20),
    ({"mod": 5, "teeth": 20, "slices": 12}, 20),
    ({"mod": 3, "teeth": 40, "face_width": 20}, 40),
]
BEVEL_IDS = ["default", "30deg", "60deg-small", "straight", "12-slices", "40-teeth"]


def _rings(part: object, **kwargs: float) -> list[NDArray[np.float64]]:
    """Return the ring stack a gear hands to `VNF.vertex_array`, by watching the call.

    The rings are what the question is about and the part does not keep them, so this reads them
    where they are passed. It restores the original afterwards.
    """
    captured: list[NDArray[np.float64]] = []
    original = VNF.vertex_array.__func__  # type: ignore[attr-defined]

    def spy(cls: type[VNF], points: object, *args: object, **kw: object) -> VNF:
        if not captured:
            captured.extend(np.asarray(p, dtype=float) for p in points)  # type: ignore[call-overload]
        return original(cls, points, *args, **kw)  # type: ignore[no-any-return]

    VNF.vertex_array = classmethod(spy)  # type: ignore[assignment,method-assign]
    try:
        _ = part(**kwargs).shape  # type: ignore[operator]
    finally:
        VNF.vertex_array = classmethod(original)  # type: ignore[assignment,method-assign]
    return captured


def _out_of_plane(points: NDArray[np.float64]) -> float:
    """Return how far a point set departs from its own best-fit plane, in mm."""
    centred = points - points.mean(axis=0)
    return float(np.linalg.svd(centred, compute_uv=False)[2])


def _apex_height(mod: float, teeth: int, pitch_angle: float = 45, **_rest: float) -> float:
    """Return the cone apex's z, derived from the gear's own parameters (not fitted).

    A ring's profile origin lands at radius ``u*pr`` and height ``(1-u)*pr/tan(pitch_angle) +
    pitchoff``, so measuring from this point makes its distance ``u*pr/sin(pitch_angle)`` -- a
    function of the station alone, which is what a pointwise station test needs.
    """
    circular = _circular_pitch(None, mod, None, None)
    pitch_radius = _pitch_radius(circular, teeth)
    root = _root_radius_basic(circular, teeth, None, False, 0, 0)
    pitchoff = (pitch_radius - root) * math.sin(math.radians(pitch_angle))
    return pitch_radius / math.tan(math.radians(pitch_angle)) + pitchoff


@pytest.mark.parametrize(("kwargs", "teeth"), BEVEL_CASES, ids=BEVEL_IDS)
def test_the_bevel_station_is_recoverable_from_a_sphere(kwargs: dict[str, float], teeth: int) -> None:
    """The recorded reason said it was not. It is -- monotonically, from the analytic apex.

    This is the half of the refusal that does not survive measurement, so it is asserted here
    rather than left as prose: if it ever stops holding, the reason in `gears.py` is wrong again
    and this test says so.
    """
    _ = teeth
    rings = _rings(BevelGear, **kwargs)
    apex = np.array([0.0, 0.0, _apex_height(**kwargs)])  # type: ignore[arg-type]
    bands = [
        (float(np.linalg.norm(ring - apex, axis=1).min()), float(np.linalg.norm(ring - apex, axis=1).max()))
        for ring in rings
    ]
    # the radius falls as the stations advance, so each band must sit wholly inside the last
    gaps = [bands[i][0] - bands[i + 1][1] for i in range(len(bands) - 1)]
    assert min(gaps) > 0, (
        f"the sections overlap in spherical radius by {-min(gaps):.4f}mm, so the station is not "
        f"recoverable here after all -- bands {[(round(a, 3), round(b, 3)) for a, b in bands]}"
    )


@pytest.mark.parametrize(("kwargs", "teeth"), BEVEL_CASES, ids=BEVEL_IDS)
def test_a_bevel_ring_is_not_a_section(kwargs: dict[str, float], teeth: int) -> None:
    """The obstacle itself: the ring is not planar, so no station's level set can coincide with it."""
    rings = _rings(BevelGear, **kwargs)
    per_tooth = rings[0].shape[0] // teeth
    assert _out_of_plane(rings[0]) > 1.0, "a whole ring turned out to be flat -- re-read the reason"
    assert _out_of_plane(rings[0][:per_tooth]) == pytest.approx(0.0, abs=1e-9), (
        "one tooth's ring is no longer planar, which is what makes the per-tooth route exact"
    )


def test_recovering_the_station_does_not_recover_the_section() -> None:
    """The sphere separates the sections and still cuts across them, which is the whole point.

    Keying the interpolation on the station that *does* separate the rings misplaces the surface
    by a median 0.09mm and a worst 0.55mm on the default gear. The rest of this backend agrees
    with its meshes to about 1e-15, so this is not a small discrepancy of the same kind -- it is a
    different solid, which is why the part still refuses instead of shipping an approximation.
    """
    kwargs = {"mod": 5, "teeth": 20}
    rings = _rings(BevelGear, **kwargs)
    apex = np.array([0.0, 0.0, _apex_height(**kwargs)])  # type: ignore[arg-type]
    stations = np.array([float(np.linalg.norm(ring - apex, axis=1).mean()) for ring in rings])
    errors: list[float] = []
    for ring in rings:
        for index, vertex in enumerate(ring):
            radius = float(np.linalg.norm(vertex - apex))
            slot = int(np.clip(np.searchsorted(-stations, -radius) - 1, 0, len(stations) - 2))
            low, high = stations[slot], stations[slot + 1]
            fraction = float(np.clip((radius - low) / (high - low), 0.0, 1.0))
            guess = rings[slot][index] + fraction * (rings[slot + 1][index] - rings[slot][index])
            errors.append(float(np.linalg.norm(guess - vertex)))
    worst = max(errors)
    assert worst > 0.1, (
        f"the station-keyed interpolation is accurate to {worst:.4f}mm now, which would make the "
        f"approximate field worth revisiting -- the refusal's reason rests on it being coarse"
    )
    assert worst < 5.0, f"{worst:.4f}mm is far worse than the 0.55mm measured, so something moved"


def test_both_gears_still_refuse_and_say_why() -> None:
    """The refusal stands, and its message carries the measured obstacle rather than the old one."""
    import pybosl2.sdf  # noqa: F401  -- registers the sdf backend
    from pybosl2._backend import use_backend
    from pybosl2.exceptions import UnsupportedByBackendError

    for part, kwargs in ((BevelGear, {"mod": 5, "teeth": 20}), (WormGear, {"mod": 5, "teeth": 30})):
        with use_backend("sdf"), pytest.raises(UnsupportedByBackendError) as excinfo:
            _ = part(**kwargs).shape  # type: ignore[operator,arg-type]
        message = str(excinfo.value)
        assert part.__name__ in message
        # The wording moved on in T156: what the message must name is the obstacle that is
        # actually binding, which is the station solve rather than the shape of a ring.
        assert "transcendental" in message, f"{part.__name__}: the message no longer names the obstacle"


def test_a_worm_gear_ring_is_not_a_section_either() -> None:
    """Same obstacle, and its candidate station is worse off: the hob axis turns with each tooth.

    `_m_xrot` carries the section about the hob's axis *before* the per-tooth `_m_zrot`, so each
    tooth's station turns about a different axis. A scan over offsets of a single such axis leaves
    the sections overlapping by about 4 degrees against bands 3.7 degrees wide, so unlike the bevel
    gear there is not even a separating station to be had this way.
    """
    rings = _rings(WormGear, mod=5, teeth=30, worm_diam=30)
    per_tooth = rings[0].shape[0] // 30
    assert _out_of_plane(rings[0]) > 1.0, "a whole ring turned out to be flat"
    assert _out_of_plane(rings[0][:per_tooth]) == pytest.approx(0.0, abs=1e-9), "one tooth is planar"
    # and the stack is mirror-symmetric about z = 0, so the middle ring sits flat at the waist
    middle = rings[len(rings) // 2]
    assert float(np.abs(middle[:, 2]).max()) == pytest.approx(0.0, abs=1e-9)
