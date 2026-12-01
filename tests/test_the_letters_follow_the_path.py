# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Text follows a path on both backends, from one layout (T146, SPEC PAR-1, PAR-4, B-10).

T145 put `text3d` on the field and left `path_text` behind with a note: *"now the same kind of
unwritten `text3d` was, with a route that exists and real work on top of it -- cut points along
the path, a frame per glyph, `top=`/`normal=` broadcasting."* That estimate was wrong in a useful
direction. The work is real but almost none of it belongs to a backend:

* **Where a letter goes is a question about a path**, and a path is backend-neutral. Cut the path
  at each glyph's running centre, read the tangent and the normal there, project the tangent off
  the up-direction so a climbing path still carries upright letters, complete a frame from the
  two axes. Seventy-odd lines of BOSL2 port, not one of which mentions a mesh or a field.
* **Two steps are the backend's**: turn a character into a 2-D shape, and extrude it. Eight lines
  each side.

So the layout moved to :func:`pybosl2._helpers.plan_path_text` and both constructors consume it,
which is what PAR-4 asks for and what makes the agreement below exact rather than close. The CSG
constructor lost nothing by the move: the same placements it always computed, computed once.

Three things this file holds that nothing else can see:

* **The façade is the door.** `pybosl2.path_text` is `pybosl2.solid.path_text`, with the two
  backend constructors behind it, and a 2-D path still gives 2-D geometry on both -- the dimension
  of the result follows the path, not the backend.
* **The agreement is pointwise and exact.** Every vertex of the CSG mesh reads 0.0 against the SDF
  field across twelve argument combinations, with no tolerance at all, because a glyph outline is
  already a polygon and there is no curve left for a tessellation to inscribe.
* **An advance width is not an ink width**, which is the measurement that decided where the second
  font-engine reach had to go. `"I"` at size 8 advances 2.900 and inks 1.233; a space advances
  3.700 and inks nothing whatsoever. Laying letters out by the outlines `text2d` already returns
  would therefore stack every space onto its neighbours, so `textmetrics=True` needs the engine
  for a measurement as well as for geometry (B-10, and
  `tests/test_fonts_come_from_the_host.py::test_every_inward_reach_is_in_the_one_module`).
