# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""A resolution too coarse for the shape is an error, not an empty viewer (T149, SPEC E-8, R-8).

`res` is the SDF backend's one quality control and **nothing checked it**. Measured before this
task: `res=0` built a shape and handed libfive ``min_feature = 1/0``; `res=-4` built one; and
`res=0.1` built one too, meaning 10mm features -- the mistake PythonSCAD's own
``frep(..., res=0.1)`` docstring invites, since there `res` reads like a pitch.

What the number means is not a matter of taste. `frep` calls
``libfive_tree_render_mesh_st(tree, region, res)``, which does exactly one thing with it --
``settings.min_feature = 1 / res`` -- and libfive's octree stops subdividing once every side of a
cell is below `min_feature`. So **`res` is samples per millimetre and `1/res` is a length**: at the
default `res=10`, nothing finer than 0.1mm survives. A shape below that is not meshed roughly; it
is not meshed at all, and an empty STL or an empty viewport looks exactly like a modelling
mistake.

Three guards, at the three moments something can be known:

* **where `res` is accepted** -- it must be a positive, finite number (E-4);
* **before sampling** -- the shape's own extent against the cell size, refused with the `res` that
  would carry it (E-8). This is the one that does the work, and it is checked at mesh time rather
  than at construction so that building small and scaling up still works;
* **at the readback** -- a mesh that came back with nothing in it says so, naming `res`.

