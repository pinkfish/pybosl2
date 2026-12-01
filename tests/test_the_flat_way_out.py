# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""A flat part has a way out of the library too (T147, SPEC S-51, S-53, S-54).

Three of the 51 parts build an outline rather than a solid -- `SpurGear2d`, `Rack2d`,
`TorxMask2d` -- and they had no delegating surface at all: each spelled out its own ``show`` and
had no ``export`` or ``bounds``. T144 recorded the gap and left it, because *"closing it means
deciding what a 2-D part's export writes, which is a decision and not a delegation"*.

**The decision is that it writes a drawing**, in SVG, written by pybosl2 itself from the ring
points. Three measurements made it rather than taste:

* **A mesh is the wrong answer and the suffix says so.** An outline has no thickness, so a flat
  part asked for an STL refuses and names ``linear_extrude`` -- the same shape of answer S-9 asks
  for everywhere else. A solid asked for an SVG refuses the other way and names ``projection()``.
* **SVG was in the "a CAD kernel's own format" list and does not belong there.** It is text
  describing closed rings, no more a kernel's format than an ASCII STL is, and this library
  already *read* it (`pybosl2.svg`) while S-54 said it could not write it. DXF stays refused, for
  a reason that is about checking rather than taste: nothing in the dependency set can read a DXF
  back, and a format nobody can read back is how a broken file ships.
* **What is written can be read back, point for point.** ``svgelements`` is a hard dependency, so
  every file these tests write is re-read through `pybosl2.svg` and compared against the outline
  that was modelled. The residual is the writer's ten-significant-digit formatting, 5e-9 mm.

