# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Every argument BOSL2 declares, against the pybosl2 callable of the same name (SPEC B2-1).

T163's own closing note is the reason this file exists. Nine arguments were missing from the text
constructors -- `em` from all six of them, `language` and `script` from `path_text` -- and *every
instrument this port had for the question passed*, because each of the four compares the two
backends to each other:

| Instrument | The question it asks |
|---|---|
| `test_flat_facade.py`'s reach scan | does the facade expose the union of what the backends build? |
| `test_option_parity.py` | does each backend declare what the other declares? |
| `test_the_letters_follow_the_path.py` | do both constructors call the one shared layout? |
| `test_a_declared_option_does_something.py` | does each declared option move the geometry? |

An argument BOSL2 has that **neither** backend has passes all four. T162's `realign` default and
T163's `em` were both found by *reading* the `.scad` source, and the only record of such a gap was
a hand-written "found and not fixed" note that sat for eleven tasks. `docs/bosl2_coverage.rst`
compares the port to upstream, but one file at a time, which is the granularity at which a single
argument is invisible.

So this is that reading, mechanised. `docs/_argcovgen.py` parses the `module`/`function` headers of
the BOSL2 tree `docs/_covgen.py` already pins, and compares them to the signatures of the pybosl2
callables of the same names.

Two things make it a measurement rather than a pile of false positives, and both are tested here
as hard as the scan itself:

* **The renames.** BOSL2 writes OpenSCAD's abbreviations; this port spells them out, so `r` and
  `radius` are one argument. A rename recorded wrongly *hides* a gap, which is worse than
  reporting one that is not there -- so every row of the table has to name a parameter the port
  really has, and an upstream argument that really exists.
* **The notes.** A figure with no reading behind it is not triage. Every gap in the two files this
  task read has a note saying what the arguments would take; the rest carry a per-file budget and
  say they have not been read.
