# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Every facet parameter says where its default comes from, and `res` says which way it goes (SPEC G-4, R-4, R-8).

`use_defaults(fn=64)` is how a caller sets curve resolution: once for a block, rather than
threading four numbers through every call. That only helps someone who knows it exists, and a
reader meets `fn` at a signature long before they find `pybosl2.defaults` — so the parameter's own
documentation is where the ambient mechanism has to be named.

It was named in 38 of 209 places when this was first measured. The façade had it everywhere
(T0e did that); nothing else did.

**`res` carries a second obligation and it was unmet in 96 of 97 places** (T150). R-8 requires the
documentation of `res` to say which way round the number goes, because the number is a density
whose reciprocal is a length and the engine's own example (`frep(..., res=0.1)`) reads like a
pitch: a caller who moves it the wrong way gets a coarser mesh and no warning. The clause was
written in T149 along with the guard that refuses a resolution too coarse to carry a shape, and
writing a requirement whose subject is documentation obliges the documentation -- 102 `res:`
entries said only what the parameter was for. The sweep is the same shape as T35's, which is how
the ambient clause above reached these very entries.
"""

from __future__ import annotations

import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "pybosl2"

FACET_PARAMETERS = ("fn", "fa", "fs", "res")

#: `defaults.py` defines the ambient values, so pointing its own parameters at them is circular.
#: `defaults.py` is where the ambient values live, and `sdf/_resolution.py` is where what one
#: *means* lives (`min_feature`, `refuse_bad_res`): both reason about a facet control rather than
#: accepting one, so "omitted, the ambient value applies" would be false of them (T149).
EXEMPT_FILES = {"defaults.py", "_resolution.py"}

#: Facet parameters still undocumented, and every one of them for the same reason: its callable
#: has **no `Args:` section at all**, which is a PLAN D-P4 defect in its own right and a bigger
#: job than this rule. Adding a partial `Args:` listing only the facet parameters would be worse
#: than nothing -- it reads as though the others are not parameters. So they are a backlog, and it
#: only shrinks: writing the `Args:` section removes its rows. 57 callables, recorded in
#: SPEC §12.2.
#: Facet parameters still undocumented. **Empty**: T35 wrote the missing `Args:` sections, and
#: the ambient clause landed with them. It stays here as a ratchet -- a new callable that takes a
#: facet control without saying where its default comes from has to add itself, and the test that
#: reads this list fails until it does.
KNOWN_GAPS: frozenset[str] = frozenset()


def _documented_facets() -> list[tuple[str, str, str, bool]]:
    """Return (file, callable, parameter, documented) for every public facet parameter."""
    out: list[tuple[str, str, str, bool]] = []
    for path in sorted(PACKAGE.rglob("*.py")):
        if path.name in EXEMPT_FILES:
            continue
        relative = path.relative_to(PACKAGE).as_posix()
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.FunctionDef) or node.name.startswith("_"):
                continue
            doc = ast.get_docstring(node)
            if not doc:
                continue
            names = {a.arg for a in node.args.args + node.args.kwonlyargs}
            for parameter in FACET_PARAMETERS:
                if parameter not in names:
                    continue
                entry = f"{relative}::{node.name}::{parameter}"
                if entry in KNOWN_GAPS:
                    continue
                out.append((relative, node.name, parameter, "use_defaults" in doc))
    return out


#: What an entry has to contain for a reader to know which way to move `res`. Any one of them
#: does: the rule is that the direction is stated, not that a sentence is recited.
DIRECTION_WORDS = ("finer", "1/res", "samples per")

#: `res:` entries whose subject is the resolution itself rather than a control being passed down,
#: so "higher is finer" is not what their entry is for. Short on purpose -- a long list here would
#: be the rule being talked out of.
DIRECTION_EXEMPT = frozenset({"defaults.py::resolve_res", "defaults.py::_merge", "groups.py::resolved"})

FACETS = _documented_facets()


def _res_entries() -> list[tuple[str, str, bool]]:
    """Return ``(file, callable, states_the_direction)`` for every documented `res` parameter."""
    import re

    out: list[tuple[str, str, bool]] = []
    for path in sorted(PACKAGE.rglob("*.py")):
        if path.name in EXEMPT_FILES:
            continue
        relative = path.relative_to(PACKAGE).as_posix()
        lines = path.read_text().splitlines()
        for node in ast.walk(ast.parse("\n".join(lines))):
            if not isinstance(node, ast.FunctionDef) or node.name.startswith("_"):
                continue
            if f"{relative}::{node.name}" in DIRECTION_EXEMPT:
                continue
            doc = ast.get_docstring(node)
            if not doc or "res" not in {a.arg for a in node.args.args + node.args.kwonlyargs}:
                continue
            match = re.search(r"^\s*res:\s*(.+?)(?=\n\s*\w+:|\Z)", doc, re.S | re.M)
            if match is None:
                continue
            entry = " ".join(match.group(1).split()).lower()
            out.append((relative, node.name, any(word in entry for word in DIRECTION_WORDS)))
    return out


RES_ENTRIES = _res_entries()


def test_the_res_scan_found_the_parameters() -> None:
    """The control on the check below: a scan matching nothing would pass it vacuously."""
    assert len(RES_ENTRIES) > 80, f"only {len(RES_ENTRIES)} res entries found; the scan is broken"


@pytest.mark.parametrize(("path", "callable_name"), [(f, c) for f, c, _ in RES_ENTRIES], ids=lambda v: str(v))
def test_every_res_parameter_says_which_way_round_it_goes(path: str, callable_name: str) -> None:
    """SPEC R-8: `res` is a density, and a reader cannot tell that from "sampling resolution".

    The number's reciprocal is a length -- `1/res` mm is the finest feature libfive will keep --
    so moving it the wrong way is a mesh that silently loses detail, and the engine's own
    documented example reads like a pitch. Saying so at the parameter is the only place a caller
    reliably reads.
    """
    stated = {(f, c): ok for f, c, ok in RES_ENTRIES}
    assert stated[(path, callable_name)], (
        f"{path}::{callable_name} documents `res` without saying which way round it goes. Add: "
        f'"Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8)."'
    )


def test_the_scan_found_the_parameters() -> None:
    """A scan that matched nothing would make the check below vacuous."""
    assert len(FACETS) > 100, f"only {len(FACETS)} facet parameters found; the scan is broken"


@pytest.mark.parametrize(
    ("path", "callable_name", "parameter"),
    [(f, c, p) for f, c, p, _ in FACETS],
    ids=lambda v: str(v),
)
def test_every_facet_parameter_documents_the_ambient_default(path: str, callable_name: str, parameter: str) -> None:
    """SPEC G-4: the parameter is where a reader meets `use_defaults`."""
    documented = {(f, c, p): ok for f, c, p, ok in FACETS}
    assert documented[(path, callable_name, parameter)], (
        f"{path}::{callable_name} takes {parameter!r} without saying that omitting it inherits "
        f"the ambient default. Add the clause: "
        f'"Omitted, the ambient ``use_defaults({parameter}=...)`` value applies."'
    )


def test_the_backlog_only_shrinks() -> None:
    """Writing a missing `Args:` section removes its rows; nothing may add one."""
    live = {f"{path}::{name}::{parameter}" for path, name, parameter, documented in FACETS if not documented}
    assert not live - KNOWN_GAPS, f"new undocumented facet parameters: {sorted(live - KNOWN_GAPS)}"
    stale = sorted(KNOWN_GAPS - _all_facet_entries())
    assert not stale, f"KNOWN_GAPS names parameters that are gone or now documented: {stale}"


def _all_facet_entries() -> set[str]:
    """Every facet parameter in the package, documented or not, gaps included."""
    found: set[str] = set()
    for path in sorted(PACKAGE.rglob("*.py")):
        if path.name in EXEMPT_FILES:
            continue
        relative = path.relative_to(PACKAGE).as_posix()
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.FunctionDef) or node.name.startswith("_"):
                continue
            doc = ast.get_docstring(node)
            if not doc or "use_defaults" in doc:
                continue
            names = {a.arg for a in node.args.args + node.args.kwonlyargs}
            found |= {f"{relative}::{node.name}::{p}" for p in FACET_PARAMETERS if p in names}
    return found
