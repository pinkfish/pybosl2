# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""SPEC B-9 in two dimensions: the façade is the union of what the backends build (T157).

B-9 says the façade exposes "the **union** of what the backends can build, not the intersection",
and an option reachable only by importing a backend's own constructor is the defect it names: it
ties the caller's code to that backend, which is the one thing the façade exists to prevent.

**Three mechanisms measure that, and all three stopped at `pybosl2.solid`.**

* `test_backend_matrix.py::test_the_facade_exposes_every_shared_constructors_full_surface` walks
  `solid._SHARED_3D`.
* `test_option_parity.py`'s `GAPS` walks `solid.__all__`.
* `effective_defaults()` resolves through the 3-D constructor lookup, and raises
  "the sdf backend has no shape constructor 'rect'" for every 2-D shape there is.

So the 3-D façade was measured down to zero over nine tasks while the 2-D one was never measured
at all. Widening the first of those to `pybosl2.flat` found **18 unreachable options** -- 15 real
and 3 spellings the façade already carries under another name -- where the same scan over the 3-D
façade finds none:

| shape | unreachable before T157 |
|---|---|
| `ellipse` | `circumscribe`, `uniform` |
| `rect` | `atype` |
| `regular_ngon` | `align_side`, `align_tip`, `chamfer` |
| `star` | `align_pit`, `align_tip`, `atype` |
| `trapezoid` | `chamfer`, `flip`, `rounding`, `fn`, `fa`, `fs` |

Fourteen of the fifteen are closed, and `tests/test_a_corner_treatment_is_a_dilation.py` is what
says the SDF halves are exact rather than approximate. The one left is `star(atype=)`, and the
reason is in `RECORDED` below -- it is not a missing option but a missing agreement about what a
star's anchor measures, which this scan found by asking the question.

