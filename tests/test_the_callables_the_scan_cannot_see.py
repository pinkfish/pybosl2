# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""T164's scan reaches a callable by name, so a callable this port renamed was never compared.

Two instruments, each correct, with nothing joining them up:

* `docs/_covgen.py` answers *is this file ported* -- and says `masks.scad` is, module for module;
* `docs/_argcovgen.py` answers *can each of this callable's arguments be given* -- for callables
  whose **name** it finds in the port.

Upstream's `mask2d_teardrop` is this port's `mask2d_tear`. So the argument scan skipped the name
exactly as it skips a name nobody ported, the coverage table called its file ported, and thirteen
arguments were never measured against anything. `PORTED_AS` closes that case; `skipped()` publishes
the callables the scan still does not reach, so a file described as triaged argument by argument is
bounded by a list rather than by the absence of a row.

A `PORTED_AS` row is read in **both** directions here, for the reason T164 gave about the argument
renames: a wrong row is worse than a missing one, because it hides a whole callable's arguments
rather than one of them, and it hides them while reporting success.
"""

from __future__ import annotations

import pytest

from docs._argcovgen import (
    PORTED_AS,
    SKIPPED_NOTES,
    TRIAGED,
    port_signatures,
    residue,
    skipped,
    upstream,
)

# ── the rename table, in both directions ────────────────────────────────────────────────────────


@pytest.mark.parametrize("key", sorted(PORTED_AS))
def test_every_rename_names_a_callable_upstream_really_has(key: str) -> None:
    """The left-hand side is upstream's spelling, so the pinned tree has to declare it."""
    scad, _, name = key.partition(":")
    assert scad in upstream(), f"{key} names a file not in the pinned tree"
    assert name in upstream()[scad], f"{key} names a callable {scad} does not declare"


@pytest.mark.parametrize("key", sorted(PORTED_AS))
def test_every_rename_names_a_callable_this_port_really_has(key: str) -> None:
    """And the right-hand side has to exist here, or the row silently does nothing."""
    assert PORTED_AS[key] in port_signatures(), f"{key} forwards to a callable this port lacks"


@pytest.mark.parametrize("key", sorted(PORTED_AS))
def test_a_rename_is_not_a_name_upstream_already_shares(key: str) -> None:
    """A row for a name the port already has by upstream's spelling would be dead weight."""
    _, _, name = key.partition(":")
    assert name not in port_signatures(), (
        f"{key} is not a rename: this port has {name} under upstream's own name, so the row is "
        f"unreachable and hides nothing"
    )


def test_the_renamed_callable_is_actually_compared_now() -> None:
    """The measurement that opened the task: ten arguments that no instrument had ever read.

    Asserted by *count and name* rather than by "it appears", because the row existing is not the
    same as the row being used -- the first draft of `residue()` looked the rename up and then
    compared against the wrong signature, which reports a gap for every argument.
    """
    found = residue()
    assert "masks.scad:mask2d_teardrop" in found, "the rename table is not being consulted"
    assert found["masks.scad:mask2d_teardrop"] == [
        "angle",
        "inset",
        "mask_angle",
        "excess",
        "flat_top",
        "d",
        "h",
        "height",
        "cut",
        "joint",
    ]
    # and the three it *can* be given are not reported as gaps
    for reachable in ("r", "anchor", "spin"):
        assert reachable not in found["masks.scad:mask2d_teardrop"]


# ── what the scan still does not reach ──────────────────────────────────────────────────────────


def test_every_uncompared_callable_in_a_triaged_file_has_a_note() -> None:
    """A triaged file's uncompared callables are the completion of its triage claim.

    Without this the claim "``masks.scad`` is triaged argument by argument" is bounded by nothing:
    a callable the scan cannot see looks identical to one with no gaps.
    """
    missing = [
        f"{scad}:{name}" for scad, names in skipped().items() for name in names if f"{scad}:{name}" not in SKIPPED_NOTES
    ]
    assert not missing, f"uncompared callables with no note: {missing}"


