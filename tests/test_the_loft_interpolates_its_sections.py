# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""A field reads a loft between corresponding sections (T154, SPEC PAR-1).

T14 recorded two of its last four parts as needing this, and named it: *"a lofted prism whose
cross-section is interpolated per point from tree-valued vertices -- a new primitive either way,
not a route."* T153 found one of the two (`ThinningWall`) needed no such thing. `Rail` does, and
the measurement is why: its side faces are **not planar** -- worst 0.4423 out of plane at the
V-groove's walls, because the notch gets shallower toward the ends -- so no number of plane cuts
describes it, and its profile has a reflex vertex, so eroding the profile's own field rounds a
corner the loft mitres.

So the station is recovered from `z` as every other loft in the module does, and what is undone is
not a transform but the **interpolation**: the section is rebuilt at the point's own height, with
each vertex an expression. The section's field is then the decomposition `pybosl2.sdf.paths`
already uses for a fixed outline -- convex hull minus the pockets between hull and boundary --
emitted against those expressions, which is what keeps a concave section exact and free of the
branch cut a winding-number test puts on the boundary.

**The bug this nearly shipped with is the one the notch test holds.** The plan was first taken
from the loft's first section, which for a rail is the *end* ring, where two chamfer vertices have
merged into their neighbours. `_is_convex` sees a convex polygon there, so the decomposition became
the section's convex hull and **filled the V-groove**: the notch read 2.44 inside the material and
one mesh vertex sat 1.05 outside the field. The plan comes from the section with the most distinct
vertices now, and that section's winding orders every ring -- normalising each ring's winding
independently would break the vertex correspondence the interpolation is built on.
"""

from __future__ import annotations

import numpy as np
import pytest

from pybosl2 import use_backend
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.sdf._libfive import lv
from pybosl2.sdf.shapes3d import lofted_prism as lofted_prism_sdf
from pybosl2.sdf.shapes3d import prismoid as sdf_prismoid

#: `Rail`'s own cross-sections, measured from the polyhedron it is built as: the body profile, and
#: the end profile with its two chamfer vertices collapsed onto their neighbours.
BODY = [[-5.0, -5.05], [-4.1826, 3.8459], [-3.5858, 5.0], [-2.11, 0.0],
        [2.11, 0.0], [3.5858, 5.0], [4.1826, 3.8459], [5.0, -5.05]]  # fmt: skip
END = [[-4.0, -5.05], [-3.1826, 4.0], [-3.1826, 4.0], [-1.11, 0.0],
       [1.11, 0.0], [3.1826, 4.0], [3.1826, 4.0], [4.0, -5.05]]  # fmt: skip
STATIONS = [-50.0, -48.2679, 48.2679, 50.0]


def _field(shape: object) -> object:
    """The shape's field as something callable at a point."""
    return shape._sdf_fn(lv.x(), lv.y(), lv.z())  # type: ignore[attr-defined]


def _at(shape: object, x: float, y: float, z: float) -> float:
    return float(_field(shape)(x, y, z))  # type: ignore[operator]


def test_a_two_section_loft_is_a_prismoid() -> None:
    """The check that needs no new arithmetic to believe: a frustum, against the one in the library.

    A loft from one rectangle to another *is* `prismoid`, which this backend builds a different
    way entirely -- so agreement at a few hundred points is two implementations meeting, not one
    implementation agreeing with itself.
    """
    lower = [[-15.0, -10.0], [15.0, -10.0], [15.0, 10.0], [-15.0, 10.0]]
    upper = [[-6.0, -4.0], [6.0, -4.0], [6.0, 4.0], [-6.0, 4.0]]
    with use_backend("sdf"):
        loft = lofted_prism_sdf([lower, upper], [-9.0, 9.0])
        want = sdf_prismoid([30, 20], [12, 8], height=18, anchor=[0, 0, 0])
    grid = [
        (float(x), float(y), float(z))
        for x in np.linspace(-18, 18, 9)
        for y in np.linspace(-13, 13, 7)
        for z in np.linspace(-11, 11, 9)
    ]
    mine = np.array([_at(loft, *p) for p in grid])
    theirs = np.array([_at(want, *p) for p in grid])
    disagree = int(np.sum((mine < 0) != (theirs < 0)))
    assert disagree == 0, f"{disagree} of {len(grid)} points disagree about being inside"
    inside = mine < 0
    assert float(np.abs(mine[inside] - theirs[inside]).max()) < 1e-9, (
        f"inside the solid the two differ by {np.abs(mine[inside] - theirs[inside]).max():.3e}"
    )
    # Outside, neither field is the true distance past a corner -- both are the max of the faces'
    # half-planes, which underestimates -- and the loft's own underestimate may be the larger of
    # the two. What must never happen is an *over*estimate, which is what would let libfive's
    # interval arithmetic prune away real material.
    assert float((mine[~inside] - theirs[~inside]).max()) < 1e-9, (
        "the loft reports a point further outside than the prismoid does, which is not conservative"
    )


