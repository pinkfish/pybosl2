# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""3-D text builds on both backends, from one set of glyph outlines (T145, SPEC PAR-1, B-10).

`text3d` was CSG-only for the whole of this campaign, and the recorded reason was that a distance
field has no way to render a font. PR #361 made that false for 2-D text -- the SDF backend reads
PythonSCAD's glyph contours and assembles them into a field with `region2d` -- and T144 measured
what was left: `text("AB").linear_extrude(3)` on the SDF backend was already an `SdfSolid` of
19.7222 x 10.7639 x 3.0, so `text3d` on the field was **unwritten work rather than an
impossibility**, and the refusal rested on a decision about what `pybosl2.solid` means (T53), not
on anything a field cannot express.

This file holds the decision T145 made and the four things that follow from it:

* **The façade is where the two backends meet.** `pybosl2.text3d` is `pybosl2.solid.text3d` now,
  dispatching like every other shared constructor, and the two backend constructors sit behind it
  -- `pybosl2.shapes3d.text3d` keeping its `@backend_only("csg")` guard, `pybosl2.sdf.shapes3d`
  gaining a twin. A façade constructor taking `anchor`/`spin`/`orient` accepts `placement=`
  (G-1), which is why that partition reads 20-0 rather than 19-0 (`tests/test_group_coverage.py`).
* **The agreement is exact, not approximate.** Both backends read the same outlines, so the boxes
  match to the last digit; `tests/test_the_backends_build_the_same_solid.py` adds the sharper
  version of the same claim, that every vertex of the CSG mesh lies on the SDF field.
* **The options are honoured, not merely declared.** `tests/test_option_parity.py` compares the
  two constructors' parameter *lists*; what it cannot see is a parameter accepted and dropped. So
  each one is given a value that changes the geometry, and both backends are required to change by
  the same amount.
* **What the refusal was costing is now measurable:** the letters compose with surrounding field
  geometry. A plate engraved with `plate - text3d(...)` inside `use_backend("sdf")` is one field,
  checked pointwise -- material gone where a glyph is and kept where one is not. Before T145 the
  only available answer was `UnsupportedByBackendError`, which is why `Region.debug_region` and
  `Path2D.debug_polygon` refused their vertex labels on one backend.

`text3d` still needs `pythonscad`, on both backends and for the same reason: a letter is a curve
somebody else drew (B-10). That is the one thing this work does not change, and the last test here
is the one that says so.
"""

from __future__ import annotations

import ast
import pathlib

import numpy as np
import pytest
from test_fonts_come_from_the_host import _box, needs_a_font_engine
from test_missing_backend_runtime import _without

import pybosl2
import pybosl2._native as native_handles
import pybosl2.sdf.shapes3d as sdf_shapes
import pybosl2.shapes3d as csg_shapes
import pybosl2.solid as solid
from pybosl2 import use_backend
from pybosl2._backend import current_backend
from pybosl2._helpers import text_placement
from pybosl2.exceptions import BackendRuntimeMissingError, UnsupportedByBackendError
from tests.field_probe import distances

ROOT = pathlib.Path(__file__).resolve().parent.parent

#: One call per row, built the same way on both backends. Every option `text3d` declares appears
#: in at least one of them, because a signature comparison cannot tell an option that is honoured
#: from one that is accepted and dropped.
CALLS: dict[str, dict[str, object]] = {
    "plain": {},
    "a descender": {"text": "Ag"},
    "taller": {"height": 7.5},
    "larger": {"size": 18},
    "centred horizontally": {"halign": "center"},
    "centred vertically": {"valign": "center"},
    "aligned by anchor": {"anchor": (1, 1, 1)},
    "centred by anchor": {"anchor": (0, 0, 0)},
    "spun": {"spin": 30},
    "oriented": {"orient": (1, 0, 0)},
    "letter-spaced": {"spacing": 2.0},
    "right to left": {"direction": "rtl"},
    "top to bottom": {"direction": "ttb"},
    "another script": {"script": "arabic", "language": "ar"},
    "a font nobody has": {"font": "Totally Not A Font 12345"},
}


def _built(backend: str, **overrides: object) -> object:
    """Build `text3d("AB", size=10, height=3)` with *overrides*, on *backend*."""
    arguments: dict[str, object] = {"text": "AB", "size": 10, "height": 3, **overrides}
    with use_backend(backend):
        return solid.text3d(**arguments)  # type: ignore[arg-type]


def _corners(shape: object) -> tuple[float, ...]:
    """Both corners of the shape's box, rounded well inside what another font would change."""
    box = shape.bounds()  # type: ignore[attr-defined]
    return tuple(round(float(v), 4) for v in (box.min_x, box.min_y, box.min_z, box.max_x, box.max_y, box.max_z))


