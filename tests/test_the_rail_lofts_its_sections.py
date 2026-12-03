# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""`Rail` is four sections and a loft (T154, SPEC S-46a, PAR-1).

The last of T14's parts to be given vertex by vertex, and **the one refusal of the eleven whose
stated reason was right**. T142 found seven were wrong; T153 found `ThinningWall`'s was too. This
one measured out exactly as recorded:

* its side faces are **0.4423 out of plane** at the waist, because the profile's pinch moves
  between the body and the tapered ends, so the plane cuts that served `ThinningWall` cannot
  describe them;
* its profile is **reflex** at the waist, so the inset its end rings describe cannot be had by
  eroding the profile's own field -- erosion rounds a reflex corner where a loft mitres it.

So it needed `lofted_prism`, the only primitive this campaign has had to build.

**Two measurements went wrong before they went right, and only one of them was catchable by the
check I had.** The sections were first written in the order the measured points sort into, which
joins the waist vertices to each other and reads the profile as a notch cut into the top. The
polyhedron's own ring order joins them to the **bottom corners** -- a dovetail the slider grips.
Both readings use the same eight points, so *every mesh vertex lies on both* and the vertex check
could not tell them apart: 6192.609 against the right answer of 6861.199, found only by comparing
volumes. The volume is the specification here, which is why it is what these tests assert.
"""

from __future__ import annotations

import numpy as np
import pytest
from field_probe import distances

from pybosl2 import use_backend
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.parts.sliders import Rail

#: Argument sets, with the volume the 52-face polyhedron built for each.
CASES: list[tuple[dict[str, float], float]] = [
    ({"l": 100, "w": 10, "h": 10}, 6861.1990),
    ({"l": 60, "w": 14, "h": 8}, 5465.4877),
    ({"l": 40, "w": 12, "h": 6}, 2365.7887),
]
IDS = [f"{kw['l']:g}x{kw['w']:g}x{kw['h']:g}" for kw, _ in CASES]
ARGUMENTS = [kw for kw, _ in CASES]


@pytest.mark.parametrize(("kwargs", "volume"), CASES, ids=IDS)
def test_the_loft_reproduces_the_polyhedron(kwargs: dict[str, float], volume: float) -> None:
    """The volume is the specification: the part existed, and its geometry may not drift.

    It is also the only check that caught the ring order, for the reason the module docstring
    gives -- the two candidate profiles share their vertices, so nothing about where the vertices
    are could discriminate between them.
    """
    with use_backend("csg"):
        built = Rail(**kwargs).shape  # type: ignore[arg-type]
    assert built.vnf().volume() == pytest.approx(volume, rel=1e-7), (
        f"{kwargs} measures {built.vnf().volume():.4f}, not the polyhedron's {volume:.4f}"
    )


@pytest.mark.parametrize("kwargs", ARGUMENTS, ids=IDS)
def test_the_rail_builds_on_the_field(kwargs: dict[str, float]) -> None:
    """SPEC PAR-1: the part that needed a primitive has one, so it builds on either backend."""
    with use_backend("sdf"):
        field = Rail(**kwargs).shape  # type: ignore[arg-type]
    assert type(field).__name__ == "SdfSolid", f"{kwargs} built a {type(field).__name__}"
    box = field.bounds()
    assert (box.width, box.length) == pytest.approx((kwargs["w"], kwargs["l"]))
    assert box.height == pytest.approx(kwargs["h"] + 0.05), "the 0.05 overshoot under the base"


@pytest.mark.parametrize("kwargs", ARGUMENTS, ids=IDS)
def test_every_vertex_of_the_mesh_lies_on_the_field(kwargs: dict[str, float]) -> None:
    """Necessary but not sufficient -- see the module docstring -- and still worth asserting.

    Worst escape measured across these three: 2.7e-15. What this cannot do is tell two profiles
    apart that share their vertices, which is what the volume test above is for.
    """
    with use_backend("csg"):
        mesh = Rail(**kwargs).shape  # type: ignore[arg-type]
    vertices = np.asarray(mesh.vnf().vertices)
    field = distances(lambda: Rail(**kwargs).shape, vertices)  # type: ignore[arg-type]
    assert float(field.max()) <= 1e-9, f"{kwargs}: a vertex sits {field.max():+.3e} outside the field"


def test_a_rail_whose_profile_would_cross_itself_is_refused() -> None:
    """Found by converting it: the polyhedron built a self-intersecting solid and said nothing.

    A tall, narrow rail drives the tapered end ring's waist vertices *past* the centreline --
    `x7 = w/2 - attack_len*sin(30) - h/2*sin(angle)` goes negative -- so the section crosses
    itself and encloses no single area. The old polyhedron triangulated it anyway, for the whole
    campaign. The loft refuses, because both backends would otherwise read the same numbers as
    different solids, and that is exactly what E-8 is for.
    """
    with pytest.raises(Bosl2ValueError, match=r"section \d+ crosses itself"):
        _ = Rail(l=150, w=8, h=12).shape
    # and the neighbouring shape that does not cross still builds
    assert Rail(l=150, w=16, h=12).shape.vnf().volume() > 0


def test_the_rail_is_no_longer_a_csg_only_part() -> None:
    """The ratchet this task moves, asserted from the part rather than from the list."""
    from test_parts_backend_coverage import CSG_ONLY_PARTS

    assert "Rail" not in CSG_ONLY_PARTS
    assert sorted(CSG_ONLY_PARTS) == ["BevelGear", "WormGear"]