def test_identical_sections_make_a_prism() -> None:
    """The degenerate loft, which has to stay exact: nothing interpolates, so nothing may move."""
    square = [[-5.0, -5.0], [5.0, -5.0], [5.0, 5.0], [-5.0, 5.0]]
    with use_backend("sdf"):
        prism = lofted_prism_sdf([square, square], [0.0, 10.0])
    assert _at(prism, 0, 0, 5) == pytest.approx(-5.0, abs=1e-9)
    assert _at(prism, 0, 0, -1) == pytest.approx(1.0, abs=1e-9)
    assert _at(prism, 7, 0, 5) == pytest.approx(2.0, abs=1e-9)
    box = prism.bounds()
    assert (box.width, box.length, box.height) == pytest.approx((10.0, 10.0, 10.0))


def test_the_groove_in_a_concave_section_stays_empty() -> None:
    """The bug the module docstring records, held where it would reappear.

    A point in the V-groove is **outside** the rail. If the decomposition is ever taken from a
    section whose vertices have merged, it becomes that section's convex hull and this reads
    negative -- which is a solid with no groove in it, and nothing else in the suite would notice.
    """
    with use_backend("sdf"):
        rail = lofted_prism_sdf([END, BODY, BODY, END], STATIONS)
    assert _at(rail, 0.0, 2.0, 0.0) == pytest.approx(2.0, abs=1e-6), "the groove is filled"
    assert _at(rail, 0.0, -3.0, 0.0) < -0.5, "the web under the groove is missing"
    assert _at(rail, 4.0, -4.0, 0.0) < 0.0, "a flange is missing"
    # Nearer the groove's mouth the value falls away, and that is the formulation rather than a
    # defect: outside the section but inside its convex hull, what is measured is the distance to
    # the pocket the hull was cut by -- here its bridge edge across the mouth at height 5. The sign
    # is what matters and it is exact; the measured series is 2.0, 2.0, 1.0, 0.5, 0.1 at heights
    # 2, 3, 4, 4.5 and 4.9.
    assert _at(rail, 0.0, 4.5, 0.0) == pytest.approx(0.5, abs=1e-6), "the groove is filled at its mouth"
    assert _at(rail, 0.0, 4.9, 0.0) == pytest.approx(0.1, abs=1e-6)


def test_the_ends_taper_and_the_body_does_not() -> None:
    """What the interpolation is for: the section at a station between two rings is between them."""
    with use_backend("sdf"):
        rail = lofted_prism_sdf([END, BODY, BODY, END], STATIONS)
    # the body's full width is 5.0 either side; the end ring's is 4.0
    assert _at(rail, 4.9, -4.0, 0.0) < 0.0, "the body is not at full width"
    assert _at(rail, 4.9, -4.0, 50.0) > 0.0, "the end is not tapered in"
    halfway = _at(rail, 4.5, -4.0, 49.134)
    assert abs(halfway) < 0.1, f"halfway along the taper the surface reads {halfway:+.4f}"


def test_a_section_the_loft_cannot_use_is_refused_by_name() -> None:
    """SPEC E-4: each of the four ways a section list is not loftable says which it is."""
    square = [[-5.0, -5.0], [5.0, -5.0], [5.0, 5.0], [-5.0, 5.0]]
    triangle = [[-5.0, -5.0], [5.0, -5.0], [0.0, 5.0]]
    with pytest.raises(Bosl2ValueError, match=r"at least two sections"):
        lofted_prism_sdf([square], [0.0])
    with pytest.raises(Bosl2ValueError, match=r"interpolated vertex by vertex"):
        lofted_prism_sdf([square, triangle], [0.0, 10.0])
    with pytest.raises(Bosl2ValueError, match=r"at least three points"):
        lofted_prism_sdf([[[0.0, 0.0], [1.0, 1.0]], [[0.0, 0.0], [1.0, 1.0]]], [0.0, 10.0])
    with pytest.raises(Bosl2ValueError, match=r"heights must increase"):
        lofted_prism_sdf([square, square], [10.0, 10.0])
    with pytest.raises(Bosl2ValueError, match=r"sections against"):
        lofted_prism_sdf([square, square], [0.0, 5.0, 10.0])