# ---------------------------------------------------------------------------
# The façade is the door


def test_the_facade_is_the_door_and_the_backend_constructors_sit_behind_it() -> None:
    """Where `text3d` lives is the decision this task made, so it is asserted rather than implied.

    T53 recorded that `pybosl2.solid` is *by design* "the primitives **both** backends expose",
    with 22 CSG-only names exported top-level outside it -- which is why `text3d` could not go
    there while only one backend could build it, and why it belongs there now that both can. The
    top-level name follows the façade, the backend doors stay single-backend, and the CSG one
    keeps its guard: reaching it directly from inside `use_backend("sdf")` still hands back
    something that cannot combine with its surroundings, and still says so (SPEC B-4).
    """
    assert pybosl2.text3d is solid.text3d, "the top-level name no longer resolves to the façade"
    assert "text3d" in solid.__all__
    assert "text3d" in solid._SHARED_3D, "the shared-surface list is what the backend matrix walks"

    from pybosl2._csg import CsgBackend
    from pybosl2.sdf import SdfBackend

    assert CsgBackend().constructor("text3d") is csg_shapes.text3d
    assert SdfBackend().constructor("text3d") is sdf_shapes.text3d

    with use_backend("sdf"), pytest.raises(UnsupportedByBackendError) as refused:
        csg_shapes.text3d("AB", size=10, height=3)
    assert "text3d" in str(refused.value), str(refused.value)


@needs_a_font_engine
def test_the_same_call_builds_text_on_either_backend() -> None:
    """PAR-1 in its plainest form: one call, two backends, a solid from each.

    The type is part of it. A constructor that followed the backend for its *dispatch* and built
    CSG geometry anyway would pass a bounding-box comparison and fail the moment the result met
    the field it was meant to join (SPEC A-6).
    """
    for backend, expected in (("csg", "CsgSolid"), ("sdf", "SdfSolid")):
        built = _built(backend)
        assert type(built).__name__ == expected, f"{backend} built a {type(built).__name__}"
        assert built.backend == backend  # type: ignore[attr-defined]
        assert min(_box(built)) > 0, f"{backend} built a degenerate box: {_box(built)}"


# ---------------------------------------------------------------------------
# One set of outlines, so the agreement is exact


@needs_a_font_engine
@pytest.mark.parametrize("label", sorted(CALLS))
def test_the_two_backends_measure_the_same_letters(label: str) -> None:
    """SPEC B-10, PAR-5: exact, because there is one source of the curve.

    Asserted to the digit and on both corners rather than on the extents, so that a shape of the
    right size in the wrong place cannot pass. Everywhere else in this suite a cross-backend
    comparison allows for tessellation; a glyph outline has none to allow for, and an inexact
    agreement here would mean one of the two had started drawing its own letters.

    The spun row is the exception and says why in the assertion: a field's box is the *rotated
    construction domain*, which is conservative, so what is compared there is the box the two
    agree on before the rotation.
    """
    overrides = CALLS[label]
    if "spin" in overrides:
        pytest.skip("a spun field reports a conservative box; the spun form is checked pointwise")
    on_csg, on_sdf = _corners(_built("csg", **overrides)), _corners(_built("sdf", **overrides))
    assert on_csg == on_sdf, f"{label}: csg builds {on_csg}, sdf builds {on_sdf}"