This file is the instrument, so it has to fail if the gap comes back -- a new CSG-only 2-D option
is as easy to add and forget as a 3-D one was.
"""

from __future__ import annotations

import inspect

import pytest

import pybosl2.flat as flat
import pybosl2.sdf.shapes2d as sdf_shapes
import pybosl2.shapes2d as csg_shapes

#: Options the façade carries under a different name, with the name it carries them under. PAR-4
#: says a rename lives in one table rather than being reasoned about per shape, and
#: `test_a_synonym_really_is_the_same_option` below builds both spellings and compares, so these
#: are checked rather than asserted.
SYNONYMS: dict[str, tuple[str, ...]] = {
    "path": ("points",),
    "paths": ("points",),
    # the SDF primitives call a count `num_sides` whichever shape it belongs to; the façade keeps
    # BOSL2's two words for it, because a star's count is its tips and an n-gon's is its sides.
    "num_sides": ("sides", "tips"),
    "outer_radius": ("radius",),
    "outer_diameter": ("diameter",),
}

#: The one option still out of reach, and why. A row here is a promise the façade does not make,
#: so it needs a reason that is a measurement rather than a plan.
RECORDED: dict[str, str] = {
    "star": (
        "atype -- not a missing option but a missing agreement. The CSG star anchors to a box of "
        "+-radius in both axes; the field anchors to the star's real bounding box. At "
        "anchor=LEFT on tips=5, radius=20, inner_radius=8 those differ by 1.91mm, and the field "
        "matches none of the three atypes CSG offers. Exposing atype would promise a choice "
        "between anchor rules while the default rule itself disagrees across the backends, so "
        "the anchoring has to be reconciled first (T157)."
    ),
}

#: Parameters that are the façade's own vocabulary rather than a backend's, so a backend not
#: declaring one is not a gap: the group objects, and `res`, which only one backend has.
FACADE_OWN = frozenset({"placement", "treatment", "selection", "texturing", "res"})


def _names(function: object) -> set[str]:
    """Return the parameter names *function* declares, less `self`."""
    return set(inspect.signature(function).parameters) - {"self"}  # type: ignore[arg-type]


def _implementations(name: str) -> list[object]:
    """Return the constructors that actually build *name*, on either backend.

    The SDF 2-D primitives are suffixed (`rect2d`), and `square` is built by `rect2d` there rather
    than by a primitive of its own -- the façade routes it. Both are why this asks the modules
    rather than assuming the name.
    """
    found = [getattr(csg_shapes, name, None), getattr(sdf_shapes, name, None), getattr(sdf_shapes, name + "2d", None)]
    return [f for f in found if callable(f) and not inspect.isclass(f)]


def _unreachable() -> dict[str, list[str]]:
    """Return, per 2-D façade constructor, the options its implementations take and it does not."""
    out: dict[str, list[str]] = {}
    for name in sorted(n for n in flat.__all__ if n[0].islower()):
        front = getattr(flat, name, None)
        if not callable(front) or inspect.isclass(front):
            continue
        reachable = _names(front)
        gap: set[str] = set()
        for implementation in _implementations(name):
            gap |= _names(implementation) - reachable - FACADE_OWN
        gap = {option for option in gap if not reachable & set(SYNONYMS.get(option, (option,)))}
        if gap:
            out[name] = sorted(gap)
    return out


GAP = _unreachable()


def test_the_scan_compared_something() -> None:
    """A scan that found no 2-D constructors would make the check below vacuous.

    This is the floor `test_option_parity.py` learned to keep separately: an empty result means
    "nothing is unreachable" only if something was looked at.
    """
    looked = [n for n in flat.__all__ if n[0].islower() and _implementations(n)]
    assert len(looked) >= 8, f"only {len(looked)} of the 2-D façade's constructors were compared: {looked}"


def test_no_option_is_reachable_only_through_a_backend() -> None:
    """SPEC B-9: 15 of these, and the one left is recorded with a measurement rather than a plan."""
    live = {shape: options for shape, options in GAP.items() if shape not in RECORDED}
    assert not live, (
        f"options a 2-D shape builds that `pybosl2.flat` cannot reach, so they need an import of "
        f"the backend's own constructor (SPEC B-9): {live}. Expose them on the façade and forward "
        f"them, or add the spelling to SYNONYMS if it is the same option by another name."
    )


@pytest.mark.parametrize("shape", sorted(RECORDED))
def test_a_recorded_gap_is_still_there_and_still_only_one(shape: str) -> None:
    """The ratchet: a recorded gap that closes has to leave this table, and nothing may join it."""
    assert shape in GAP, (
        f"{shape} no longer has an unreachable option, so its row in RECORDED is stale -- delete "
        f"it, and the reason with it"
    )
    assert len(GAP[shape]) == 1, f"{shape} has grown new unreachable options: {GAP[shape]}"
    assert GAP[shape][0] in RECORDED[shape], f"{shape}'s gap is now {GAP[shape]}, which the reason does not cover"


@pytest.mark.parametrize(
    ("shape", "built", "kwargs", "synonym"),
    [
        ("regular_ngon", "sides", {"radius": 20}, "num_sides"),
        ("star", "tips", {"radius": 20, "inner_radius": 8}, "num_sides"),
        ("star", "radius", {"tips": 5, "inner_radius": 8}, "outer_radius"),
        ("star", "diameter", {"tips": 5, "inner_radius": 8}, "outer_diameter"),
    ],
    ids=["ngon-sides", "star-tips", "star-radius", "star-diameter"],
)
def test_a_synonym_really_is_the_same_option(shape: str, built: str, kwargs: dict[str, float], synonym: str) -> None:
    """A rename exempted in `SYNONYMS` is checked by building both ways, not by being listed.

    PAR-4's other half, which has no budget: a name missing from the translation table surfaces as
    "the backend cannot do this" when it can and merely calls it something else. A name *wrongly*
    in the table is the same mistake inverted -- it hides a real gap -- so the exemption pays for
    itself here.
    """
    front = getattr(flat, shape)
    value = 7 if built in {"sides", "tips"} else 20.0
    through_facade = front(**{built: value}, **kwargs).bounds()
    # the implementation to compare against is whichever one declares the synonym -- `num_sides`
    # is the field primitive's word and `outer_radius` is the CSG one's, so picking by position
    # compared a spelling against a constructor that had never heard of it.
    declaring = [f for f in _implementations(shape) if synonym in _names(f)]
    assert declaring, f"no implementation of {shape} declares {synonym}, so SYNONYMS is stale"
    direct = declaring[0](**{synonym: value}, **kwargs).bounds()  # type: ignore[operator]
    assert through_facade.width == pytest.approx(direct.width, abs=1e-9), (
        f"{shape}: the façade's {built}= and the backend's {synonym}= build different shapes, so "
        f"they are not synonyms and the gap SYNONYMS hides is real"
    )