The reader had to be fixed before any of that could be checked, and the bug was worth the trip:
`_viewbox_geometry` clipped the drawing to the viewBox *numbers* while the rings arrive in
viewport coordinates, so a drawing whose box is not at the origin was clipped away entirely and
one whose root declares millimetres was clipped to 7% of itself. That is every file Inkscape,
Illustrator or OpenSCAD writes, and it is what this library writes now too.
"""

from __future__ import annotations

import pathlib
import re
from typing import TYPE_CHECKING, Any

import numpy as np
import pytest

from pybosl2 import Path2D, Region, cuboid, use_backend
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.export import format_for, format_for_2d, write_outlines
from pybosl2.parts import Rack2d, SpurGear2d, TorxMask2d
from pybosl2.parts._buildable import Buildable, Buildable2D
from pybosl2.svg import svg_outlines

if TYPE_CHECKING:
    from collections.abc import Callable

#: The three parts whose `shape` is an outline, with arguments that give each a real extent.
FLAT_PARTS: dict[str, Callable[[], Any]] = {
    "SpurGear2d": lambda: SpurGear2d(mod=5, teeth=12),
    "Rack2d": lambda: Rack2d(mod=2, teeth=8, height=6),
    "TorxMask2d": lambda: TorxMask2d(size=30),
}

#: ``svgelements`` resolves one millimetre to this many px. It is 96/25.4 = 3.779527559 rounded to
#: seven digits, and the difference is why a round trip through it lands at 5e-7 relative rather
#: than exactly -- see `test_the_drawing_is_in_millimetres`, which measures the constant instead of
#: trusting this comment.
PX_PER_MM = 3.7795296

#: What the writer's ``%.10g`` coordinates cost, measured over all three parts: 5e-9 mm.
FORMATTING_LOSS = 1e-7


def _viewbox(text: str) -> list[float]:
    """The four viewBox numbers of a written drawing."""
    match = re.search(r'viewBox="([-\d.eE]+) ([-\d.eE]+) ([-\d.eE]+) ([-\d.eE]+)"', text)
    assert match is not None, f"no viewBox in the drawing:\n{text[:200]}"
    return [float(v) for v in match.groups()]


def _read_back(file: pathlib.Path) -> list[np.ndarray]:
    """The rings of a drawing this library wrote, mapped back to the millimetres it was given.

    The reader hands back VIEWPORT coordinates: the viewBox origin moved to the corner and one
    millimetre scaled to `PX_PER_MM` px. Both halves are undone here rather than hidden in a
    tolerance, so what the comparison asserts is the geometry and not the convention.
    """
    viewbox = _viewbox(file.read_text())
    return [
        np.column_stack([ring[:, 0] / PX_PER_MM + viewbox[0], ring[:, 1] / PX_PER_MM - viewbox[1]])
        for ring in (np.asarray(r) for r in svg_outlines(str(file)))
    ]


# -- the delegating surface ---------------------------------------------------------------------


def test_the_flat_parts_take_their_surface_from_the_flat_mixin() -> None:
    """PLAN O-1c again, on the three parts that had been left out of it.

    The point of a mixin is that none of the three spells these out. `SpurGear2d` is allowed one
    override -- `region`, because its bore is a second ring -- and that is the hook the mixin
    declares for exactly this, not a per-class copy of `show`.
    """
    for name in FLAT_PARTS:
        cls = {"SpurGear2d": SpurGear2d, "Rack2d": Rack2d, "TorxMask2d": TorxMask2d}[name]
        assert issubclass(cls, Buildable2D), f"{name} is not Buildable2D"
        assert not issubclass(cls, Buildable), f"{name} is flat; Buildable's surface is a mesh's"
        for call in ("show", "export", "bounds"):
            assert getattr(cls, call) is getattr(Buildable2D, call), (
                f"{name}.{call} is not Buildable2D.{call}; the delegating surface has drifted"
            )


def test_a_flat_part_has_no_mesh_and_does_not_pretend_to() -> None:
    """`vnf` is the one of the four that is right to be absent (SPEC S-51).

    An outline has no mesh until a caller gives it a height, and that is a decision -- the same
    reason `pybosl2.export.write_mesh` refuses to mesh a shape for you. The friendly form of the
    answer is the export refusal below, which names the extrusion; a `vnf()` that returned
    something would have had to invent a thickness.
    """
    for name, build in FLAT_PARTS.items():
        assert not hasattr(build(), "vnf"), f"{name} grew a vnf(); an outline has no mesh"


@pytest.mark.parametrize("name", sorted(FLAT_PARTS))
def test_a_flat_part_measures_and_writes_without_being_opened(name: str, tmp_path: pathlib.Path) -> None:
    """SPEC S-51: the caller never reaches inside. `part.bounds()`, not `part.shape.bounds()`."""
    part = FLAT_PARTS[name]()
    box = part.bounds()
    assert min(box.width, box.length) > 0, f"{name} measures {box}"
    assert (box.width, box.length) == (part.shape.bounds().width, part.shape.bounds().length)
    written = part.export(tmp_path / f"{name}.svg")
    assert written.stat().st_size > 0
    assert written.read_text().startswith("<?xml")


def test_the_drawing_a_part_shows_is_the_drawing_it_writes() -> None:
    """One source for all three calls, so a part with a hole keeps it in every one of them.

    `SpurGear2d` is the case: its bore is a second ring, and a gear cut without its bore is the
    wrong part. `region()` is where that lives, which is why the mixin delegates to it rather than
    to `shape`.
    """
    assert len(SpurGear2d(mod=5, teeth=12, shaft_diam=10).region()) == 2
    assert len(SpurGear2d(mod=5, teeth=12).region()) == 1, "no bore is one ring, not an empty hole"
    assert len(Rack2d(mod=2, teeth=8, height=6).region()) == 1


# -- what the drawing says ----------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(FLAT_PARTS))
def test_the_drawing_is_the_outline_that_was_modelled(name: str, tmp_path: pathlib.Path) -> None:
    """Point for point, in order, in millimetres -- not "close enough to look right".

    This is the measurement the whole decision rests on: the file is read back through
    `pybosl2.svg`, which is a separate implementation reading a separate format, and every point
    lands on the point that was written. The residual is the ten-significant-digit formatting.
    """
    part = FLAT_PARTS[name]()
    file = part.export(tmp_path / f"{name}.svg")
    rings = _read_back(pathlib.Path(file))
    assert len(rings) == len(part.region()), f"{len(rings)} rings back, {len(part.region())} written"
    modelled = np.asarray(part.shape.to_list)
    outline = max(rings, key=len)
    assert len(outline) == len(modelled), f"{len(outline)} points back, {len(modelled)} written"
    deviation = float(np.abs(outline - modelled).max())
    assert deviation < FORMATTING_LOSS, f"{name} came back {deviation:.3e} mm off, point for point"


def test_the_drawing_is_in_millimetres(tmp_path: pathlib.Path) -> None:
    """A laser cutter reads a drawing's size from its root, so the root carries the unit.

    ``width="72.9mm"`` with a viewBox of the same number of user units is what makes one user unit
    one millimetre -- the convention OpenSCAD's own SVG export uses. The reader's px scaling is
    measured here rather than assumed, because `PX_PER_MM` is a comment and this is the control
    on it.
    """
    part = SpurGear2d(mod=5, teeth=12)
    text = pathlib.Path(part.export(tmp_path / "gear.svg")).read_text()
    declared = float(re.search(r'width="([-\d.eE]+)mm"', text).group(1))  # type: ignore[union-attr]
    assert declared == pytest.approx(part.bounds().width, abs=1e-6), "the file names the wrong size"
    assert _viewbox(text)[2] == pytest.approx(declared, abs=1e-9), "1 user unit is not 1 mm"
    raw = np.asarray(max(svg_outlines(str(tmp_path / "gear.svg")), key=len))
    scale = (raw[:, 0].max() - raw[:, 0].min()) / declared
    assert scale == pytest.approx(PX_PER_MM, rel=1e-7), f"svgelements reads {scale} px per mm"
    assert scale == pytest.approx(96 / 25.4, rel=1e-5), "px per mm is 96 dpi, to svgelements' digits"


def test_a_hole_is_one_element_and_the_even_odd_rule(tmp_path: pathlib.Path) -> None:
    """Nesting means "hole" only WITHIN one element, so every ring goes in one ``<path>``.

    Splitting them would not show up in this library's own reader -- `region_from_svg` pools
    same-colour shapes into one even-odd layer, measured -- but it would in every renderer, where
    a second black ring painted over the first is a solid disc and the bore is gone. So the
    structure is what is asserted, and the hole surviving the round trip is the second half.
    """
    gear = SpurGear2d(mod=5, teeth=12, shaft_diam=10)
    file = pathlib.Path(gear.export(tmp_path / "bored.svg"))
    text = file.read_text()
    assert text.count("<path") == 1, "the rings were split across elements; a renderer loses the hole"
    assert text.count("M ") == 2, "two rings, two subpaths"
    assert 'fill-rule="evenodd"' in text
    polygons = list(Region.from_svg(str(file)).to_shapely().geoms)
    assert [len(p.interiors) for p in polygons] == [1], "the bore did not survive the round trip"


def test_a_drawing_needs_no_backend_at_all(tmp_path: pathlib.Path) -> None:
    """SPEC A-2/S-54: ring points are data, so writing them involves no runtime and no backend.

    Inside `use_backend("sdf")` as much as outside it -- the one place a 2-D part's surface is
    backend-bound is `show`, which needs 2-D geometry.
    """
    part = TorxMask2d(size=30)
    with use_backend("sdf"):
        written = part.export(tmp_path / "torx_sdf.svg")
    assert written.read_text() == pathlib.Path(part.export(tmp_path / "torx_csg.svg")).read_text()


def test_a_path_and_a_region_are_both_a_way_out(tmp_path: pathlib.Path) -> None:
    """The methods the parts delegate to, used directly (SPEC S-53).

    A `Path2D` is a closed outline as far as a drawing goes, whatever `closed=` says, because that
    is what `polygon()` would build from it.
    """
    square = Path2D([[0, 0], [10, 0], [10, 5], [0, 5]], closed=False)
    one = pathlib.Path(square.export(tmp_path / "open.svg")).read_text()
    other = pathlib.Path(Path2D(square.to_list, closed=True).export(tmp_path / "closed.svg")).read_text()
    assert one == other, "closed= changed the drawing; a drawing has no open outline"
    assert one.count("Z") == 1, "the ring was not closed"
    window = Path2D([[2, 2], [8, 2], [8, 3], [2, 3]], closed=True)
    region = Region.even_odd([Path2D(square.to_list, closed=True), window])
    text = pathlib.Path(region.export(tmp_path / "region.svg")).read_text()
    assert text.count("M ") == 2


# -- the refusals -------------------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(FLAT_PARTS))
def test_a_mesh_format_names_the_extrusion_that_would_make_one(name: str, tmp_path: pathlib.Path) -> None:
    """SPEC S-9: the message names the fix. An outline has no thickness to mesh."""
    with pytest.raises(Bosl2ValueError, match=r"linear_extrude"):
        FLAT_PARTS[name]().export(tmp_path / "part.stl")


def test_a_solid_asked_for_a_drawing_names_the_projection(tmp_path: pathlib.Path) -> None:
    """The refusal the other way round, and it is not "unknown format" -- this library writes SVG.

    Which 2-D view of a solid is wanted is the caller's decision, the same way meshing a field is
    (SPEC B-5), so the exporter names `projection()` rather than picking one.
    """
    with pytest.raises(Bosl2ValueError, match=r"projection\(\)"):
        cuboid([10, 10, 10]).export(tmp_path / "box.svg")
    with pytest.raises(Bosl2ValueError, match=r"2-D drawing format and this is a mesh"):
        format_for("box.svg")


def test_dxf_says_what_is_missing_rather_than_being_written_on_faith() -> None:
    """SPEC S-54's refusal clause, with a reason about checking rather than about kernels.

    A DXF of closed polylines is no harder to write than this SVG. What is missing is a reader:
    nothing in the dependency set can open one, so a file written here could never be compared
    with the outline it came from -- and an unchecked writer is how a broken file ships.
    """
    with pytest.raises(Bosl2ValueError, match=r"nothing in the .*dependency set can read one back"):
        format_for_2d("gear.dxf")
    with pytest.raises(Bosl2ValueError, match=r"3MF is a CAD kernel's own format"):
        format_for("part.3mf")


def test_an_unknown_2d_format_names_what_is_written() -> None:
    with pytest.raises(Bosl2ValueError, match=r"cannot tell the 2-D format"):
        format_for_2d("gear.wibble")
    with pytest.raises(Bosl2ValueError, match=r"unknown 2-D format 'stl'"):
        format_for_2d("gear.svg", explicit="stl")
    assert format_for_2d("gear.out", explicit="svg") == "svg"
    assert format_for_2d("GEAR.SVG") == "svg"


def test_an_outline_with_no_area_is_refused_rather_than_drawn(tmp_path: pathlib.Path) -> None:
    """A drawing of nothing is a file a laser cutter accepts and does nothing with (SPEC S-55's half of this).

    Three ways to have no area, and each says which: too few points, a flat run of collinear
    points, and no rings at all. The 3-D point is the fourth, and it is a different mistake -- a
    `Path3D` has no drawing -- so it says so instead.
    """
    with pytest.raises(Bosl2ValueError, match=r"at least three"):
        write_outlines([[[0.0, 0.0], [1.0, 1.0]]], tmp_path / "two.svg")
    with pytest.raises(Bosl2ValueError, match=r"the outline is flat"):
        write_outlines([[[0.0, 0.0], [1.0, 0.0], [2.0, 0.0]]], tmp_path / "flat.svg")
    with pytest.raises(Bosl2ValueError, match=r"no outlines to write"):
        write_outlines([], tmp_path / "empty.svg")
    with pytest.raises(Bosl2ValueError, match=r"A 3-D path has no drawing"):
        write_outlines([[[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0]]], tmp_path / "3d.svg")
    with pytest.raises(Bosl2ValueError, match=r"finite \[x, y\] pairs"):
        write_outlines([[[0.0, 0.0], [float("inf"), 0.0], [1.0, 1.0]]], tmp_path / "inf.svg")


# -- the reader bug this uncovered --------------------------------------------------------------


#: A 20x10 rectangle inside a viewBox that starts at the origin, and the same rectangle drawn
#: where a box of "5 -12 20 10" puts it. Each row below carries the one its own box encloses: a
#: drawing outside its viewport is *meant* to be clipped, and mixing the two is how the first
#: draft of this table asserted that correct clipping was the bug.
_AT_ORIGIN = "M 0,0 L 20,0 L 20,10 L 0,10 Z"
_AWAY = "M 5,-2 L 25,-2 L 25,-12 L 5,-12 Z"


@pytest.mark.parametrize(
    ("name", "attributes", "drawing", "kept"),
    [
        ("at the origin, no unit", 'width="20" height="10" viewBox="0 0 20 10"', _AT_ORIGIN, 200.0),
        ("box away from the origin", 'width="20" height="10" viewBox="5 -12 20 10"', _AWAY, 200.0),
        ("millimetres", 'width="20mm" height="10mm" viewBox="0 0 20 10"', _AT_ORIGIN, 200.0 * PX_PER_MM**2),
        ("millimetres, box away", 'width="20mm" height="10mm" viewBox="5 -12 20 10"', _AWAY, 200.0 * PX_PER_MM**2),
        ("a size and no box", 'width="20mm" height="10mm"', _AWAY, 200.0),
    ],
)
def test_the_viewport_is_what_clips_not_the_viewbox_numbers(
    name: str, attributes: str, drawing: str, kept: float, tmp_path: pathlib.Path
) -> None:
    """The reader clipped to the viewBox numbers while the rings arrive in viewport coordinates.

    They are the same numbers only when the box starts at the origin and the root declares no
    physical size, which is how this repository's one SVG fixture happens to be written. The rest
    of the table was measured as it failed (T147): the row "box away from the origin" clipped 200
    units of area to **0**, and "millimetres" kept 200 of 2857 square px -- **7%** of the drawing,
    its lower-left corner -- because the rings had been scaled by 96/25.4 and the box had not.
    Those two rows are every file Inkscape, Illustrator and OpenSCAD write.

    The last row is the one piece of the old behaviour that is deliberately kept: a file with a
    size and no viewBox is not clipped at all, which is what `clip_to_viewbox` promises.
    """
    file = tmp_path / "viewbox.svg"
    file.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {attributes}><path d="{drawing}" fill="#000"/></svg>')
    clipped = Region.from_svg(str(file), clip_to_viewbox=True)
    unclipped = Region.from_svg(str(file), clip_to_viewbox=False)
    assert len(clipped) == 1, f"{name}: the drawing was clipped away"
    assert clipped.to_shapely().area == pytest.approx(kept, rel=1e-6), name
    assert clipped.to_shapely().area == pytest.approx(unclipped.to_shapely().area, rel=1e-9), (
        f"{name}: clipping a drawing that is inside its own viewport must be a no-op"
    )


def test_what_this_library_writes_this_library_reads(tmp_path: pathlib.Path) -> None:
    """The regression test in one line: a written drawing's viewBox never starts at the origin.

    It is centred on the part, because the part is centred on the origin -- so every file the
    exporter writes is the clipped-to-nothing case above. Writing an exporter against a reader
    that returned an empty region for its own output is how the bug was found.
    """
    file = pathlib.Path(TorxMask2d(size=30).export(tmp_path / "torx.svg"))
    assert _viewbox(file.read_text())[0] < 0, "the drawing is not centred; this test measures nothing"
    assert len(Region.from_svg(str(file))) == 1
    assert Region.from_svg(str(file)).to_shapely().area > 0