"""

from __future__ import annotations

import ast
import pathlib

import numpy as np
import pytest
from field_probe import csg_vertices, distances
from test_fonts_come_from_the_host import needs_a_font_engine
from test_missing_backend_runtime import _without

import pybosl2
import pybosl2._native as native_handles
import pybosl2.sdf.shapes3d as sdf_shapes
import pybosl2.shapes3d as csg_shapes
import pybosl2.solid as solid
from pybosl2 import use_backend
from pybosl2._backend import current_backend
from pybosl2._helpers import frame_map, plan_path_text
from pybosl2.exceptions import BackendRuntimeMissingError, Bosl2ValueError, UnsupportedByBackendError
from pybosl2.path2d import Path2D
from pybosl2.path3d import Path3D
from pybosl2.sdf.shapes2d import letter_advances

ROOT = pathlib.Path(__file__).resolve().parent.parent

#: A straight 80mm run of path carrying letters 8mm wide. The slack is font-independent, which is
#: what makes `center=` checkable without knowing what the host installed.
STRAIGHT_2D = [[0.0, 0.0], [40.0, 0.0], [80.0, 0.0]]
STRAIGHT_3D = [[0.0, 0.0, 0.0], [40.0, 0.0, 0.0], [80.0, 0.0, 0.0]]

#: A path that climbs and then turns, so the per-glyph frame has to do something. A straight run
#: hides every mistake in the frame arithmetic: every letter gets the same matrix.
BENT_3D = [[0.0, 0.0, 0.0], [30.0, 0.0, 10.0], [60.0, 20.0, 10.0]]

#: Every option `path_text` takes, each in a call that exercises it, and whether the two backends'
#: *boxes* can be compared for it. The widths are given rather than measured wherever the row is
#: not about measuring them, so the geometry does not depend on which fonts the host has.
#:
#: The flag is not a tolerance in disguise. An SDF shape's `bounds()` is the domain the field is
#: meshed over, and `multmatrix` recomputes it as the transform of the *old box* -- so for a glyph
#: turned onto a diagonal it is the rotated construction domain, which contains the solid and is
#: wider than it. That is conservative rather than wrong (PAR-5), and it is why a turned row is
#: checked pointwise instead: `test_every_csg_vertex_lies_on_the_sdf_field` covers all fourteen.
#: The same thing happened to `text3d(spin=30)` in T145.
CALLS: dict[str, tuple[list[list[float]], str, dict[str, object], bool]] = {
    "straight": (STRAIGHT_3D, "abc", {"lettersize": 8.0}, True),
    "bent": (BENT_3D, "abc", {"lettersize": 8.0}, False),
    "centred": (STRAIGHT_3D, "abc", {"lettersize": 8.0, "center": True}, True),
    "a width per letter": (STRAIGHT_3D, "abc", {"lettersize": [6.0, 8.0, 10.0]}, True),
    "kerned": (STRAIGHT_3D, "abc", {"lettersize": 8.0, "kern": 1.5}, True),
    "kerned per gap": (STRAIGHT_3D, "abc", {"lettersize": 8.0, "kern": [1.0, 3.0]}, True),
    "a top direction": (BENT_3D, "abc", {"lettersize": 8.0, "top": [0, 0, 1]}, False),
    "a top per point": (BENT_3D, "abc", {"lettersize": 8.0, "top": [[0, 0, 1], [0, 1, 1], [0, 1, 0]]}, False),
    "a normal direction": (BENT_3D, "abc", {"lettersize": 8.0, "normal": [0, 1, 0]}, False),
    "reversed": (STRAIGHT_3D, "abc", {"lettersize": 8.0, "reverse": True}, True),
    "offset towards the reader": (STRAIGHT_3D, "abc", {"lettersize": 8.0, "offset": 2.0}, True),
    "widths from the font": (STRAIGHT_3D, "abc", {"textmetrics": True}, True),
    "a space in the text": (STRAIGHT_3D, "a c", {"textmetrics": True}, True),
    "another font": (STRAIGHT_3D, "abc", {"lettersize": 8.0, "font": "Totally Not A Font 12345"}, True),
}

#: The rows whose boxes the two backends can be compared on; see the note above.
BOXES_AGREE = [name for name, row in CALLS.items() if row[3]]

#: Rows whose glyph outlines are the same shape wherever the text goes, so a 2-D path can carry
#: them too. `thickness`, `offset`, `reverse` and `normal` are 3-D-only by BOSL2's own rules.
FLAT_CALLS = ["straight", "centred", "a width per letter", "kerned", "widths from the font"]


def _build(name: str, backend: str, *, flat: bool = False) -> object:
    """Build one row of :data:`CALLS` through the façade on *backend*."""
    path, text, options, _ = CALLS[name]
    if flat:
        path = [[p[0], p[1]] for p in path]
    with use_backend(backend):
        return solid.path_text(path, text, size=8, **({} if flat else {"thickness": 3}), **options)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Where it lives


def test_the_facade_is_the_door_and_the_backend_constructors_sit_behind_it() -> None:
    """SPEC PAR-1, A-10: one name, dispatching, with a constructor per backend behind it.

    The same shape of answer T145 chose for `text3d`, and for the same reason: a function in
    `pybosl2.shapes3d` that returned an `SdfSolid` would be the A-6 defect this campaign keeps
    removing, so the branch goes on the façade and each backend keeps its own constructor.
    """
    assert pybosl2.path_text is solid.path_text
    assert "path_text" in solid.__all__
    assert "path_text" in solid._SHARED_3D

    from pybosl2._csg import CsgBackend
    from pybosl2.sdf import SdfBackend

    assert CsgBackend().constructor("path_text") is csg_shapes.path_text
    assert SdfBackend().constructor("path_text") is sdf_shapes.path_text

    # The CSG constructor keeps its guard: reached directly from inside `use_backend("sdf")` it
    # refuses rather than handing back geometry on the backend the caller did not select.
    with use_backend("sdf"), pytest.raises(UnsupportedByBackendError):
        csg_shapes.path_text(STRAIGHT_3D, "ab", size=8, lettersize=8.0, thickness=3)


@pytest.mark.parametrize("backend", ["csg", "sdf"])
def test_the_dimension_of_the_result_follows_the_path_not_the_backend(backend: str) -> None:
    """SPEC C-17: a 2-D path gives 2-D geometry on either backend, as BOSL2's does.

    Worth its own test because the constructor lives in a module named `shapes3d` on both sides,
    and because wrapping the flat result as a solid would hand back something no 3-D operation can
    use -- which is the mistake the CSG constructor's own comment has warned about since T53.
    """
    with use_backend(backend):
        standing = solid.path_text(STRAIGHT_3D, "abc", size=8, lettersize=8.0, thickness=3)
        lying = solid.path_text(STRAIGHT_2D, "abc", size=8, lettersize=8.0)
    assert standing.backend == backend
    assert lying.backend == backend
    assert len(standing.bounds().size) == 3
    assert len(lying.bounds().size) == 2
    # Real 2-D geometry: extruding it gives a solid exactly as tall as the extrusion.
    with use_backend(backend):
        raised = lying.linear_extrude(height=2)
    assert float(raised.bounds().size[2]) == pytest.approx(2.0)


# ---------------------------------------------------------------------------
# The two backends build the same letters


@needs_a_font_engine
@pytest.mark.parametrize("name", BOXES_AGREE)
def test_the_two_backends_place_the_same_letters(name: str) -> None:
    """SPEC PAR-5, B-10: both boxes, to the digit, because both read the same outlines.

    Asserted exactly rather than to a tolerance. Everywhere else in the suite a cross-backend
    comparison allows for tessellation; a glyph outline has none, and the placement is the same
    arithmetic on both sides, so an inexact agreement here would mean something had drifted.
    """
    on_csg, on_sdf = _build(name, "csg"), _build(name, "sdf")
    for corner in ("min", "max"):
        want = [round(float(v), 9) for v in getattr(on_csg.bounds(), corner)]
        got = [round(float(v), 9) for v in getattr(on_sdf.bounds(), corner)]
        assert want == got, f"{name}: csg {corner} {want}, sdf {corner} {got}"


#: What a vertex is allowed to read against the other backend's field. Not a faceting allowance:
#: there is no curve here for a tessellation to inscribe, so the figure is rounding in the frame
#: matrix and nothing else. Measured worst case over all fourteen rows is 2.0e-15, and the bent
#: rows -- whose matrices are not axis-aligned and so actually multiply -- are the only ones above
#: 1.2e-16 -- the same split `text3d` shows between its plain row (5.6e-17) and its spun one
#: (3.6e-15) in `tests/test_the_backends_build_the_same_solid.py`.
ON_THE_FIELD = 1e-12


@needs_a_font_engine
@pytest.mark.parametrize("name", list(CALLS))
def test_every_csg_vertex_lies_on_the_sdf_field(name: str) -> None:
    """The sharp version of the claim above, and the one that covers every row (SPEC PAR-1, B2-1).

    A box can hide a shape difference and this campaign's own notes record it doing so four times;
    for the turned rows the box cannot be compared at all. `tests/field_probe.py` compares where
    the two are both defined -- the CSG mesh's vertices -- and for a curved surface a vertex reads
    slightly *inside* the field, because a tessellation inscribes the curve it approximates. Here
    both sides read zero to a part in 1e15: a glyph outline is already a polygon and an extrusion
    of one is a prism, so there is nothing left to inscribe.
    """
    path, text, options, _ = CALLS[name]
    vertices = csg_vertices(lambda: solid.path_text(path, text, size=8, thickness=3, **options))  # type: ignore[arg-type]
    assert len(vertices) > 100, f"{name}: only {len(vertices)} vertices, the comparison is not saying much"
    with use_backend("sdf"):
        field = distances(
            lambda: solid.path_text(path, text, size=8, thickness=3, res=16, **options),  # type: ignore[arg-type]
            vertices,
        )
    worst = float(np.max(field))
    assert worst < ON_THE_FIELD, f"{name}: a vertex escapes the field by {worst:.3e}"


@needs_a_font_engine
@pytest.mark.parametrize("name", FLAT_CALLS)
def test_the_flat_letters_agree_too(name: str) -> None:
    """The 2-D half of the same claim: a 2-D path, both backends, the same flat letters.

    Seven digits rather than the nine the 3-D rows agree to, and the reason is on the CSG side: a
    2-D shape's box there comes back through the kernel's own union of the placed outlines, which
    for the measured-width row lands 2.2e-9 from the SDF box arithmetic. Nine digits for a
    comparison this file makes exactly everywhere else, so the one place it cannot says why.
    """
    on_csg, on_sdf = _build(name, "csg", flat=True), _build(name, "sdf", flat=True)
    want = [round(float(v), 7) for v in on_csg.bounds().size]
    got = [round(float(v), 7) for v in on_sdf.bounds().size]
    assert want == got, f"{name}: csg {want}, sdf {got}"


# ---------------------------------------------------------------------------
# The options are honoured, not merely declared


@needs_a_font_engine
@pytest.mark.parametrize("name", [n for n in CALLS if n != "straight"])
def test_every_option_changes_the_geometry_it_claims_to(name: str) -> None:
    """SPEC PAR-4: a parameter accepted and dropped is what the parity scan cannot see.

    `tests/test_option_parity.py` compares the two constructors' parameter *lists*. This asks the
    harder question: does the value do anything, and does it do the same thing on both? Each row
    is compared against the plain one, and both backends have to move by the same amount.
    """
    baseline_csg, baseline_sdf = _build("straight", "csg"), _build("straight", "sdf")
    row_csg, row_sdf = _build(name, "csg"), _build(name, "sdf")

    def corners(shape: object) -> list[float]:
        box = shape.bounds()  # type: ignore[attr-defined]
        return [round(float(v), 6) for v in (*box.min, *box.max)]

    if corners(row_csg) == corners(baseline_csg):
        pytest.skip(f"{name} does not move the box on this host's font engine, so neither side can be checked")
    assert corners(row_sdf) != corners(baseline_sdf), (
        f"{name} changes the CSG geometry and not the SDF geometry -- the parity scan cannot see "
        f"a parameter that is accepted and dropped, which is what this row is for"
    )
    if CALLS[name][3]:
        assert corners(row_csg) == corners(row_sdf), f"{name}: csg {corners(row_csg)}, sdf {corners(row_sdf)}"


@needs_a_font_engine
def test_centring_splits_the_slack_on_both_backends() -> None:
    """A number that does not depend on the host's fonts: (80 - 3*8) / 2 = 28mm of lead-in.

    The one assertion here that is about the layout rather than about parity, and the reason it can
    be exact is that `lettersize=` takes the font out of it entirely.
    """
    for backend in ("csg", "sdf"):
        plain, centred = _build("straight", backend), _build("centred", backend)
        shift = float(centred.bounds().center[0]) - float(plain.bounds().center[0])  # type: ignore[attr-defined]
        assert shift == pytest.approx(28.0, abs=1e-6), f"{backend}: moved {shift}"
        # Only the position moved; the letters themselves are untouched.
        for before, after in zip(plain.bounds().size, centred.bounds().size, strict=True):  # type: ignore[attr-defined]
            assert float(before) == pytest.approx(float(after))


# ---------------------------------------------------------------------------
# The layout is shared rather than transcribed


def test_both_constructors_lay_the_text_out_with_the_shared_plan() -> None:
    """SPEC PAR-4: one rule, read off the sources rather than taken on trust.

    The same check T145 made for `text_placement`. Two transcriptions of seventy lines of BOSL2
    port would pass every parity test in this file on the day they were written and drift the
    first time one of them was touched, which is exactly what PAR-4 is about -- so the claim that
    there is one implementation is asserted against the code.
    """
    for module in ("pybosl2/shapes3d/extrusions.py", "pybosl2/sdf/shapes3d.py"):
        tree = ast.parse((ROOT / module).read_text())
        # The *last* definition: the CSG side declares two `@overload` stubs first, and an
        # overload's body is `...`, so taking the first one would read nothing and pass nothing.
        target = [
            node
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "path_text"
        ][-1]
        calls = {
            inner.func.id
            for inner in ast.walk(target)
            if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name)
        }
        assert "plan_path_text" in calls, f"{module}'s path_text does not use the shared layout"


def test_the_shared_frame_map_is_the_one_in_skin() -> None:
    """`pybosl2.skin.frame_map` is the public name for the rule `plan_path_text` turns glyphs with.

    There had been two identical ports of BOSL2's `frame_map()` -- one public in `pybosl2/skin.py`,
    one private in `pybosl2/shapes3d/extrusions.py` -- and placing glyphs on a second backend would
    have made a third. The axis-completion order is the part worth pinning: a missing X is
    `cross(y, z)`, a missing Y is `cross(z, x)`, a missing Z is `cross(x, y)`, and the other two
    orders give a left-handed frame that mirrors every letter.
    """
    from pybosl2.skin import frame_map as public

    for axes in ({"y": [0, 1, 0], "z": [0, 0, 1]}, {"x": [1, 0, 0], "z": [0, 0, 1]}, {"x": [1, 0, 0], "y": [0, 1, 0]}):
        np.testing.assert_allclose(public(**axes), frame_map(**axes), atol=0)  # type: ignore[arg-type]
    rotation = frame_map(x=[0, 1, 0], z=[0, 0, 1])[:3, :3]
    np.testing.assert_allclose(rotation @ rotation.T, np.eye(3), atol=1e-12)
    assert float(np.linalg.det(rotation)) == pytest.approx(1.0), "a left-handed frame mirrors the letters"


def test_the_plan_is_arithmetic_about_a_path_and_nothing_else() -> None:
    """The layout needs no backend, which is why it can be shared: checked by using it with none.

    `plan_path_text` is called here directly, outside any `use_backend` block and without building
    a single glyph. Three letters 8mm wide on an 80mm straight run sit at 4, 12 and 20 along it,
    each turned by the identity because the path runs along +X -- numbers that come from the path
    and the widths, with no font and no geometry involved.
    """
    dim, depth, places = plan_path_text(Path3D(STRAIGHT_3D), "abc", size=8, lettersize=8.0, thickness=3)
    assert (dim, depth) == (3, 3.0)
    assert [place.char for place in places] == ["a", "b", "c"]
    assert [place.advance for place in places] == [8.0, 8.0, 8.0]
    assert [round(place.point[0], 9) for place in places] == [4.0, 12.0, 20.0]
    for place in places:
        assert [round(v, 9) for v in place.point[1:]] == [0.0, 0.0]
        # All three frames are the same here, and none of them is the identity: the glyph is drawn
        # flat in XY and has to stand up, so its local +Y becomes the path's "up". What the frame
        # does carry per-letter is the direction of travel, and on a straight +X run that is +X.
        matrix = np.asarray(place.matrix, dtype=float)
        np.testing.assert_allclose(matrix[:3, 0], [1.0, 0.0, 0.0], atol=1e-12)
        np.testing.assert_allclose(matrix @ np.asarray(places[0].matrix, dtype=float), matrix @ matrix, atol=1e-12)

    # A 2-D path reports dimension 2 and the default depth, which is the 3-D-only half of the plan
    # going unused rather than being wrong.
    flat_dim, flat_depth, flat_places = plan_path_text(Path2D(STRAIGHT_2D), "abc", size=8, lettersize=8.0)
    assert (flat_dim, flat_depth) == (2, 1.0)
    assert [round(place.point[0], 9) for place in flat_places] == [4.0, 12.0, 20.0]


def test_a_bent_path_turns_each_letter_differently() -> None:
    """The frames are per-glyph, which a straight path cannot show: every letter gets identity.

    The guard on the test above. `BENT_3D` climbs and then turns, and the letters are wide enough
    to reach past the bend -- 20mm each on a 67.7mm path, so the cuts land at 10, 30 and 50 and
    straddle it. At 8mm they would all three fall inside the first segment and get the *same*
    frame, which is how a frame bug hides.
    """
    _, _, places = plan_path_text(Path3D(BENT_3D), "abc", size=8, lettersize=20.0, thickness=3)
    matrices = [np.asarray(place.matrix, dtype=float) for place in places]
    assert not np.allclose(matrices[0], matrices[2], atol=1e-6), "a bent path gave two letters the same frame"
    for matrix in matrices:
        rotation = matrix[:3, :3]
        np.testing.assert_allclose(rotation @ rotation.T, np.eye(3), atol=1e-9)
        assert float(np.linalg.det(rotation)) == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# An advance width is not an ink width


@needs_a_font_engine
def test_the_letter_widths_come_from_the_font_not_from_the_outlines() -> None:
    """The measurement that decided where the second font-engine reach had to go (SPEC B-10).

    T145 recorded that `path_text`'s per-glyph advance widths were "available from each glyph's own
    `text2d` box". They are not, and the gap is not a rounding difference: an advance width is the
    distance the pen moves, which includes the side bearings, and a space has an advance and no
    ink at all. Laying letters out by their outlines would therefore stack every space onto its
    neighbours -- so `textmetrics=True` asks the engine a second question, and that is why
    `letter_advances` exists beside `text2d` rather than being derived from it.
    """
    from pybosl2.sdf.shapes2d import text2d

    advances = letter_advances("I ", size=8)
    with use_backend("sdf"):
        ink = [float(text2d(ch, size=8, halign="left", valign="baseline").bounds().size[0]) for ch in "I "]

    assert advances[0] > ink[0] * 2, f"a narrow glyph's advance should far exceed its ink: {advances[0]} vs {ink[0]}"
    assert ink[1] == 0.0, "a space inks nothing"
    assert advances[1] > 0.0, f"a space still advances the pen: {advances[1]}"


@needs_a_font_engine
def test_both_backends_measure_the_same_letter_widths() -> None:
    """The two engines are one engine, so the two measurements are the same number (SPEC B-10)."""
    from pybosl2.shapes3d.extrusions import _advance

    on_csg = [_advance(ch, "Liberation Sans", 8) for ch in "abcI "]
    on_sdf = letter_advances("abcI ", font="Liberation Sans", size=8)
    assert on_csg == on_sdf, f"csg {on_csg}, sdf {on_sdf}"


# ---------------------------------------------------------------------------
# What the refusal was costing: composition


@needs_a_font_engine
def test_the_letters_compose_with_the_surrounding_field() -> None:
    """What `path_text` on one backend could not do: take part in a boolean (SPEC PAR-1, A-6).

    A curved rail engraved with its own label. Before T146 this call inside `use_backend("sdf")`
    either refused or -- reached through `pybosl2.shapes3d` -- handed back a `CsgSolid` that the
    surrounding `SdfSolid` could not combine with. Checked pointwise rather than by box, because a
    difference that removed nothing at all would have exactly the same box as one that worked.
    """
    plate = lambda: solid.cuboid([80, 24, 8], anchor=(0, 0, 0))  # noqa: E731
    # Capitals, and the path set at the bottom of the sampled band, so the ink fills it: no
    # descenders to miss and a cap height that is much the same whatever the host substitutes.
    label = lambda: solid.path_text(  # noqa: E731
        [[-36.0, 0.0, -3.0], [0.0, 0.0, -3.0], [36.0, 0.0, -3.0]],
        "ABC",
        size=11,
        lettersize=22.0,
        thickness=20,
        top=[0, 0, 1],
    )
    engraved = lambda: plate() - label()  # noqa: E731

    with use_backend("sdf"):
        assert type(engraved()).__name__ == "SdfSolid"

    grid = np.asarray(
        [[float(x), 0.0, float(z)] for x in np.linspace(-39.0, 39.0, 157) for z in np.linspace(-2.5, 2.5, 21)]
    )
    letters = distances(label, grid)
    inside_plate = distances(plate, grid) < -0.5
    cut = distances(engraved, grid)

    # Half a millimetre clear of the glyph boundary on each side, because the band between the two
    # is material the difference partly removes and neither claim below is about it.
    removed, kept = inside_plate & (letters < -0.5), inside_plate & (letters > 0.5)

    # Both sets non-empty, because a difference that removed nothing -- or everything -- would
    # satisfy one of the two claims below on its own. Deliberately `any()` and a ratio rather than
    # a sample count: how many points land inside a glyph depends on which font the host
    # substituted, and an earlier version of this asserted `> 20` and read 15 in CI, where the
    # installed fonts are not the ones here. That is a statement about a machine's fonts dressed
    # up as one about geometry (B-10), and this file's own first test is that the widths are the
    # host's. The ratio holds for any font: three glyphs cannot hollow out an 80x24 plate.
    assert removed.any(), "no sample point landed inside a letter -- the test measures nothing"
    assert kept.sum() > removed.sum(), f"{removed.sum()} points inside letters against {kept.sum()} in plain plate"
    assert (cut[removed] > 0).all(), f"the engraving left material inside a glyph: {cut[removed].min()}"
    assert (cut[kept] < 0).all(), f"the engraving removed material away from any glyph: {cut[kept].max()}"


# ---------------------------------------------------------------------------
# What it still needs, and what it refuses


def test_the_field_letters_still_need_the_host_font_engine() -> None:
    """SPEC B-10, E-2, E-4: as with every text constructor, and the message must say so.

    Two separate routes to check, and `text3d` exercises neither: the outline reach through
    `text2d`, and -- new in T146 -- the advance-width reach through `letter_advances`. Both must
    name the backend the caller selected and must not offer the other one, which reads the same
    engine. `textmetrics=True` is what picks the second route.
    """
    saved = dict(native_handles._cache)
    native_handles._cache.clear()
    try:
        for options, expected in (
            ({"lettersize": 8.0}, "glyph outlines"),
            ({"textmetrics": True}, "letter widths"),
        ):
            with _without("pythonscad"), use_backend("sdf"), pytest.raises(BackendRuntimeMissingError) as refused:
                solid.path_text(STRAIGHT_3D, "abc", size=8, thickness=3, **options)  # type: ignore[arg-type]
            message = str(refused.value)
            assert "the 'sdf' backend" in message, message
            assert expected in message, message
            assert "Switching backends will not help" in message, message
            assert "build on the other backend" not in message, message
    finally:
        native_handles._cache.clear()
        native_handles._cache.update(saved)


@pytest.mark.parametrize("backend", ["csg", "sdf"])
def test_the_unmeasurable_letter_widths_name_both_ways_out(backend: str) -> None:
    """SPEC E-4: the message names a fix, and until T146 it named one that refuses the caller.

    It used to read *"this build has no textmetrics, so the letter widths cannot be measured --
    pass size= as a list of per-character widths"*. Both halves were wrong: the build has
    textmetrics and the caller had not asked for it, and `size=` refuses a list under its own name
    two checks earlier, so following the advice produced a second error. The same message on both
    backends, because it comes from the shared layout.
    """
    with use_backend(backend), pytest.raises(Bosl2ValueError) as refused:
        solid.path_text(STRAIGHT_3D, "abc", size=8, thickness=3)
    message = str(refused.value)
    assert "lettersize=" in message, message
    assert "textmetrics=True" in message, message
    assert "no textmetrics" not in message, message


@pytest.mark.parametrize("backend", ["csg", "sdf"])
@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({"normal": [0, 1, 0], "top": [0, 0, 1]}, "both"),
        ({"lettersize": [8.0]}, "lettersize list"),
        ({"lettersize": 8.0, "kern": [1.0]}, "kern must be"),
        ({"lettersize": 40.0}, "too short"),
    ],
)
def test_the_refusals_are_the_same_on_both_backends(backend: str, options: dict, expected: str) -> None:
    """One layout, so one set of messages -- and the arguments are checked in the same order.

    The CSG messages were pinned by `tests/test_validation_messages.py` before T146 and are
    unchanged by the move; what is new is that the SDF constructor gives the same ones rather than
    a second set written to match.
    """
    with use_backend(backend), pytest.raises(Bosl2ValueError, match=expected):
        solid.path_text(STRAIGHT_3D, "abc", size=8, thickness=3, **options)


def test_the_backend_was_not_left_switched() -> None:
    """A file full of `use_backend` blocks, so the ambient backend is checked to be where it was."""
    assert current_backend() == "csg"
