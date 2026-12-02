# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause
# DocCategory: internal

"""What a sampling resolution can carry, and what it silently loses (SPEC E-8, R-8).

``res`` is the SDF backend's one quality control, and until T149 nothing checked it. What it
means is not a matter of taste -- it is fixed by the engine, two layers down, and worth writing
down because every message here quotes it:

* ``pybosl2.sdf`` meshes through PythonSCAD's ``frep(expression, mn, mx, res)``, whose
  ``FrepNode`` calls ``libfive_tree_render_mesh_st(tree, region, res)``;
* that C entry point does one thing with the number -- ``settings.min_feature = 1 / res`` --
  and libfive's octree stops subdividing once every side of a cell is below ``min_feature``.

So **``res`` is samples per millimetre and ``1/res`` is a length**: the finest feature the mesher
will resolve. Higher is finer, which is what this library's docstrings have always said, and the
default ``res=10`` means features down to 0.1 mm. A solid thinner than that is not approximated
roughly -- it falls between the samples and is simply not there, which is the failure E-8 exists
to turn into an error.

Two things this cannot see, recorded rather than implied.

**A thin feature *inside* a large solid** -- a 0.05 mm wall in a 50 mm box -- is below the grid
while the solid's own extent is not. The reason is not that the field cannot be read: a libfive
``Shape`` is callable at a point (``Shape.__call__`` -> ``libfive_tree_eval_f``), which is the
route `tests/field_probe.py` has always used and works the same in production. The reason is what
a probe can *prove*. A refusal needs the absence of a thick part, and sampling can only establish
presence: to show that nothing in a solid is two cells thick, the probe has to be at least as fine
as the mesh grid it is checking, which is 1/res pitch -- 1.25e8 evaluations for a 50 mm solid at
``res=10``, more work than the mesh it was protecting. A coarser probe can only guess, and E-8
exists to stop guesses being handed back as answers. *The asymmetry has one use, and
:func:`find_material` is it: on a path that has already failed, proving presence is exactly what
distinguishes an unresolvable field from an empty one (T151).*

**A mesh that comes back smaller than its analytic box** is not evidence either, because a
conservative box is legal here: `pie_slice` stores the full disc's bounds by design (PAR-5,
``BOUNDS_NOT_YET_EXACT``), so "shorter than its box" cannot mean "geometry was lost".
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from pybosl2.exceptions import Bosl2ValueError

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from typing import Any

__all__ = [
    "MIN_CELLS_ACROSS",
    "find_material",
    "min_feature",
    "refuse_bad_res",
    "refuse_lost_part",
    "refuse_resolution_too_coarse",
    "res_for",
]

#: How many of libfive's finest cells a shape has to span before it can be meshed at all. One cell
#: holds one surface crossing per edge, so a shape narrower than two of them has no room for an
#: inside between its two surfaces: the octree never subdivides and the result is a few stray
#: triangles or nothing. Two is the floor, not a quality target -- a feature wants several cells to
#: *look* right, and the message says so.
MIN_CELLS_ACROSS = 2


def min_feature(res: float) -> float:
    """Return the finest feature *res* can resolve, in millimetres.

    Args:
        res: the sampling resolution, in samples per millimetre.

    Returns:
        ``1 / res`` -- libfive's own ``min_feature``, the size at which its octree stops
        subdividing.

    Examples:
        >>> min_feature(10)
        0.1
        >>> min_feature(0.1)
        10.0

    """
    return 1.0 / float(res)


def res_for(extent: float) -> int:
    """Return the coarsest resolution that can carry a shape *extent* millimetres across.

    Args:
        extent: the smallest extent the shape has, in millimetres.

    Returns:
        The smallest whole ``res`` for which the shape spans :data:`MIN_CELLS_ACROSS` cells.

    Examples:
        >>> res_for(0.05)
        40
        >>> res_for(20)
        1

    """
    return max(1, math.ceil(MIN_CELLS_ACROSS / float(extent)))


def refuse_bad_res(res: object) -> None:
    """Raise unless *res* is a positive, finite number (SPEC E-4, R-8).

    Nothing checked this until T149, and all three of the wrong answers built a shape that failed
    somewhere else or nowhere visible: ``res=0`` hands libfive ``min_feature = 1/0``, ``res=-4`` a
    negative cell size, and a NaN propagates into the octree bounds.

    Args:
        res: the value a caller passed as ``res``.

    Raises:
        Bosl2ValueError: If *res* is not a number, or is not positive and finite.

    """
    if isinstance(res, bool) or not isinstance(res, (int, float)):
        raise Bosl2ValueError(
            f"res must be a number of samples per millimetre, not {type(res).__name__} "
            f"({res!r}). Higher is finer; the default is res=10, which resolves features down "
            f"to 0.1mm."
        )
    if not math.isfinite(res) or res <= 0:
        raise Bosl2ValueError(
            f"res={res!r} is not a sampling resolution: it is samples per millimetre, so it must "
            f"be a positive, finite number. Higher is finer -- res=10 (the default) resolves "
            f"features down to 1/10 = 0.1mm, res=50 down to 0.02mm."
        )


def refuse_resolution_too_coarse(
    mn: "Sequence[float]", mx: "Sequence[float]", *, res: float, what: str = "this shape"
) -> None:
    """Raise when the grid *res* sets cannot carry a shape this small (SPEC E-8, R-8).

    The check is the one thing a field knows about itself without being sampled: its own extent
    against the cell size. A shape narrower than :data:`MIN_CELLS_ACROSS` cells in any axis is not
    meshed coarsely, it is **lost**, and a caller who gets an empty viewport or an empty STL has no
    way to tell that from a modelling mistake. So it is an error, and the error names the
    resolution that would carry the shape.

    Args:
        mn: the low corner of the shape's sampling domain.
        mx: the high corner.
        res: the sampling resolution the shape was built with.
        what: how to name the shape in the message ("this solid", "this 2-D shape").

    Raises:
        Bosl2ValueError: If any extent is below ``MIN_CELLS_ACROSS / res``, or is not positive.

    """
    extents = [float(b) - float(a) for a, b in zip(mn, mx, strict=True)]
    cell = min_feature(res)
    floor = MIN_CELLS_ACROSS * cell
    if min(extents) >= floor:
        return
    axes = "xyz"
    thinnest = min(range(len(extents)), key=lambda i: extents[i])
    measured = " x ".join(f"{e:g}" for e in extents)
    if extents[thinnest] <= 0:
        raise Bosl2ValueError(
            f"{what} measures {measured}mm, so it is flat in {axes[thinnest]} and has no volume "
            f"to mesh. Give it a thickness, or keep it as a 2-D shape and extrude that."
        )
    wanted = res_for(extents[thinnest])
    raise Bosl2ValueError(
        f"res={res:g} cannot carry {what}: it resolves nothing finer than 1/{res:g} = {cell:g}mm, "
        f"and the shape measures {measured}mm, so its {axes[thinnest]} extent is under "
        f"{MIN_CELLS_ACROSS} sample cells and libfive would mesh it to nothing rather than to "
        f"something coarse. Pass res={wanted} or finer (several cells per feature if it should "
        f"look smooth), or build the shape at a larger scale."
    )


def refuse_lost_part(finest: "tuple[float, str] | None", *, res: float) -> None:
    """Raise when a *part* of a composed shape is below the grid, so it will not appear (SPEC E-8).

    A shape's own extent cannot show this. A 0.04mm cutter taken out of a 50mm plate leaves a 50mm
    result, and the hole it should have made is not in the mesh -- the one thing a caller cannot
    see by measuring what they got back. What the booleans record as they compose is the smallest
    operand they were handed, which is all this needs to say so.

    It is recorded at composition and checked at meshing, not refused on the spot, because the
    figure can still change: ``scale()`` multiplies it, so building small and scaling up -- which
    is legal, since `res` is fixed at construction (R-6) and the result is what gets sampled --
    keeps working. A transform that cannot change a feature's size carries the figure unchanged.

    Args:
        finest: the ``(extent, description)`` a composition recorded, or None.
        res: the sampling resolution the shape will be meshed at.

    Raises:
        Bosl2ValueError: If that part is under :data:`MIN_CELLS_ACROSS` cells across.

    """
    if finest is None:
        return
    size, what = finest
    cell = min_feature(res)
    if size >= MIN_CELLS_ACROSS * cell:
        return
    raise Bosl2ValueError(
        f"res={res:g} cannot carry {what}: it measures {size:g}mm across, under "
        f"{MIN_CELLS_ACROSS} sample cells of {cell:g}mm, so it will not appear in the mesh at all "
        f"while the shape around it will -- which is the one kind of missing geometry measuring "
        f"the result cannot reveal. Pass res={res_for(size)} or finer, or make that feature larger."
    )


def find_material(
    sdf_fn: "Callable[..., Any]", mn: "Sequence[float]", mx: "Sequence[float]", *, grid: int = 12
) -> list[float] | None:
    """Return a point inside the field, or None if this probe found none (SPEC E-8).

    **This proves presence and nothing else.** A point it returns is material: the field was
    evaluated there and came back negative. A None means only that these samples missed, not that
    the solid is empty -- which is why the result is used to sharpen a message rather than to
    decide a refusal. The module docstring has the arithmetic on why the sound direction is the
    expensive one.

    It exists for the one path where that asymmetry is enough: a mesh has already come back empty,
    and the caller needs to know whether they wrote a field with nothing in it (`plate - plate`) or
    a field whose features are finer than the grid. Finding material settles it. The cost is paid
    only there, after a failure, so a modest grid is the right size.

    A libfive ``Shape`` is callable at a point -- ``Shape.__call__`` dispatches to
    ``libfive_tree_eval_f`` -- so the tree is built once here and evaluated ``grid ** 3`` times,
    which is the same route `tests/field_probe.py` samples with.

    Args:
        sdf_fn: the field, as a callable of three coordinates.
        mn: the low corner of the region to look in.
        mx: the high corner.
        grid: samples per axis; ``grid ** 3`` evaluations in all.

    Returns:
        The first interior point found, as ``[x, y, z]``, or None.

    """
    from pybosl2.sdf._libfive import lv

    try:
        tree = sdf_fn(lv.x(), lv.y(), lv.z())
    except Exception:  # pragma: no cover - a field that cannot even be built has nothing to probe
        return None
    steps = [
        [float(a) + (float(b) - float(a)) * k / (grid - 1) for k in range(grid)] for a, b in zip(mn, mx, strict=True)
    ]
    for x in steps[0]:
        for y in steps[1]:
            for z in steps[2]:
                try:
                    if float(tree(x, y, z)) < 0.0:
                        return [x, y, z]
                except Exception:  # pragma: no cover - an unevaluable tree is not a probe result
                    return None
    return None
