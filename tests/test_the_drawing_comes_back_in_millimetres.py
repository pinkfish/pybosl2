# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""An imported drawing arrives in the units its file is written in (T148, SPEC S-41, S-53).

T147 fixed the viewBox clip and recorded what it would not fix: the rings came back in
**viewport px**, so a drawing that declares a physical size arrived 96/25.4 = 3.7795x larger than
the millimetres written in it. `svg_outlines`' docstring had been promising "the SVG's own USER
UNITS" since T15, which was true only of a file that declares no size -- and that is not what
Inkscape, Illustrator or OpenSCAD write, nor what `pybosl2.export` writes.

**The transform is undone now, and taken from `svgelements` rather than re-derived.** The root's
`Viewbox` carries `preserveAspectRatio`, so the transform that was *actually applied* is available
exactly -- including the genuinely non-uniform `scale(7.559, 3.780)` a `preserveAspectRatio="none"`
file gets, which a uniform re-derivation would have got wrong by the aspect ratio. Its inverse
recovers a file's own path coordinates to the digit.

Three things move together, which is why T147 left this alone rather than doing half of it:

* **the ring coordinates**, mapped once on the way out, after clipping -- the clip rectangle, the
  clip paths and the stroke buffering all stay in the space the points arrive in;
* **a stroke's width**, which `svgelements` scales by the same transform, so a 2-unit stroke in a
  millimetre file measured **60.47 x 7.56** and now measures **16 x 2**, the same as the identical
  unitless file;
* **the fragment count**, because `fs` is documented as a length in user units and was being
  compared against px lengths: the same circle at `fs=2` sampled **97** points in a millimetre
  file and **29** in a unitless one, and now samples 29 in both.

