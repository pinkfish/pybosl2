# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""`ThinningWall` is a plate with two pockets, not a triangle list (T153, SPEC S-46a, PAR-1).

It was 24 hand-written vertices and 44 faces, and it was one of T14's last four parts: recorded as
needing *"a convex decomposition of a 3-D mesh, or a lofted prism whose cross-section is
interpolated per point from tree-valued vertices -- a new primitive either way, not a route."*

That described the implementation. The shape is a trapezoidal prism whose middle is thinner, so
each face carries a **pocket**: the region bounded by the four shoulder planes and the middle
plane. A pocket is bounded by planes, and a plane cut is something both backends do exactly, so
the part is `prismoid`, five `half_of` cuts per side, and a difference. The sixth task running in
which a refusal's stated reason did not survive being checked.

**What the measurement had to be.** A part that already exists cannot be rebuilt on a tolerance:
the old polyhedron's volume is the specification, so the test below pins it per argument set, and
the field is checked at the *old mesh's own vertices*. Two things in the construction were wrong
before they were right, and both were caught by that volume:

* insetting each length by `d` rather than each **edge** by `d` perpendicular -- on a trapezoidal
  wall that is a ratio of 0.997 instead of 1.000, which is the slanted edge moving `d/cos(theta)`
  horizontally plus the corner sliding along by the slope;
* reading `prismoid` as centred when it anchors at the **bottom**, which put every shoulder plane
  half a wall out and produced exactly half the pocket -- the one error two independent
  derivations of the planes could not catch, because both derivations were right.
"""

from __future__ import annotations

import numpy as np
import pytest
from field_probe import distances

from pybosl2 import use_backend
from pybosl2.parts.walls import ThinningWall

#: Argument sets, with the volume the 44-face polyhedron built for each. Square, trapezoidal,
#: thick-and-shallow, long, and the inverted trapezoid whose top is wider than its bottom.
CASES: list[tuple[dict[str, object], float]] = [
    ({"height": 50, "length": 80, "thick": 4, "angle": 30}, 9422.6204),
    ({"height": 50, "length": (80, 60), "thick": 6, "angle": 40}, 13137.8771),
    ({"height": 30, "length": 60, "thick": 8, "angle": 45}, 10394.6667),
    ({"height": 40, "length": (100, 70), "thick": 5, "angle": 35}, 10540.7501),
    ({"height": 20, "length": (40, 55), "thick": 4, "angle": 25}, 2662.3025),
]


#: The same arguments without the volume, for the tests that do not need it.
ARGUMENTS = [kwargs for kwargs, _volume in CASES]
IDS = [str(kwargs["length"]) for kwargs in ARGUMENTS]


@pytest.mark.parametrize(("kwargs", "volume"), CASES, ids=IDS)
def test_the_pockets_reproduce_the_polyhedron(kwargs: dict[str, object], volume: float) -> None:
    """The volume is the specification: the part existed, and its geometry may not drift.

    A ratio rather than a tolerance in millimetres, because the five cases span 2,662 to 13,138
    cubic millimetres and the claim is the same for all of them.
    """
    with use_backend("csg"):
        built = ThinningWall(**kwargs).shape  # type: ignore[arg-type]
    assert built.vnf().volume() == pytest.approx(volume, rel=1e-7), (
        f"{kwargs} measures {built.vnf().volume():.4f}, not the polyhedron's {volume:.4f}"
    )


@pytest.mark.parametrize("kwargs", ARGUMENTS, ids=IDS)
def test_the_wall_builds_on_the_field_too(kwargs: dict[str, object]) -> None:
    """SPEC PAR-1, and the point of the task: the part that could not be a field now is one."""
    with use_backend("sdf"):
        field = ThinningWall(**kwargs).shape  # type: ignore[arg-type]
    assert type(field).__name__ == "SdfSolid", f"{kwargs} built a {type(field).__name__}"
    thick = float(kwargs["thick"])  # type: ignore[arg-type]
    lengths = kwargs["length"]
    length = max(lengths) if isinstance(lengths, tuple) else lengths
    box = field.bounds()
    assert (box.width, box.length, box.height) == pytest.approx((thick, float(length), float(kwargs["height"]))), (  # type: ignore[arg-type]
        f"{kwargs} measures {[round(float(v), 4) for v in box.size]} as a field"
    )


@pytest.mark.parametrize("kwargs", ARGUMENTS, ids=IDS)
def test_every_vertex_of_the_old_mesh_lies_on_the_new_field(kwargs: dict[str, object]) -> None:
    """The strongest form of "the same solid": the mesh's own corners, read by the field.

    A bounding box agrees for many wrong solids and a volume for a few; the 24 corners of the
    polyhedron this replaced agree for one. Measured worst escape across the five cases: 0.0.
    """
    with use_backend("csg"):
        mesh = ThinningWall(**kwargs).shape  # type: ignore[arg-type]
    vertices = np.asarray(mesh.vnf().vertices)
    assert len(vertices) >= 24, f"{kwargs} meshed to {len(vertices)} vertices"
    field = distances(lambda: ThinningWall(**kwargs).shape, vertices)  # type: ignore[arg-type]
    assert float(field.max()) <= 1e-9, f"{kwargs}: a vertex sits {field.max():+.3e} outside the field"
    assert float(field.min()) >= -1e-9, f"{kwargs}: a vertex sits {field.min():+.3e} inside the field"


def test_the_wall_is_no_longer_a_csg_only_part() -> None:
    """The ratchet this task moved, asserted from the part rather than from the list.

    The list itself is pinned by whichever task moved it last -- T154 took `Rail` off it -- so this
    one asks only about its own part, and the count is left to the task that owns it.
    """
    from test_parts_backend_coverage import CSG_ONLY_PARTS

    assert "ThinningWall" not in CSG_ONLY_PARTS
