# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Text geometry comes from the host's font engine, on both backends (SPEC B-10).

`text()` is the only shape in the façade whose geometry pybosl2 does not define. A glyph is a
curve somebody else drew, so there is nothing for either backend to compute: PythonSCAD's native
`text()` rasterises the font and hands back contours, and that is what both backends build from.

Three consequences, each of which had no check before T144:

* **The two backends agree exactly rather than to a tolerance.** `text("AB", size=10)` measures
  19.7222 x 10.7639 on CSG and 19.7222 x 10.7639 on SDF, because the second reads the first's
  outlines (`pybosl2/sdf/shapes2d.py::text2d`). PAR-5 asks for agreement up to tessellation; here
  there is no tessellation to differ in.
* **`use_backend("sdf")` does not free `text()` from needing `pythonscad`.** It is the one SDF
  *constructor* that reaches the CSG runtime -- the backend's two other reaches are the mesh door
  (`frep`) and the bake (`polyhedron`), both on the way out. Before T144 the resulting error named
  the **csg** backend and advised the caller to "build on the other backend with
  `use_backend(...)`", from inside `use_backend("sdf")`: both halves wrong, since the other
  backend reads the same engine (SPEC E-2, E-4). T145 put 3-D text on the field as well without
  widening the list at all: the SDF `text3d` reaches the font engine *through* `text2d` rather
  than touching `native()` itself. T146 put `path_text` there and could not, because a glyph's
  *advance width* is a second question and the outline does not contain the answer -- `"I"` at
  size 8 advances 2.900 and inks 1.233, and a space advances 3.700 and inks nothing, so laying
  letters out by their outlines would stack every space on its neighbours. So the ratchet now
  defends the thing that actually matters: every way *in* is in `pybosl2/sdf/shapes2d.py`, one
  file with one error shape, and exactly one of them returns geometry.
* **An unknown font name does not raise.** The engine substitutes, quietly, and the substitute is
  a different shape: `font="Totally Not A Font 12345"` measures 18.29 x 10.099 against Liberation
  Sans's 19.7222 x 10.7639, 7.3% narrower. So this is the one argument in the library where the
  same call builds different geometry on two machines, and SPEC §9's "bad input raises
  `ValueError` naming the fix" does not reach it -- there is no portable list of installed fonts
  to check a name against. Documented rather than enforced (B2-4), and this file is where the
  behaviour is pinned so it cannot change without somebody deciding to.
"""

from __future__ import annotations

import ast
import pathlib
import sys
from importlib.metadata import PackageNotFoundError, distribution

import pytest
from test_missing_backend_runtime import _without

import pybosl2._native as native_handles
from pybosl2 import use_backend
from pybosl2.exceptions import BackendRuntimeMissingError
from pybosl2.flat import text

ROOT = pathlib.Path(__file__).resolve().parent.parent
SDF = ROOT / "pybosl2" / "sdf"

#: Every reach from the SDF backend into the CSG FFI, and why it is there. Two are the way *out*
#: -- the mesh door and the render-time bake, both already declared in
#: `tests/test_the_sdf_backend_does_not_hand_back_csg.py::CROSSES_AND_RETURNS`. Two are the way
#: *in*, and they are the whole of B-10: the two questions a font engine answers about a glyph,
#: both asked from the same module.
REACHES_THE_CSG_RUNTIME: dict[str, str] = {
    "pybosl2/sdf/shapes2d.py::text2d": (
        "builds from PythonSCAD's font engine, because a glyph outline is not something a "
        "distance field can derive (SPEC B-10). The one constructor in the list, and the first "
        "half of the door: the SDF `text3d` extrudes what this returns (T145) and the SDF "
        "`path_text` places one of these per character (T146)."
    ),
    "pybosl2/sdf/shapes2d.py::letter_advances": (
        "the other half of the same door, added in T146 for `path_text(textmetrics=True)`. A "
        'glyph\'s *advance width* is not its outline and cannot be derived from one -- `"I"` at '
        "size 8 advances 2.900 and inks 1.233, and a space advances 3.700 and inks nothing -- so "
        "laying text out along a path needs the engine a second time, for a measurement rather "
        "than for geometry. Beside `text2d` on purpose, so the exception stays one module with "
        "one error shape (SPEC B-10)."
    ),
    "pybosl2/sdf/shapes3d.py::mesh": "the mesh door: frep() tessellates the field (SPEC B-5).",
    "pybosl2/sdf/shapes3d.py::_baked": "hands the tessellated field to the renderer as a polyhedron.",
}

#: Every spelling of a text constructor, by the file it is written in. All nine are governed by
#: B-10 -- it is the requirement that covers `font=`, the one argument in this library whose value
#: cannot be checked -- so all nine have to cite it. `path_text` joined in T146, which is why the
#: values are tuples: three of these files hold two text constructors, and a map of one name per
#: file quietly stopped checking the second.
TEXT_CONSTRUCTORS: dict[str, tuple[str, ...]] = {
    "pybosl2/flat.py": ("text",),
    "pybosl2/solid.py": ("text3d", "path_text"),
    "pybosl2/shapes2d/ops.py": ("text",),
    "pybosl2/shapes3d/extrusions.py": ("text3d", "path_text"),
    "pybosl2/sdf/shapes2d.py": ("text2d", "letter_advances"),
    "pybosl2/sdf/shapes3d.py": ("text3d", "path_text"),
}

#: Flattened for parametrization, so a failure names the constructor rather than just its file.
TEXT_CONSTRUCTOR_SITES = [(path, name) for path, names in sorted(TEXT_CONSTRUCTORS.items()) for name in names]

_DEFAULT_FONT = "Liberation Sans"
_NO_SUCH_FONT = "Totally Not A Font 12345"


def _real_wheel_installed() -> bool:
    """True when `pythonscad` is the installed wheel rather than the numeric mock's stand-in."""
    try:
        distribution("pythonscad")
    except PackageNotFoundError:
        return False
    return not getattr(sys.modules.get("pythonscad"), "_pybosl2_mock", False)