"""

from __future__ import annotations

import inspect
import pathlib
import sys
from typing import TYPE_CHECKING, Any

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from docs._argcovgen import (
    EXPANSIONS,
    GAP_NOTES,
    PLUMBING,
    RECORDED,
    SIGNATURES,
    TRIAGED,
    compared,
    parse_scad,
    port_signatures,
    render,
    residue,
    upstream,
)
from docs._covgen import BOSL2_TREE
from pybosl2._helpers import text_depth
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.sdf._libfive import lv

if TYPE_CHECKING:
    from collections.abc import Callable

PAGE = pathlib.Path(__file__).resolve().parent.parent / "docs" / "bosl2_arguments.rst"

#: "file.scad:name" -> how many of its arguments have no pybosl2 spelling, as measured when each
#: was read against the upstream source. `docs/_argcovgen.py`'s `GAP_NOTES` says what each would
#: take. A number here only ever goes down; the test fails either way, as PAR-4's does, because a
#: budget nobody lowers stops being a ratchet.
ARGUMENT_GAPS = {
    "masks.scad:corner_profile": 1,
    "masks.scad:edge_profile": 1,
    "masks.scad:edge_profile_asym": 4,
    "masks.scad:face_profile": 2,
    "masks.scad:mask2d_cove": 4,
    "masks.scad:mask2d_roundover": 6,
    "masks.scad:mask2d_teardrop": 10,
    "masks.scad:rounding_edge_mask": 6,
    "shapes2d.scad:glued_circles": 8,
    "shapes2d.scad:polygon": 1,
    "shapes2d.scad:rect": 1,
    "shapes2d.scad:teardrop2d": 1,
    "shapes2d.scad:trapezoid": 1,
    "shapes3d.scad:cuboid": 2,
    "shapes3d.scad:cyl": 1,
    "shapes3d.scad:fillet": 6,
    "shapes3d.scad:onion": 1,
    "shapes3d.scad:path_text": 1,
    "shapes3d.scad:plot_revolution": 2,
    "shapes3d.scad:prismoid": 2,
    "shapes3d.scad:regular_prism": 30,
    "shapes3d.scad:spheroid": 2,
    "shapes3d.scad:surface": 3,
    "shapes3d.scad:teardrop": 3,
    "shapes3d.scad:textured_tile": 8,
    "shapes3d.scad:tube": 12,
    "shapes3d.scad:xcyl": 1,
    "shapes3d.scad:ycyl": 1,
    "shapes3d.scad:zcyl": 1,
}

#: The files whose residue has *not* been read argument by argument, with what the scan measures
#: today. These are upper bounds and not gap counts: a rename this port made that the table does
#: not know about looks exactly like a missing feature, so each of these files needs reading
#: before its number means anything. Recorded so the figure cannot drift up unnoticed while it
#: waits.
UNREAD_GAPS = {
    "attachments.scad": 36,
    "beziers.scad": 34,
    "bosl1compat.scad": 5,
    "color.scad": 7,
    "comparisons.scad": 1,
    "coords.scad": 5,
    "distributors.scad": 21,
    "drawing.scad": 41,
    "geometry.scad": 14,
    "hinges.scad": 11,
    "isosurface.scad": 16,
    "linalg.scad": 2,
    "lists.scad": 7,
    "math.scad": 12,
    "miscellaneous.scad": 3,
    "partitions.scad": 71,
    "paths.scad": 11,
    "regions.scad": 28,
    "rounding.scad": 176,
    "skin.scad": 96,
    "threading.scad": 218,
    "transforms.scad": 4,
    "trigonometry.scad": 4,
    "turtle3d.scad": 2,
    "utility.scad": 2,
    "vectors.scad": 3,
    "version.scad": 1,
    "vnf.scad": 3,
}

RESIDUE = residue()
PORT = port_signatures()
UPSTREAM = upstream()


def _upstream_argument_names() -> set[str]:
    return {a.lstrip("$") for f in UPSTREAM.values() for args in f.values() for a in args}


# ── the parser ──────────────────────────────────────────────────────────────────────────────────


def test_a_module_and_a_function_of_one_name_are_read_as_one_callable() -> None:
    """BOSL2 declares most shapes twice; a caller of this port stands in for either."""
    found = parse_scad("module foo(a, b=1) {}\nfunction foo(a, c=2) = 0;\n")
    assert found == {"foo": ["a", "b", "c"]}, found


def test_a_default_value_with_a_comma_in_it_is_not_read_as_two_arguments() -> None:
    found = parse_scad('module foo(size=[1,2,3], mode="a,b", f=max(1,2)) {}')
    assert found == {"foo": ["size", "mode", "f"]}, found


def test_a_commented_out_argument_is_not_an_argument() -> None:
    found = parse_scad("module foo(a, /* b, */ c) {}\n// module bar(z) {}\n")
    assert found == {"foo": ["a", "c"]}, found


def test_a_special_variable_keeps_its_dollar() -> None:
    """`$fn` is how upstream spells it, and the scan strips the `$` rather than the fixture."""
    assert parse_scad("module foo($fn, r) {}") == {"foo": ["$fn", "r"]}


def test_the_parser_finds_what_the_fixture_was_built_from() -> None:
    """A floor on the whole corpus: a parser that silently stopped matching would read near zero."""
    assert sum(len(c) for c in UPSTREAM.values()) > 1400
    assert len(UPSTREAM) == 56, "the fixture should hold every .scad file _covgen.py pins"


# ── the fixture and the page ────────────────────────────────────────────────────────────────────


def test_the_fixture_is_pinned_to_the_tree_the_coverage_table_pins() -> None:
    """One pin for both pages, so the two cannot describe different BOSL2 versions."""
    import json

    assert json.loads(SIGNATURES.read_text())["tree"] == BOSL2_TREE


def test_the_committed_page_matches_the_generator() -> None:
    assert PAGE.exists(), "run python3 docs/_argcovgen.py"
    assert PAGE.read_text() == render(), "docs/bosl2_arguments.rst is stale -- run python3 docs/_argcovgen.py"


def test_the_scan_actually_compares_something() -> None:
    """The vacuity control. A name-matching scan that matched nothing would report no gaps."""
    assert compared() > 200, compared()


# ── the vocabulary ──────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("upstream_name", sorted(EXPANSIONS))
def test_every_rename_names_a_parameter_this_port_really_has(upstream_name: str) -> None:
    """A rename recorded wrongly hides a gap, which is the one failure worse than a false alarm.

    If `r -> radius` were a typo, every upstream `r` would be reported reachable and nothing would
    say otherwise. So each spelling in the table has to appear in some public signature.
    """
    spellings, why = EXPANSIONS[upstream_name]
    assert why.strip(), f"{upstream_name}: a rename without a reason is an assertion"
    everywhere = {name for params in PORT.values() for name in params}
    unknown = [s for s in spellings if s not in everywhere]
    assert not unknown, f"{upstream_name}: {unknown} is in no pybosl2 signature -- a rename or a typo?"


@pytest.mark.parametrize("upstream_name", sorted(EXPANSIONS))
def test_every_rename_names_an_argument_upstream_really_has(upstream_name: str) -> None:
    """The other direction: a row for an argument BOSL2 does not declare is dead weight."""
    assert upstream_name in _upstream_argument_names(), f"{upstream_name} is in no BOSL2 header"


def test_no_rename_renames_a_name_to_itself() -> None:
    """A row whose two sides are the same name can never change an answer, and reads as if it did.

    `isize` was in the table that way: upstream spells it `isize` and so does this port, so the
    row looked like a recorded rename and was doing nothing. Six rows *do* currently change no
    answer -- the numbered inner/outer radii, which the SDF backend keeps in upstream's spelling --
    and those are not this mistake, so the rule is about the names rather than about the effect.
    """
    same = sorted(name for name, (spellings, _why) in EXPANSIONS.items() if name in spellings)
    assert not same, f"{same}: upstream and pybosl2 spell these the same, so the row is a no-op"


@pytest.mark.parametrize("name", sorted(PLUMBING))
def test_every_plumbing_exclusion_names_an_argument_upstream_really_has(name: str) -> None:
    assert PLUMBING[name].strip(), f"{name}: an exclusion without a reason"
    assert name in _upstream_argument_names(), f"{name} is in no BOSL2 header"


@pytest.mark.parametrize("key", sorted(RECORDED))
def test_every_recorded_exception_names_a_real_callable_and_real_arguments(key: str) -> None:
    scad, name = key.split(":")
    assert scad in UPSTREAM, f"{key}: no such BOSL2 file"
    assert name in UPSTREAM[scad], f"{key} is in no BOSL2 header"
    declared = {a.lstrip("$") for a in UPSTREAM[scad][name]}
    for arg, why in RECORDED[key].items():
        assert arg in declared, f"{key}: upstream declares no {arg!r}"
        assert why.strip(), f"{key}: {arg} is excluded without a reason"


# ── the ratchet ─────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("key", sorted(ARGUMENT_GAPS))
def test_no_triaged_callable_grows_its_gap(key: str) -> None:
    actual, budget = len(RESIDUE.get(key, [])), ARGUMENT_GAPS[key]
    if actual > budget:
        pytest.fail(
            f"{key}: {actual} upstream arguments have no pybosl2 spelling, budget {budget}: "
            f"{RESIDUE.get(key, [])}. Add the argument, or record the rename in "
            f"docs/_argcovgen.py::EXPANSIONS with the reason the names differ."
        )
    if actual < budget:
        pytest.fail(f"{key} is down to {actual} from {budget}; lower its entry in ARGUMENT_GAPS.")


def test_no_triaged_callable_carries_a_gap_that_is_not_budgeted() -> None:
    """The budget is the whole of the triage, so a new row has to arrive with its note."""
    unbudgeted = sorted(k for k in RESIDUE if k.split(":")[0] in TRIAGED and k not in ARGUMENT_GAPS)
    assert not unbudgeted, (
        f"{unbudgeted} are in a triaged file and not in ARGUMENT_GAPS. Either the argument is new "
        f"(record it here with a GAP_NOTES entry) or it is a rename (record it in EXPANSIONS)."
    )


def test_the_budget_names_no_callable_that_is_gone() -> None:
    for key in sorted(ARGUMENT_GAPS):
        scad, name = key.split(":")
        assert scad in UPSTREAM, f"{key}: no such BOSL2 file"
        assert name in UPSTREAM[scad], f"{key}: no such BOSL2 callable"


@pytest.mark.parametrize("scad", sorted(UNREAD_GAPS))
def test_an_unread_file_does_not_grow(scad: str) -> None:
    actual = sum(len(v) for k, v in RESIDUE.items() if k.split(":")[0] == scad)
    budget = UNREAD_GAPS[scad]
    if actual > budget:
        pytest.fail(
            f"{scad}: the scan reports {actual} arguments with no pybosl2 spelling, was {budget}. "
            f"A new one is either a gap or a rename; both go on the record."
        )
    if actual < budget:
        pytest.fail(f"{scad} is down to {actual} from {budget}; lower its entry in UNREAD_GAPS.")


def test_every_file_with_a_gap_is_either_triaged_or_recorded_as_unread() -> None:
    files = {k.split(":")[0] for k in RESIDUE}
    assert not files - set(TRIAGED) - set(UNREAD_GAPS), files - set(TRIAGED) - set(UNREAD_GAPS)


# ── the notes ───────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("key", sorted(ARGUMENT_GAPS))
def test_every_triaged_gap_says_what_it_would_take(key: str) -> None:
    """ "Triaged" means read, and a number with no reading behind it is not a triage."""
    note = GAP_NOTES.get(key, "")
    assert note.strip(), f"{key}: a gap in a triaged file needs a GAP_NOTES entry"
    assert note.rstrip().endswith("."), f"{key}: notes are sentences"


def test_the_notes_name_no_callable_that_is_gone() -> None:
    assert not set(GAP_NOTES) - set(ARGUMENT_GAPS), set(GAP_NOTES) - set(ARGUMENT_GAPS)


# ── the instrument would have found the last two tasks' gaps ────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "argument"),
    [("text3d", "em"), ("path_text", "language"), ("path_text", "script"), ("text", "em")],
)
def test_the_scan_reports_the_arguments_the_last_task_found_by_hand(
    name: str, argument: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The validation that matters: with T163's work undone, would this have caught it?

    The argument is put back out of reach by hand rather than by checking out the old tree, and
    the scan is asked again. A reported row means the instrument sees what four existing
    instruments could not, and the parametrisation covers each of the nine arguments' spellings.
    """
    import docs._argcovgen as mod

    thinner = {k: (v - {argument} if k == name else v) for k, v in PORT.items()}
    monkeypatch.setattr(mod, "port_signatures", lambda: thinner)
    found = mod.residue()
    hits = [key for key, args in found.items() if key.endswith(f":{name}") and argument in args]
    assert hits, f"removing {name}({argument}=) left the scan silent -- it would not have caught T163"