def test_no_note_describes_a_callable_that_is_compared() -> None:
    """A stale note would claim a gap that has since closed, which is the worse direction."""
    live = {f"{scad}:{name}" for scad, names in skipped().items() for name in names}
    stale = sorted(set(SKIPPED_NOTES) - live)
    assert not stale, f"notes for callables the scan now compares: {stale}"


@pytest.mark.parametrize("scad", TRIAGED)
def test_a_triaged_files_callables_are_accounted_for_one_way_or_the_other(scad: str) -> None:
    """Every public callable is compared, or listed as not compared. Nothing falls between."""
    public = {n for n in upstream()[scad] if not n.startswith("_")}
    uncompared = set(skipped().get(scad, []))
    compared_here = public - uncompared
    assert compared_here, f"{scad} is triaged but nothing in it is compared"
    assert public == compared_here | uncompared
    # and the split is the one the task measured, so a regression in either shows up here
    assert len(public) == {"masks.scad": 27, "shapes2d.scad": 29, "shapes3d.scad": 31}[scad]
    assert len(uncompared) == {"masks.scad": 16, "shapes2d.scad": 3, "shapes3d.scad": 1}[scad]


# ── the parser that counted upstream's local helpers ────────────────────────────────────────────


def test_no_upstream_local_helper_is_counted_as_a_callable() -> None:
    """The header pattern matched any indentation, so functions inside module bodies counted.

    `rounding_edge_mask` declares `make_path` and `getarc` in its own body; neither is an upstream
    callable, and before T169 both were in the denominator. Named here rather than counted, because
    a count alone would pass if the pattern started matching something else instead.
    """
    everything = {name for callables in upstream().values() for name in callables}
    for local in ("make_path", "getarc", "mirror_if", "mirror_to_corner", "rot_to_axis"):
        assert local not in everything, f"{local} is local to a module body, not an upstream callable"


def test_the_parser_itself_refuses_an_indented_declaration() -> None:
    """Directly, not through the committed fixture.

    The fixture is checked in, so un-anchoring the pattern changes nothing until somebody runs
    ``--refresh`` -- which means the two tests above would both still pass with the bug back in.
    This one reads the pattern's behaviour instead, on the shape of source it got wrong:
    `rounding_edge_mask`'s own body.
    """
    from docs._argcovgen import parse_scad

    source = """
module rounding_edge_mask(l, r, ang=90) {
    function make_path(r) = r;
    function getarc(bigr, r, chamfer) = bigr;
    vnf_polyhedron(vnf);
}

function rounding_edge_mask(l, r, ang=90) = no_function("rounding_edge_mask");
"""
    found = parse_scad(source)
    assert "rounding_edge_mask" in found, "the top-level declarations are still read"
    assert found["rounding_edge_mask"] == ["l", "r", "ang"]
    assert "make_path" not in found, "an indented `function` is upstream's local, not a callable"
    assert "getarc" not in found, "an indented `function` is upstream's local, not a callable"


def test_the_denominator_is_the_column_zero_declarations() -> None:
    """51 of the 2146 were upstream's own locals, so the pinned figure is 2095."""
    assert sum(len(c) for c in upstream().values()) == 2095


def test_the_scan_compares_what_it_says_it_compares() -> None:
    """A vacuity check on the headline: the rename added one, so this is 252, not 251."""
    from docs._argcovgen import compared

    assert compared() == 252


def test_the_triaged_gap_total_went_up_when_the_blind_spot_closed() -> None:
    """Closing it *raises* the gap count, which is the honest direction for this kind of fix.

    112 before, and the ten the teardrop had been hiding make 122. A fix to an instrument that
    only ever improved the headline would be the suspicious kind.
    """
    found = residue()
    triaged = sum(len(v) for k, v in found.items() if k.split(":")[0] in TRIAGED)
    assert triaged == 122