What they cannot see is recorded in `pybosl2/sdf/_resolution.py` rather than implied here: a thin
feature *inside* a large solid is below the grid while the solid's extent is not, and a mesh
smaller than its analytic box is not evidence of loss, because a conservative box is legal
(`pie_slice` keeps the full disc's bounds by design).
"""

from __future__ import annotations

import math

import pytest

from pybosl2 import cuboid, use_backend
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.sdf._libfive import lv
from pybosl2.sdf._resolution import (
    MIN_CELLS_ACROSS,
    find_material,
    min_feature,
    refuse_bad_res,
    res_for,
)
from pybosl2.sdf.shapes2d import circle2d as sdf_circle2d
from pybosl2.sdf.shapes3d import SdfSolid
from pybosl2.sdf.shapes3d import cuboid as sdf_cuboid
from pybosl2.sdf.shapes3d import cyl as sdf_cyl
from pybosl2.sdf.shapes3d import sphere as sdf_sphere

#: Every value that is not a resolution, and what each one used to do: build a shape.
NOT_A_RESOLUTION = [0, -4, -0.5, float("nan"), float("inf")]

#: Values that are not numbers at all. `True` is in the list because `isinstance(True, int)` is
#: True, so a bool reaches the arithmetic unless something says otherwise.
NOT_A_NUMBER = ["10", None, True, [10], 10j]


# -- what the number means ----------------------------------------------------------------------


def test_the_cell_size_is_the_reciprocal_of_the_resolution() -> None:
    """The one fact every message here quotes, pinned so it cannot drift from the engine.

    `frep` -> `libfive_tree_render_mesh_st(tree, region, res)` -> `settings.min_feature = 1 / res`.
    If libfive ever changes that, these are the numbers in the error messages that go wrong.
    """
    assert min_feature(10) == pytest.approx(0.1)
    assert min_feature(50) == pytest.approx(0.02)
    assert min_feature(0.1) == pytest.approx(10.0)
    assert res_for(0.05) == 40, "a 0.05mm shape needs 2 cells of 0.025mm"
    assert res_for(20) == 1
    assert MIN_CELLS_ACROSS == 2


# -- where res is accepted ----------------------------------------------------------------------


@pytest.mark.parametrize("res", NOT_A_RESOLUTION)
def test_a_resolution_that_is_not_positive_is_refused_where_it_is_given(res: float) -> None:
    """SPEC E-4: the parameter is named, and so is what it means.

    `res=0` is the one that matters most, because `1/0` is what libfive would have been handed --
    and because `fn=0` *is* meaningful elsewhere in this library (R-5: "ignore the ambient fn"),
    so a caller could reasonably expect `res=0` to mean something too. It does not.
    """
    for build in (lambda: sdf_cuboid([20, 20, 20], res=res), lambda: sdf_circle2d(5, res=res)):
        with pytest.raises(Bosl2ValueError, match=r"res=.*samples per millimetre"):
            build()


@pytest.mark.parametrize("res", NOT_A_NUMBER)
def test_a_resolution_that_is_not_a_number_is_refused_by_type(res: object) -> None:
    """A string or None names the type it got, rather than failing later inside the engine."""
    with pytest.raises(Bosl2ValueError, match=r"res must be a number"):
        refuse_bad_res(res)


def test_the_default_resolution_is_accepted_everywhere_it_matters() -> None:
    """The control on the guard above: ordinary work must not have become an error."""
    assert sdf_cuboid([20, 20, 20]).res == 10
    assert sdf_sphere(radius=8).res == 10
    assert sdf_circle2d(5).res == 10
    assert sdf_cuboid([20, 20, 20], res=0.5).res == 0.5, "a coarse but legal res is still legal"


# -- before sampling ----------------------------------------------------------------------------


def test_a_shape_finer_than_the_grid_is_refused_with_the_resolution_that_fits() -> None:
    """The guard that does the work (SPEC E-8), and the message has to be actionable.

    A 0.05mm cube at `res=10` falls between samples: libfive subdivides nothing, because the whole
    domain is already below `min_feature`, and the mesh comes back empty. The error names the
    shape's measurements, the cell size, and `res=40`.
    """
    tiny = sdf_cuboid([0.05, 0.05, 0.05])
    with pytest.raises(Bosl2ValueError) as refusal:
        tiny.mesh()
    message = str(refusal.value)
    assert "res=10" in message
    assert "0.1mm" in message, "the cell size is what makes the refusal make sense"
    assert "0.05 x 0.05 x 0.05" in message
    assert "res=40" in message, "a refusal without the value that works is a dead end"


def test_the_same_shape_meshes_once_the_resolution_can_carry_it() -> None:
    """And the refusal lifts at exactly the resolution it named -- the other half of the claim.

    What is asserted is the sampled interior, not that a handle came back: the field has to have
    an inside at that resolution, spanning most of the 0.05mm the cube measures.
    """
    for res in (40, 400):
        points, _faces = sdf_cuboid([0.05, 0.05, 0.05], res=res).mesh().mesh()
        assert len(points) > 100, f"res={res} found {len(points)} points inside a 0.05mm cube"
        span = max(p[0] for p in points) - min(p[0] for p in points)
        assert 0.025 < span <= 0.05, f"res={res} sampled an interior {span:g}mm across, not 0.05"


def test_the_boundary_is_two_cells_and_it_is_not_a_fudge() -> None:
    """Exactly `MIN_CELLS_ACROSS` cells passes; a hair under refuses.

    One cell holds one surface crossing per edge, so a shape narrower than two has no room for an
    inside between its two surfaces. At `res=10` that is 0.2mm.
    """
    points, _faces = sdf_cuboid([0.2, 0.2, 0.2]).mesh().mesh()
    span = max(p[2] for p in points) - min(p[2] for p in points)
    assert 0.1 < span <= 0.2, f"two cells across sampled an interior {span:g}mm deep"
    with pytest.raises(Bosl2ValueError, match=r"under 2 sample cells"):
        sdf_cuboid([0.2, 0.2, 0.1999]).mesh()


def test_the_resolution_is_not_a_pitch_and_the_refusal_says_which_way_round_it_is() -> None:
    """The mistake the engine's own documentation invites, caught with a message that explains it.

    PythonSCAD's `frep` docstring reads `frep(exp, min=..., max=..., res=0.1)`, which looks like a
    0.1mm pitch. It is not: `res=0.1` is a tenth of a sample per millimetre, so a 10mm cell, and a
    20mm box at that resolution is two cells across the whole model.
    """
    with pytest.raises(Bosl2ValueError) as refusal:
        sdf_cuboid([20, 20, 20], res=0.05).mesh()
    message = str(refusal.value)
    assert "1/0.05 = 20mm" in message, message
    assert "res=1 or finer" in message


def test_a_flat_solid_says_it_is_flat_rather_than_naming_a_resolution() -> None:
    """A zero extent is not a resolution problem and no `res` would fix it (SPEC E-5).

    It is the same class of answer -- a call that cannot produce what it describes -- so it raises
    here too, but pointing at the thickness rather than at the grid.
    """
    flat = SdfSolid(lambda _x, _y, z: z, [0.0, 0.0, 0.0], [20.0, 20.0, 0.0])
    with pytest.raises(Bosl2ValueError, match=r"flat in z and has no volume"):
        flat.mesh()


def test_a_thin_extrusion_of_a_2d_shape_is_caught_too() -> None:
    """The 2-D side reaches the same guard, because extruding is what makes it a solid."""
    with pytest.raises(Bosl2ValueError, match=r"res=10 cannot carry this solid"):
        sdf_circle2d(5).extrude(0.05).mesh()
    points, _faces = sdf_circle2d(5, res=40).extrude(0.05, res=40).mesh().mesh()
    thickness = max(p[2] for p in points) - min(p[2] for p in points)
    width = max(p[0] for p in points) - min(p[0] for p in points)
    assert 0.025 < thickness <= 0.05, f"the 0.05mm extrusion sampled {thickness:g}mm thick"
    assert width > 8.0, f"a 10mm circle sampled {width:g}mm across"


# -- at the readback ----------------------------------------------------------------------------


def test_a_field_that_meshes_to_nothing_says_so() -> None:
    """The last moment anything can be known: the mesh came back with nothing in it.

    An empty field is the usual cause -- a difference or an intersection that removed
    everything -- and it is worth an error for the same reason: `plate - plate` returning a shape
    that exports as an empty STL is the silent wrong answer E-5 is about. The message cannot tell
    the two causes apart, so it names both and says how to distinguish them.
    """
    plate = sdf_cuboid([20, 20, 4])
    with pytest.raises(Bosl2ValueError, match=r"meshed to nothing at res=10"):
        (plate - sdf_cuboid([20, 20, 4]))._baked()


def test_an_ordinary_solid_still_bakes() -> None:
    """The control on the readback guard."""
    assert sdf_cuboid([20, 20, 20])._baked() is not None
    with use_backend("sdf"):
        assert cuboid([20, 20, 20]).bounds().width == pytest.approx(20.0)


# -- the façade --------------------------------------------------------------------------------


def test_the_refusal_arrives_through_the_facade_as_well() -> None:
    """A caller inside `use_backend("sdf")` never names the backend module, so test that door too."""
    with use_backend("sdf"), pytest.raises(Bosl2ValueError, match=r"samples per millimetre"):
        cuboid([20, 20, 20], res=0)
    with use_backend("sdf"), pytest.raises(Bosl2ValueError, match=r"cannot carry this solid"):
        cuboid([0.05, 0.05, 0.05]).vnf()


def test_the_csg_backend_is_untouched_by_any_of_this() -> None:
    """`res` is the SDF backend's control and the CSG backend ignores it (SPEC R-3).

    So none of these guards may fire there -- a 0.05mm CSG cuboid is a perfectly good tiny mesh.
    """
    assert cuboid([0.05, 0.05, 0.05]).bounds().width == pytest.approx(0.05)
    assert math.isfinite(cuboid([0.05, 0.05, 0.05]).vnf().volume())


# -- a part of a composition, which the result's own extent cannot show -------------------------


def test_a_cutter_below_the_grid_is_refused_naming_the_cutter() -> None:
    """The case the request was actually about: *parts* of the output going missing.

    A 0.04mm cutter taken out of a 50mm plate leaves a 50mm result, so every guard above passes
    and the hole is simply not in the mesh. Measuring what came back cannot reveal it -- the plate
    is exactly the plate that was asked for. What the difference knows, and records, is how small
    the cutter was.
    """
    plate = sdf_cuboid([50, 50, 4])
    with pytest.raises(Bosl2ValueError) as refusal:
        (plate - sdf_cyl(radius=0.02, height=10)).mesh()
    message = str(refusal.value)
    assert "a cutter in this difference" in message
    assert "0.04mm across" in message
    assert "res=50" in message, "the resolution that would cut the hole"


def test_a_union_term_below_the_grid_is_refused_naming_the_term() -> None:
    """The same for a lug that will not appear on the part it was unioned onto."""
    plate = sdf_cuboid([50, 50, 4])
    with pytest.raises(Bosl2ValueError, match=r"a part of this union"):
        (plate | sdf_cyl(radius=0.02, height=10)).mesh()


def test_an_ordinary_hole_is_not_refused() -> None:
    """The control, and the one that matters most: normal modelling must stay silent.

    A 6mm hole in a plate is 60 cells across at the default resolution. If this ever starts
    raising, the guard has become a nuisance rather than a check.
    """
    plate = sdf_cuboid([50, 50, 4])
    drilled = plate - sdf_cyl(radius=3, height=10)
    assert drilled._finest_part == (6.0, "a cutter in this difference")
    points, _faces = drilled.mesh().mesh()
    assert len(points) > 100, f"a drilled plate sampled {len(points)} interior points"


def test_scaling_the_composition_up_lifts_the_refusal() -> None:
    """Building below the grid and scaling up is legal, so the recorded figure has to scale too.

    `res` is fixed at construction (SPEC R-6) and what gets sampled is the final shape, so a
    0.04mm cutter scaled 100x is a 4mm hole and the mesh will have it. A guard that refused on the
    figure it recorded at composition time would outlive the problem it was reporting.
    """
    plate = sdf_cuboid([0.5, 0.5, 0.04])
    composed = plate - sdf_cuboid([0.04, 0.04, 1.0])
    with pytest.raises(Bosl2ValueError, match=r"cannot carry"):
        composed.mesh()
    grown = composed.scale(100)
    assert grown._finest_part == (4.0, "a cutter in this difference")
    points, _faces = grown.mesh().mesh()
    assert len(points) > 100, f"the scaled composition sampled {len(points)} interior points"


def test_a_transform_that_cannot_resize_a_feature_keeps_the_refusal() -> None:
    """Rotating or moving a composition does not make its missing hole appear.

    This is the half that would fail silently if the record were dropped on transform: the refusal
    would depend on whether the caller happened to rotate afterwards.
    """
    plate = sdf_cuboid([50, 50, 4])
    composed = plate - sdf_cyl(radius=0.02, height=10)
    for moved in (composed.rotate([0, 0, 45]), composed.translate([5, 0, 0]), composed.mirror([1, 0, 0])):
        with pytest.raises(Bosl2ValueError, match=r"a cutter in this difference"):
            moved.mesh()


def test_a_part_nested_three_booleans_deep_still_reaches_the_mesh() -> None:
    """The record composes, so a feature does not become invisible by being buried."""
    plate = sdf_cuboid([50, 50, 4])
    stack = ((plate - sdf_cyl(radius=0.02, height=10)) | sdf_cuboid([10, 10, 4])) - sdf_cuboid([5, 5, 10])
    assert stack._finest_part == (0.04, "a cutter in this difference")
    with pytest.raises(Bosl2ValueError, match=r"0.04mm across"):
        stack.mesh()


# -- and which of the two failures it was (T151) ------------------------------------------------


def test_an_empty_mesh_from_a_field_with_material_in_it_blames_the_resolution() -> None:
    """The readback guard used to name both causes and ask the caller to re-mesh to tell them apart.

    The field answers it. A slab 2.4mm thick inside a 20mm box at `res=5` passes every guard
    before this one -- its box is 20mm across, nothing was composed from a smaller part -- and
    still meshes to nothing, because the sampler's cells straddle it. Probing finds material, which
    **proves** the field is not empty, so the resolution is the problem and the message says so
    instead of offering two possibilities.
    """
    slab = SdfSolid(
        lambda _x, _y, z: lv.max(z - 1.2, -1.2 - z),
        [-10.0, -10.0, -10.0],
        [10.0, 10.0, 10.0],
        res=5,
    )
    with pytest.raises(Bosl2ValueError) as refusal:
        slab._baked()
    message = str(refusal.value)
    assert "the field is not empty" in message
    assert "there is material at" in message
    assert "0.2mm" in message, "the cell size at res=5"


def test_an_empty_mesh_from_an_empty_field_says_that_instead() -> None:
    """The other branch, and the one that must not over-claim.

    A probe proves presence, never absence, so finding nothing cannot mean "empty" -- it means
    these samples missed. The message says the field is empty "or very nearly so", names the usual
    cause, and still offers the resolution as the alternative. Hedging exactly where the evidence
    runs out is the point.
    """
    plate = sdf_cuboid([20, 20, 4])
    with pytest.raises(Bosl2ValueError) as refusal:
        (plate - sdf_cuboid([20, 20, 4]))._baked()
    message = str(refusal.value)
    assert "found no material" in message
    assert "empty or very nearly so" in message
    assert "removed everything" in message


def test_the_probe_proves_presence_and_says_nothing_else() -> None:
    """`find_material` returns a point that is material, or None that means "these samples missed".

    Asserted directly, because the whole design rests on the asymmetry: the point it returns is
    evaluated and negative, and a None is not evidence of an empty field. The second case here is
    a solid the probe genuinely misses -- a 0.02mm slab in a 20mm box -- which is the thing a
    refusal must never be built on.
    """
    ball = sdf_sphere(radius=8)
    inside = find_material(ball._sdf_fn, ball.mn, ball.mx)
    assert inside is not None
    tree = ball._sdf_fn(lv.x(), lv.y(), lv.z())
    assert float(tree(*inside)) < 0.0, f"the probe returned {inside}, which is not inside the field"

    sliver = SdfSolid(lambda _x, _y, z: lv.max(z - 0.01, -0.01 - z), [-10.0] * 3, [10.0] * 3, res=5)
    assert find_material(sliver._sdf_fn, sliver.mn, sliver.mx) is None, "the probe cannot see a 0.02mm slab"