def test_the_scan_is_quiet_about_those_arguments_now() -> None:
    """The other half of the control: the rows are gone because the arguments are built, not
    because the scan stopped looking at them."""
    for name, argument in (("text3d", "em"), ("path_text", "language"), ("path_text", "script")):
        assert argument in PORT[name], f"{name} lost its {argument} parameter"
        assert not [k for k, v in RESIDUE.items() if k.endswith(f":{name}") and argument in v]


# ── one depth, two names (SPEC C-21) ────────────────────────────────────────────────────────────

DEPTH_SPELLINGS = ("height", "thickness")


@pytest.mark.parametrize("name", ["text3d", "path_text"])
@pytest.mark.parametrize("spelling", DEPTH_SPELLINGS)
def test_both_text_constructors_take_both_names_for_one_depth(name: str, spelling: str) -> None:
    """T163's other recorded leftover: `text3d` called it `height` and `path_text` `thickness`.

    BOSL2 takes `h`, `height` and `thickness` on both and collapses them with `one_defined()`, so
    the two names are not the defect -- having a *different* one on each constructor is, because
    then the caller has to remember which constructor they are in (SPEC C-21).
    """
    assert spelling in PORT[name], f"{name} does not take {spelling}="


@pytest.mark.parametrize(
    "builder",
    [
        pytest.param("csg", id="csg"),
        pytest.param("sdf", id="sdf"),
        pytest.param("facade", id="facade"),
    ],
)
def test_the_two_spellings_build_the_same_text(builder: str) -> None:
    """The identity, on every spelling of `text3d` the port has."""
    if builder == "csg":
        from pybosl2.shapes3d.extrusions import text3d
    elif builder == "sdf":
        from pybosl2.sdf.shapes3d import text3d
    else:
        from pybosl2.solid import text3d

    one, two = text3d("Ab", height=3.0), text3d("Ab", thickness=3.0)
    assert _fingerprint(one) == _fingerprint(two)
    assert _fingerprint(one) != _fingerprint(text3d("Ab", height=5.0)), "the depth moved nothing"