needs_a_font_engine = pytest.mark.skipif(
    not _real_wheel_installed(),
    reason="no real pythonscad, so there is no font engine to read glyph outlines from",
)


def _box(shape: object) -> tuple[float, ...]:
    """The shape's measured extents, rounded well inside what a different font would change."""
    return tuple(round(float(v), 4) for v in shape.bounds().size)  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# One font engine, two backends


@needs_a_font_engine
def test_both_backends_build_text_from_the_same_glyph_outlines() -> None:
    """SPEC B-10, PAR-5: the agreement is exact, because there is one source of the curve.

    Asserted to the digit rather than to a tolerance on purpose. Everywhere else in the suite a
    cross-backend comparison allows for tessellation; a glyph has none to allow for, and an
    inexact agreement here would mean one of the two had started drawing its own letters.
    """
    on_csg = _box(text("AB", size=10))
    with use_backend("sdf"):
        on_sdf = _box(text("AB", size=10))
    assert on_csg == on_sdf, f"csg builds {on_csg}, sdf builds {on_sdf}"


@needs_a_font_engine
def test_the_sdf_backend_really_is_building_a_field() -> None:
    """The control for the test above: agreement must not be agreement because one *is* the other.

    `flat.text()` on the SDF backend returns an `SdfShape2D` -- a field assembled from the contours
    with `region2d` -- and not the native shape the outlines arrived in (SPEC A-6, B-5). The
    outlines cross the boundary; the thing handed back does not.
    """
    with use_backend("sdf"):
        built = text("AB", size=10)
    assert type(built).__name__ == "SdfShape2D", f"sdf text built a {type(built).__name__}"
    assert type(text("AB", size=10)).__name__ == "CsgShape2D", "the csg half of the comparison moved"


@needs_a_font_engine
def test_an_unknown_font_substitutes_instead_of_raising() -> None:
    """SPEC B-10: the one argument whose value the library cannot check and does not reject.

    The substitution is the point, not the tolerance of it: a name nobody has installed produces
    a *different solid*, with no error and nothing in the result that says a substitution
    happened. There is no portable way to enumerate the host's fonts, so SPEC §9 cannot reach
    this one and B2-4's "say so in the docstring" is what covers it.
    """
    installed = _box(text("AB", size=10, font=_DEFAULT_FONT))
    substituted = _box(text("AB", size=10, font=_NO_SUCH_FONT))
    assert min(substituted) > 0.0, "an unknown font built nothing at all"
    if installed == substituted:
        pytest.skip(f"this host resolves {_NO_SUCH_FONT!r} and {_DEFAULT_FONT!r} to the same font")
    assert installed != substituted, "the premise of this test is that the substitute differs"