What does not move is every drawing that was already read correctly. A file whose viewBox starts
at the origin with no declared size has an identity transform, which is how this repository's
fixture and every inline document in `tests/test_svg.py` are written: the committed flag still
measures 600 x 400, and `tests/test_svg.py` passed unchanged through this task.
"""

from __future__ import annotations

import pathlib

import numpy as np
import pytest

from pybosl2 import Region
from pybosl2.parts import Rack2d, SpurGear2d, TorxMask2d
from pybosl2.svg import svg_element_groups, svg_outlines

#: The committed fixture, which declares `width="600" height="400"` and no viewBox -- so nothing
#: here touches it, and that is the point of asserting its box.
FIXTURE = pathlib.Path(__file__).parent / "svg_fixtures" / "flag_of_portugal.svg"

#: A triangle at known coordinates, written into each kind of root below.
TRIANGLE = "M 1,1 L 19,1 L 19,9 Z"

#: Every way a root can declare its size, with the drawing each one encloses. The expected answer
#: is the same for all of them -- the numbers in the file -- which is the whole claim.
ROOTS: dict[str, tuple[str, str]] = {
    "millimetres": ('width="20mm" height="10mm" viewBox="0 0 20 10"', TRIANGLE),
    "millimetres, box away from the origin": (
        'width="20mm" height="10mm" viewBox="5 -12 20 10"',
        "M 6,-11 L 24,-11 L 24,-3 Z",
    ),
    "no unit": ('width="20" height="10" viewBox="0 0 20 10"', TRIANGLE),
    "inches": ('width="2in" height="1in" viewBox="0 0 20 10"', TRIANGLE),
    "points": ('width="60pt" height="30pt" viewBox="0 0 20 10"', TRIANGLE),
    "a percentage": ('width="100%" height="100%" viewBox="0 0 20 10"', TRIANGLE),
    "letterboxed": ('width="40mm" height="10mm" viewBox="0 0 20 10"', TRIANGLE),
    "stretched": ('width="40mm" height="10mm" viewBox="0 0 20 10" preserveAspectRatio="none"', TRIANGLE),
    "no viewBox": ('width="20mm" height="10mm"', TRIANGLE),
}


def _write(tmp_path: pathlib.Path, name: str, attributes: str, drawing: str) -> pathlib.Path:
    file = tmp_path / f"{abs(hash(name))}.svg"
    file.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {attributes}><path d="{drawing}" fill="#000"/></svg>')
    return file


def _expected(drawing: str) -> np.ndarray:
    """The coordinates written in the file, Y negated the way `flip_y=True` returns them."""
    points = [p.split(",") for p in drawing.replace("M ", "").replace("L ", "").replace(" Z", "").split()]
    return np.asarray([[float(x), -float(y)] for x, y in points])


@pytest.mark.parametrize("name", sorted(ROOTS))
def test_the_rings_are_the_numbers_the_file_was_written_with(name: str, tmp_path: pathlib.Path) -> None:
    """Nine kinds of root, one answer: whatever the drawing says, to the digit.

    `inches` and `points` are in the table because the unit is not the point -- any declared
    physical size scales the viewport, and the factor differs per unit (an inch is 96 px, a point
    is 1.333). A reader that corrected only millimetres would pass the row above and fail these.
    """
    attributes, drawing = ROOTS[name]
    rings = svg_outlines(str(_write(tmp_path, name, attributes, drawing)))
    assert len(rings) == 1, f"{name}: {len(rings)} rings"
    deviation = float(np.abs(np.asarray(rings[0]) - _expected(drawing)).max())
    assert deviation < 1e-9, f"{name} came back {deviation:.3e} off the coordinates in the file"


def test_an_inkscape_page_measures_its_own_page(tmp_path: pathlib.Path) -> None:
    """The case that made this a task: an A4 drawing read 794 units wide, not 210.

    `width="210mm" height="297mm" viewBox="0 0 210 297"` is what Inkscape writes, and it is also
    the shape of file `pybosl2.export` writes. 210 is the number a caller then extrudes, offsets
    or lays out against millimetre parts, so it is the number this has to answer.
    """
    file = tmp_path / "a4.svg"
    file.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
        '<path d="M 10,10 L 200,10 L 200,287 L 10,287 Z" fill="#000"/></svg>'
    )
    box = Region.from_svg(str(file)).bounds()
    assert (box.width, box.length) == pytest.approx((190.0, 277.0), abs=1e-9)
    assert box.width != pytest.approx(190.0 * 96 / 25.4, rel=1e-3), "still in px"


def test_a_stroke_is_as_wide_as_the_file_says(tmp_path: pathlib.Path) -> None:
    """A stroke's width rides the same transform, so it had to come back through the same inverse.

    Measured before: a 2-unit stroke 16 long in a millimetre file came back **60.47 x 7.56**. The
    control is the identical unitless file, which was always right -- both now agree, which is
    what "user units" has to mean for a length as well as for a point.
    """
    boxes = {}
    for name, attributes in (
        ("millimetres", 'width="20mm" height="10mm" viewBox="0 0 20 10"'),
        ("no unit", 'width="20" height="10" viewBox="0 0 20 10"'),
    ):
        file = tmp_path / f"stroke_{name.replace(' ', '_')}.svg"
        file.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" {attributes}>'
            '<path d="M 2,5 L 18,5" fill="none" stroke="#f00" stroke-width="2"/></svg>'
        )
        box = svg_element_groups(str(file))[0][1][0].bounds()
        boxes[name] = (box.width, box.length)
    assert boxes["millimetres"] == pytest.approx((16.0, 2.0), abs=1e-6), boxes
    assert boxes["millimetres"] == pytest.approx(boxes["no unit"], abs=1e-6)


def test_the_fragment_count_does_not_depend_on_the_declared_size(tmp_path: pathlib.Path) -> None:
    """`fs` is a length in user units (SPEC §8.2), and it was being compared against px.

    So the same circle at `fs=2` sampled **97** points in a millimetre file and **29** in the
    identical unitless one -- the resolution arguments quietly meaning something different per
    file. The threshold is scaled into the arriving space now, so the counts agree.
    """
    counts = {}
    for name, attributes in (
        ("millimetres", 'width="20mm" height="20mm" viewBox="0 0 20 20"'),
        ("no unit", 'width="20" height="20" viewBox="0 0 20 20"'),
    ):
        file = tmp_path / f"circle_{name.replace(' ', '_')}.svg"
        file.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" {attributes}><circle cx="10" cy="10" r="8" fill="#000"/></svg>'
        )
        counts[name] = len(svg_outlines(str(file), fs=2.0)[0])
    assert counts["millimetres"] == counts["no unit"], counts
    assert counts["millimetres"] == 29, f"{counts} -- the sampler's own answer changed, not just the units"


def test_a_stretched_viewbox_keeps_its_two_scales(tmp_path: pathlib.Path) -> None:
    """`preserveAspectRatio="none"` is the row a re-derived transform would get wrong.

    A 40x10mm viewport over a 20x10 viewBox scales X twice as hard as Y, and `svgelements` applies
    exactly that. Taking the transform from the parsed root rather than computing one from the
    viewBox string is what keeps the inverse exact here: the same file read as "meet" would come
    back 2x wide in X.
    """
    stretched = _write(tmp_path, "stretched", *ROOTS["stretched"])
    letterboxed = _write(tmp_path, "letterboxed", *ROOTS["letterboxed"])
    for file in (stretched, letterboxed):
        ring = np.asarray(svg_outlines(str(file))[0])
        assert np.abs(ring - _expected(TRIANGLE)).max() < 1e-9, f"{file.name} is not the file's own numbers"


def test_what_the_exporter_writes_now_reads_back_as_itself(tmp_path: pathlib.Path) -> None:
    """The end-to-end claim, and the one T147 could only make up to a convention.

    T147 wrote the drawing in millimetres and read it back in px, so its round-trip test had to
    undo a scale and a translation it took from the file's own viewBox. There is nothing left to
    undo: point for point, in order, the outline that went out is the outline that comes back, and
    the only residual is the writer's ten-significant-digit coordinates.
    """
    for part in (SpurGear2d(mod=5, teeth=12, shaft_diam=10), TorxMask2d(size=30), Rack2d(mod=2, teeth=8, height=6)):
        file = part.export(tmp_path / f"{type(part).__name__}.svg")
        outline = np.asarray(max(svg_outlines(str(file)), key=len))
        modelled = np.asarray(part.shape.to_list)
        assert outline.shape == modelled.shape, f"{type(part).__name__}: {outline.shape} back, {modelled.shape} out"
        deviation = float(np.abs(outline - modelled).max())
        assert deviation < 1e-7, f"{type(part).__name__} came back {deviation:.3e} mm off"


def test_the_drawings_that_were_right_are_untouched() -> None:
    """The regression guard: an identity transform must stay an identity.

    Every inline document in `tests/test_svg.py` and the one committed fixture declare either no
    viewBox or one at the origin with no physical size, which is why none of them changed. The
    flag is 384 outlines over a 600x400 page; it is asserted here rather than left to the other
    file's coverage because "nothing moved" is this task's second claim and wants its own test.
    """
    flag = Region.from_svg(str(FIXTURE))
    assert len(flag) == 384
    box = flag.bounds()
    assert (box.min_x, box.max_x, box.min_y, box.max_y) == pytest.approx((0.0, 600.0, -400.0, 0.0), abs=1e-9)