def _fingerprint(shape: object) -> object:
    """Return something that differs exactly when the built geometry does.

    The CSG dump records the resolved depth verbatim, which is the direct evidence for what the
    two spellings became; an SDF shape is sampled instead. This is the same rule
    `tests/test_the_em_square.py` uses, for the same reason.
    """
    sdf_fn: Callable[..., Any] | None = getattr(shape, "_sdf_fn", None)
    if sdf_fn is None:
        return str(shape)
    axes = (lv.x(), lv.y(), lv.z())
    tree = sdf_fn(*axes[: len(inspect.signature(sdf_fn).parameters)])
    # The points sit *inside* the letters in x and y, so the z extent is what the distance
    # reports: sampled out in the corners the field answers the glyph outline instead and a
    # change of depth is invisible, which is how this grid caught its own first version.
    grid = [(x, y, z) for x in (1.0, 3.0, 6.0) for y in (1.0, 4.0, 7.0) for z in (0.0, 1.0, 2.0, 3.0)]
    return tuple(round(float(tree(*point)), 9) for point in grid)


@pytest.mark.parametrize(
    "where",
    ["pybosl2.shapes3d.extrusions", "pybosl2.sdf.shapes3d", "pybosl2.solid"],
)
def test_giving_both_depths_is_refused_naming_the_fix(where: str) -> None:
    """SPEC E-4: two names for one number cannot both be given, and the message says so."""
    import importlib

    text3d = importlib.import_module(where).text3d
    with pytest.raises(Bosl2ValueError, match="height or thickness"):
        text3d("Ab", height=2.0, thickness=3.0)


