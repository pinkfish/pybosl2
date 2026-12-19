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

import pathlib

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
    """The measurement that opened T169: ten arguments that no instrument had ever read.

    T170 built all ten, so the row is **gone** rather than shortened, and this now has to
    distinguish the two ways a row can vanish. A row disappears when every argument is reachable,
    which is the win; it disappears identically when the scan loses sight of the callable again,
    which is the bug T169 fixed. So the test asserts the callable is still *compared* and that each
    of the ten names it used to miss is now reachable, rather than asserting the row is absent.
    """
    from docs._argcovgen import _port_name, port_signatures, upstream

    port = port_signatures()
    assert _port_name("masks.scad", "mask2d_teardrop", port) == "mask2d_tear", "the rename is not resolving"
    signature = port["mask2d_tear"]
    # Upstream's `d` and `h` are reached through `EXPANSIONS` by the words they abbreviate, which
    # is this port's rule for every abbreviation, so the signature carries those instead.
    for argument in (
        "angle",
        "inset",
        "mask_angle",
        "excess",
        "flat_top",
        "radius",
        "diameter",
        "height",
        "cut",
        "joint",
    ):
        assert argument in signature, f"{argument} was T169's finding and T170 was meant to build it"
    assert upstream()["masks.scad"]["mask2d_teardrop"], "upstream still declares it"
    # Which together is the whole row: every one of upstream's ten names now resolves.
    assert "masks.scad:mask2d_teardrop" not in residue(), "all ten are reachable, so the row closed"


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


def test_the_page_does_not_credit_one_file_with_every_files_uncompared_callables() -> None:
    """A per-file figure and a total are different numbers, and T169's prose used one for the other.

    The page said ``masks.scad`` "has 20 public callables that nothing here compares". 20 is the
    sum across all three triaged files; `masks.scad` has 16. Corrected in T170, and pinned here
    because the mistake is invisible in the rendered page -- both numbers are plausible, and the
    generator would keep substituting whichever one the template asked for.
    """
    from docs._argcovgen import skipped

    per_file = skipped()
    total = sum(len(v) for v in per_file.values())
    worst = len(per_file["masks.scad"])
    assert worst < total, "if these ever coincide, this test stops distinguishing the two claims"
    page = pathlib.Path("docs/bosl2_arguments.rst").read_text()
    assert f"{total} public callables are not" in page
    assert f"{worst} of them in ``masks.scad``" in page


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
    """Closing a blind spot *raises* the gap count, and then building the features lowers it again.

    The halves are worth keeping in one place, because the first two are the same ten arguments
    twice. T169 found the teardrop had never been compared and the triaged total went 112 ->
    **122**: a fix to an instrument that only ever improved the headline would be the suspicious
    kind. T170 then built all ten and it came back to **112** -- the same number as before, now
    meaning something different, which is the clearest illustration this project has that the
    figure is only as good as what the scan can see. T171 took the roundover's six to **106**,
    T172 the cove's four to **102**, which empties `mask2d_*` of gaps entirely, and T173 the end
    treatment's six to **90** -- six arguments on one row apiece, but one feature, because
    `fillet` is `rounding_edge_mask` forwarded.

    **Every file-wide figure in the project is asserted here and nowhere else.** T171 and T172
    each pinned `masks.scad`'s own total next to their row, and each was broken by the task after
    it; a total belongs to whichever task last moved it, so it belongs where the history is.
    """
    found = residue()
    triaged = sum(len(v) for k, v in found.items() if k.split(":")[0] in TRIAGED)
    assert triaged == 90
    assert sum(len(v) for k, v in found.items() if k.startswith("masks.scad:")) == 8
    assert "masks.scad:mask2d_teardrop" not in found, "T170 built the ten that took it to 122"
    assert "masks.scad:mask2d_roundover" not in found, "T171 built the six that took it to 106"
    assert "masks.scad:mask2d_cove" not in found, "T172 built the four that took it to 102"
    assert "masks.scad:rounding_edge_mask" not in found, "T173 built the six that took it to 90"
    assert "shapes3d.scad:fillet" not in found, "the same six, reached through the forward"