def test_the_winding_of_the_sections_does_not_matter() -> None:
    """Either winding describes the same solid, as long as the correspondence survives it."""
    clockwise = [[-5.0, -5.0], [-5.0, 5.0], [5.0, 5.0], [5.0, -5.0]]
    anticlockwise = list(reversed(clockwise))
    with use_backend("sdf"):
        one = lofted_prism_sdf([clockwise, clockwise], [0.0, 10.0])
        other = lofted_prism_sdf([anticlockwise, anticlockwise], [0.0, 10.0])
    for point in ((0.0, 0.0, 5.0), (4.0, 4.0, 1.0), (6.0, 0.0, 5.0)):
        assert _at(one, *point) == pytest.approx(_at(other, *point), abs=1e-9), f"at {point}"


def test_a_capped_grid_with_merged_vertices_is_closed() -> None:
    """`VNF.vertex_array` welds a row's twins to one index, or the mesh has holes (T154).

    A row that names the same point twice is the loft idiom -- it is how a vertex that disappears
    between two sections is given, so the correspondence the interpolation runs on survives the
    merge. Before the weld the cap could not wind the zero-length edge between the twins while the
    side cells could, so each held a boundary the other did not match: `Rail` came out of its
    conversion with **12 edges used once**, measured, and `is_watertight` was the only gate that
    noticed -- its volume and bounding box were already exact.
    """
    from pybosl2.caps import CapType
    from pybosl2.path3d import Path3D
    from pybosl2.vnf import VNF

    merged = [[-2.0, -1.0], [2.0, -1.0], [2.0, -1.0], [0.0, 2.0]]  # a vertex given twice
    distinct = [[-3.0, -2.0], [3.0, -2.0], [1.0, 1.0], [0.0, 3.0]]
    grid = [Path3D([[x, y, z] for x, y in ring]) for ring, z in ((merged, 0.0), (distinct, 4.0), (merged, 8.0))]
    mesh = VNF.vertex_array(grid, caps=CapType.BUTT, col_wrap=True)
    assert mesh.is_watertight(), "a merged vertex left the cap and the sides on different indices"
    assert mesh.volume() > 0


def test_a_section_that_collapses_to_a_point_is_an_apex() -> None:
    """A whole section may be one repeated point: that is a cone tip, not a degenerate loft.

    It is the extreme of the merged-vertex rule -- every vertex of the top ring merges into one --
    and it falls out of the weld rather than needing a case: the side cells each keep their one
    real triangle, and the cap is skipped because a ring of one point has no area to close. A
    square to a point is a pyramid, so its volume is a third of base times height exactly.
    """
    from pybosl2 import lofted_prism, use_backend

    base = [[-5.0, -5.0], [5.0, -5.0], [5.0, 5.0], [-5.0, 5.0]]
    apex = [[0.0, 0.0]] * 4
    with use_backend("csg"):
        mesh = lofted_prism([base, apex], [0.0, 10.0]).vnf()
    assert mesh.is_watertight(), "the apex left the mesh open"
    assert mesh.volume() == pytest.approx(100.0 * 10.0 / 3.0), "not a pyramid"
    assert len(mesh.faces) == 5, f"a square pyramid is five faces, got {len(mesh.faces)}"

    # and the field tapers with it, exactly: the section's half-width at height z is 5*(1 - z/10),
    # so the distance to its wall is that minus x, and all four of these are the taper to 1e-12.
    with use_backend("sdf"):
        field = lofted_prism_sdf([base, apex], [0.0, 10.0])
    assert _at(field, 0.0, 0.0, 5.0) == pytest.approx(-2.5, abs=1e-12), "the mid-height half-width"
    assert _at(field, 2.5, 0.0, 5.0) == pytest.approx(0.0, abs=1e-12), "its wall at mid-height"
    assert _at(field, 4.5, 0.0, 1.0) == pytest.approx(0.0, abs=1e-12), "its wall a tenth of the way"
    assert _at(field, 0.0, 0.0, 9.9) == pytest.approx(-0.05, abs=1e-12), "0.05 below the apex"