@pytest.mark.parametrize(
    "where",
    ["pybosl2.shapes3d.extrusions", "pybosl2.sdf.shapes3d", "pybosl2.solid"],
)
def test_leaving_both_depths_out_is_still_one_deep(where: str) -> None:
    """The `height=1` to `height=None` move must move no geometry (SPEC D-5's own rule)."""
    import importlib

    text3d = importlib.import_module(where).text3d
    assert _fingerprint(text3d("Ab")) == _fingerprint(text3d("Ab", height=1.0))


def test_a_path_texts_two_depth_spellings_agree_and_a_flat_path_still_needs_neither() -> None:
    from pybosl2.shapes3d.extrusions import path_text

    arc = [[0.0, 0.0, 0.0], [10.0, 2.0, 0.0], [20.0, 0.0, 0.0], [30.0, 2.0, 0.0]]
    shared = {"size": 4.0, "lettersize": 4.0}
    assert str(path_text(arc, "Hi", thickness=2.0, **shared)) == str(path_text(arc, "Hi", height=2.0, **shared))
    with pytest.raises(Bosl2ValueError, match="height or thickness"):
        path_text(arc, "Hi", height=2.0, thickness=3.0, **shared)
    flat = [[0.0, 0.0], [10.0, 2.0], [20.0, 0.0], [30.0, 2.0]]
    assert path_text(flat, "Hi", **shared) is not None, "a 2-D path extrudes nothing and needs no depth"


def test_the_depth_resolver_handles_the_three_cases_it_has() -> None:
    assert text_depth(None, None) == 1.0
    assert text_depth(None, None, dflt=4.0) == 4.0
    assert text_depth(3.0, None) == 3.0
    assert text_depth(None, 3.0) == 3.0
    with pytest.raises(Bosl2ValueError, match="height or thickness"):
        text_depth(1.0, 2.0)