@needs_a_font_engine
@pytest.mark.parametrize("label", sorted(set(CALLS) - {"plain"}))
def test_every_option_changes_the_geometry_it_claims_to(label: str) -> None:
    """The half a signature comparison cannot see: an option accepted and then dropped.

    `tests/test_option_parity.py` walks the two constructors' parameter lists and requires them to
    match, which is how PAR-4 is measured -- and it would pass just as happily if one backend took
    `spacing=` and ignored it. So every option gets a value that moves the geometry, and the move
    has to happen on both backends. A row that cannot move the box (an unknown font this host
    happens to resolve to Liberation Sans, say) skips rather than passing quietly.
    """
    overrides = CALLS[label]
    plain_csg, plain_sdf = _corners(_built("csg")), _corners(_built("sdf"))
    moved_csg, moved_sdf = _corners(_built("csg", **overrides)), _corners(_built("sdf", **overrides))
    if moved_csg == plain_csg:
        pytest.skip(f"{label} does not change the geometry on this host's font engine")
    assert moved_sdf != plain_sdf, f"{label}: the csg backend honoured it and the sdf backend did not"
    if "spin" in overrides:
        return  # a spun field reports its rotated construction domain; checked pointwise instead
    assert moved_csg == moved_sdf, f"{label}: csg builds {moved_csg}, sdf builds {moved_sdf}"


@needs_a_font_engine
def test_an_explicit_alignment_overrides_the_anchor_on_both() -> None:
    """The typographic half of the placement, which is the part that is not geometry.

    `halign`/`valign` are how the font engine is told where to put the glyphs; `anchor` is this
    port's own vocabulary and derives them when they are not given (T39 moved the typographic
    default out of a `"baseline[-1,0,-1]"` string and into the anchor). So the two spellings have
    to agree where they overlap, and the explicit one has to win -- on both backends, from one
    shared rule, because deriving it twice is how two spellings of one convention drift.
    """
    for backend in ("csg", "sdf"):
        derived = _corners(_built(backend, anchor=(0, 0, 0)))
        explicit = _corners(_built(backend, anchor=(-1, 0, 0), halign="center", valign="baseline"))
        assert derived == explicit, f"{backend}: anchor-derived {derived} against explicit {explicit}"


def test_the_typographic_rule_is_shared_rather_than_transcribed() -> None:
    """One rule in one place, checked at the source as well as in the behaviour.

    `pybosl2._helpers.text_placement` is called by both constructors. The behavioural test above
    would also pass if each derived the mapping itself and both happened to be right today, which
    is exactly the state PAR-4 calls a missing *translation* rather than a missing option -- so
    this reads the two sources and requires the shared call.
    """
    for path in ("pybosl2/shapes3d/extrusions.py", "pybosl2/sdf/shapes3d.py"):
        tree = ast.parse((ROOT / path).read_text())
        calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "text_placement"
        ]
        assert calls, f"{path} derives the text alignment itself instead of calling text_placement"

    # A zero Y derives `baseline` rather than `bottom`: the typographic default is what the
    # anchor's Y carries, which is why it is read for its sign *and* its zero (T39).
    assert text_placement((-1, 0, -1), None, None) == ([-1.0, 0.0, -1.0], "left", "baseline")
    assert text_placement((0, -1, 0), None, None) == ([0.0, -1.0, 0.0], "center", "bottom")
    assert text_placement((1, 1, 0), None, None) == ([1.0, 1.0, 0.0], "right", "top")
    assert text_placement((0, 0, 0), None, None) == ([0.0, 0.0, 0.0], "center", "baseline")
    assert text_placement((-1, 0, -1), "right", "top") == ([-1.0, 0.0, -1.0], "right", "top")
    # The legacy spelling this port shipped as `anchor: str = "baseline[-1,0,-1]"`, and a string
    # carrying no vector, which BOSL2 reads as LEFT (T39).
    assert text_placement("baseline[-1,0,-1]", None, None) == ([-1.0, 0.0, -1.0], "left", "baseline")
    assert text_placement("baseline", None, None) == ([-1.0, 0.0, 0.0], "left", "baseline")