@needs_a_font_engine
def test_the_substitution_reaches_the_sdf_backend_too() -> None:
    """Both backends read the same engine, so both inherit the same silent substitution."""
    with use_backend("sdf"):
        substituted = _box(text("AB", size=10, font=_NO_SUCH_FONT))
    assert substituted == _box(text("AB", size=10, font=_NO_SUCH_FONT))


@pytest.mark.parametrize(("path", "name"), TEXT_CONSTRUCTOR_SITES)
def test_every_text_constructor_cites_the_requirement_that_governs_its_font_argument(path: str, name: str) -> None:
    """A citation that names the wrong item is wrong in a way nothing else here can see.

    `tests/test_requirements.py` checks that every registry id reaches the generated prose, and
    `docs/_reqgen.py` checks the documents regenerate -- neither can tell `SPEC B-10` from
    `SPEC B-11`, because both exist. So a renumbering slip lands silently: adding B-11 (the SDF
    backend's tree and bounds optimization) moved three of `text2d`'s citations onto it, including
    the sentence "this is the one SDF constructor that needs the CSG runtime", which is B-10's
    central claim and has nothing to do with expression trees. T145 found it by reading the
    file it was working in, which is not a method.

    What makes this checkable without checking prose against prose is that the *subject* is
    narrow: `font=` is the one argument in the library whose value cannot be validated (B-10), and
    every constructor that takes it is a constructor this claim is about. Six of them now, because
    text exists once per backend plus once on each façade.

    Scoped to the docstring, which is what a caller reads. The third slipped citation was in a
    comment and is not reachable this way; it was corrected by hand.

    Nine of them since T146, and the count is why the map is keyed by (file, name): `path_text`
    takes `font=` on both backends and on the façade, and all three of those files already held a
    `text3d`. A map of one constructor per file had room for only one of each pair.
    """
    tree = ast.parse((ROOT / path).read_text())
    found = [
        node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name
    ]
    assert found, f"{path} has no module-level {name}() -- the scan is looking in the wrong place"
    docstring = ast.get_docstring(found[-1]) or ""
    assert "B-10" in docstring, (
        f"{path}::{name} does not cite SPEC B-10, which is the requirement its `font=` argument "
        f"is governed by. If the number changed, change it here; if the claim moved, say where."
    )


# ---------------------------------------------------------------------------
# What a caller without the font engine is told


def _refusal(backend: str) -> BackendRuntimeMissingError:
    """Build text with no `pythonscad` importable, on *backend*, and return what was raised."""
    saved = dict(native_handles._cache)
    native_handles._cache.clear()
    try:
        with _without("pythonscad"), use_backend(backend), pytest.raises(BackendRuntimeMissingError) as caught:
            text("AB", size=10)
        return caught.value
    finally:
        native_handles._cache.clear()
        native_handles._cache.update(saved)


def test_the_sdf_text_failure_names_the_sdf_backend_and_the_thing_it_needs() -> None:
    """SPEC B-10, E-2, E-4: the message is the fix, and before T144 it was neither.

    `native()` raises on behalf of the backend it belongs to. Reached from inside the SDF
    backend's own `text2d`, that produced *"the 'csg' backend needs 'pythonscad' ... or build on
    the other backend with `use_backend(...)`"* -- naming a backend the caller had not selected,
    and offering as a remedy the thing they had just left.
    """
    message = str(_refusal("sdf"))
    assert "the 'sdf' backend" in message, message
    assert "glyph outlines" in message, message
    assert "Switching backends will not help" in message, message
    assert "build on the other backend" not in message, message


def test_the_csg_text_failure_still_offers_the_other_backend() -> None:
    """The control: adding the shared-runtime wording must not take the usual remedy away.

    On the CSG backend `pythonscad` is missing for everything, not only for fonts, and switching
    to the SDF backend genuinely is a way forward for every shape that is not text.
    """
    message = str(_refusal("csg"))
    assert "the 'csg' backend needs 'pythonscad'" in message, message
    assert "build on the other backend with `use_backend(...)`" in message, message
    assert "Switching backends will not help" not in message, message


# ---------------------------------------------------------------------------
# The ratchet: text is the only constructor that reaches across


def _reaches(sources: "dict[str, str]") -> "dict[str, str]":
    """Every function in *sources* that calls `native(...)`, keyed `path::name`.

    The docstring is stripped before the body is read, for the reason T133's scan learned: prose
    that mentions the call unparses to the call.
    """
    found: dict[str, str] = {}
    for path, source in sources.items():
        for node in ast.walk(ast.parse(source)):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            for statement in body:
                reach = next(
                    (
                        inner
                        for inner in ast.walk(statement)
                        if isinstance(inner, ast.Call)
                        and isinstance(inner.func, ast.Name)
                        and inner.func.id == "native"
                    ),
                    None,
                )
                if reach is not None:
                    found[f"{path}::{node.name}"] = ast.unparse(reach)
                    break
    return found


def _sdf_sources() -> "dict[str, str]":
    return {str(path.relative_to(ROOT)): path.read_text() for path in sorted(SDF.rglob("*.py"))}


def test_only_the_declared_reaches_touch_the_csg_runtime() -> None:
    """A new reach from the SDF backend into `pythonscad` has to say why it is not a parity gap.

    B-10 is a stated exception, and an exception is only worth stating if the list of things it
    covers is held to one entry. A second constructor that needed the CSG runtime would be a
    backend that is no longer independent of the other, which is a different library.
    """
    undeclared = {k: v for k, v in _reaches(_sdf_sources()).items() if k not in REACHES_THE_CSG_RUNTIME}
    assert not undeclared, (
        "these reach the CSG runtime from inside the SDF backend without declaring why "
        "(SPEC B-10, A-6):\n  "
        + "\n  ".join(f"{name} -- {call}" for name, call in sorted(undeclared.items()))
        + "\nBuild it in the field, refuse under the caller's own name, or add it to "
        "REACHES_THE_CSG_RUNTIME with the reason it cannot be."
    )


#: The reaches that are the way *out* -- declared with their own reasons in
#: `tests/test_the_sdf_backend_does_not_hand_back_csg.py::CROSSES_AND_RETURNS`, and not what B-10
#: is about.
_ON_THE_WAY_OUT = ("::mesh", "::_baked")


def _inward_reaches() -> list[str]:
    return [name for name in REACHES_THE_CSG_RUNTIME if not any(tail in name for tail in _ON_THE_WAY_OUT)]


def test_text_is_the_only_one_of_them_that_builds_geometry() -> None:
    """Only one reach returns a shape -- which is what keeps B-10 an exception about geometry.

    T146 added a second inward reach and it is deliberately not a constructor:
    :func:`pybosl2.sdf.shapes2d.letter_advances` returns a list of numbers. `path_text` needs the
    engine twice because a glyph's advance width is a different question from its outline and
    cannot be derived from one, but only one of the two answers is geometry the field did not draw.
    """
    builds_geometry = [name for name in _inward_reaches() if "letter_advances" not in name]
    assert builds_geometry == ["pybosl2/sdf/shapes2d.py::text2d"], builds_geometry


def test_every_inward_reach_is_in_the_one_module() -> None:
    """The exception is a module, not a function -- and that is the claim worth ratcheting.

    "One function" stopped being the right statement in T146 and "one entry" would have been the
    wrong thing to defend: a second *question* for the same engine about the same glyph is not a
    second dependency. What matters is that every way in goes through one file, so there is one
    place to read, one error shape (`shared=True`, naming the backend the caller selected rather
    than the one they left), and one thing to delete if PythonSCAD ever exposes fonts another way.
    """
    outside = sorted(name for name in _inward_reaches() if not name.startswith("pybosl2/sdf/shapes2d.py::"))
    assert not outside, (
        "these reach the font engine from outside the one module B-10's exception covers: "
        f"{outside}. Put the call beside `text2d` and let the constructor import it from there."
    )


def test_the_reach_list_has_not_gone_stale() -> None:
    """An entry for a call that no longer exists makes the exception look bigger than it is."""
    stale = sorted(set(REACHES_THE_CSG_RUNTIME) - set(_reaches(_sdf_sources())))
    assert not stale, f"REACHES_THE_CSG_RUNTIME lists calls that are gone: {stale} -- delete them"