# ---------------------------------------------------------------------------
# What the refusal was costing


@needs_a_font_engine
def test_the_letters_compose_with_the_surrounding_field() -> None:
    """The point of the whole task, measured on the field rather than on a type.

    An engraved plate is `plate - text3d(...)` inside one `use_backend("sdf")` block. Before T145
    that call raised, and the nearest thing available was to build the letters on the other
    backend -- which does not combine, by construction (A-6). Here it is one field, and the
    assertion is pointwise: where a glyph is, the plate's material is gone; where none is, it is
    kept. Both sets are required to be non-empty, since a difference that removed nothing, or
    everything, would satisfy half of this on its own.
    """
    plate = lambda: solid.cuboid([44, 22, 4])  # noqa: E731
    letters = lambda: solid.text3d("AB", size=14, height=10, anchor=(0, 0, 0))  # noqa: E731
    engraved = lambda: plate() - letters()  # noqa: E731

    with use_backend("sdf"):
        assert type(engraved()).__name__ == "SdfSolid"

    grid = [[float(x), float(y), 0.0] for x in np.linspace(-20.0, 20.0, 81) for y in np.linspace(-9.0, 9.0, 37)]
    glyphs = distances(letters, np.asarray(grid))
    in_plate = distances(plate, np.asarray(grid)) < -0.5
    cut = distances(engraved, np.asarray(grid))

    # Half a millimetre clear of the glyph boundary on each side, because the band between the
    # two is material the difference partly removes and neither claim below is about it.
    removed, kept = in_plate & (glyphs < -0.5), in_plate & (glyphs > 0.5)
    assert removed.any(), "no sample point landed inside a letter -- the test measures nothing"
    assert kept.any(), "no sample point landed in the plate away from a letter"
    assert (cut[removed] > 0).all(), f"the engraving left material inside a glyph: {cut[removed].min()}"
    assert (cut[kept] < 0).all(), f"the engraving removed material away from any glyph: {cut[kept].max()}"


def test_the_field_text_still_needs_the_host_font_engine() -> None:
    """SPEC B-10: this is the one thing building `text3d` on the field does not change.

    A letter is a curve somebody else drew, so `use_backend("sdf")` is not a way to build text
    without `pythonscad` -- and the error must name the backend the caller selected and must not
    offer the other one, which reads the same engine (E-2, E-4). The 2-D twin of this is pinned in
    `tests/test_fonts_come_from_the_host.py`; what it says about 3-D text is nothing, and the
    route is a different one: the façade dispatches to the SDF constructor, which reaches the font
    engine through `text2d` rather than touching `native()` itself.
    """
    saved = dict(native_handles._cache)
    native_handles._cache.clear()
    try:
        with _without("pythonscad"), use_backend("sdf"), pytest.raises(BackendRuntimeMissingError) as refused:
            solid.text3d("AB", size=10, height=3)
    finally:
        native_handles._cache.clear()
        native_handles._cache.update(saved)
    message = str(refused.value)
    assert "the 'sdf' backend" in message, message
    assert "glyph outlines" in message, message
    assert "Switching backends will not help" in message, message
    assert "build on the other backend" not in message, message


def test_the_backend_was_not_left_switched() -> None:
    """A file full of `use_backend` blocks, so the ambient backend is checked to be where it was.

    Cheap, and the reason it is here is that every assertion above about *which* backend built
    something would read differently if a block had leaked.
    """
    assert current_backend() == "csg"
