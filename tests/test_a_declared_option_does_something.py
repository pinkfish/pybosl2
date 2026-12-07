# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""A declared option that quietly does nothing (SPEC B-9, PAR-4).

B-9 gives a backend exactly two honest answers to an option it cannot honour: build it, or refuse
it with the parameter named. Three instruments check the first half of that and one checks the
second, and until T158 every one of them read a *signature*:

* `test_backend_matrix.py`'s reach scan -- is the option **declared** on the façade.
* `test_option_parity.py`'s `GAPS` -- is it declared on both backends.
* `test_the_flat_facade_is_the_union.py` -- T157's widening of the first to the plane.
* `test_the_facade_forwards_what_it_declares` -- does the *source* of the façade mention it.

None of them builds the shape. So an option that the façade declares, documents, accepts and then
drops on the floor passes all four, and `pybosl2.flat.square` dropped three of them:

| call | CSG backend | SDF backend, before T158 |
|---|---|---|
| `square(size=20, rounding=4)` | corner cut back to (10, -6) | **identical field to the untreated square** |
| `square(size=20, chamfer=4)` | corner cut back to (10, -6) | **identical field to the untreated square** |
| `square(size=20, center=False)` | translated to span 0..20 | **still centred on the origin** |
| `circle(points=Path2D(3 pts))` | circumcircle, centre (10, 3.4286) | **unit circle at the origin** |
| `circle(corner=..., radius=6)` | tangent circle, centre (6, 6) | **unit circle at the origin** |
| `ellipse(radius=[10,6], uniform=True)` | **edges still unequal** | no facets (B-9's carve-out) |
| `circle/rect/square(anchor=[-1, -1])` | **refused**: "No Anchor member matches" | honoured |

The first five are the defect B-9 exists to forbid -- not a refusal naming the option, a quietly
different answer -- and the façade's own rendered docstring example was `square(size=20,
rounding=2)`. The sixth is both backends agreeing on nothing: `ellipse`'s own docstring said
"`uniform` ... is not implemented". The seventh is the mirror image, a well-formed 2-D corner
anchor refused by three of the nine constructors and accepted by the other six.

**What this file measures that a signature cannot.** For every option of every `pybosl2.flat`
constructor, on both backends: build the shape with the option left out, build it again with each
of a list of probe values, and compare. Three verdicts -- *honoured* (some value changed the
answer), *refused* (it raised, naming itself), *dropped* (every value gave the same answer and
nothing was said). Only the third is a defect. The probe *list* is what makes this reliable: one
value is a coin toss, because `center=True` is already the default, `atype=PERIM` means nothing at
a centre anchor, `align_side` by one step is a symmetry of a hexagon, and `flip` does nothing
without a negative treatment. Each of those read as "dropped" on the first pass here and none of
them is.

**The evidence is not the same strength on the two backends, and that matters.** On the SDF
backend the fingerprint is the field sampled on a grid, which is realized geometry. On the CSG
backend it is the OpenSCAD source, and for the three constructors that emit a native primitive
call rather than a polygon -- `square`, `circle`, `text` -- that source *records the argument*
whether or not the font or CSG engine acts on it. Measured: `text(language="fr")` changes the dump
and leaves the glyphs alone. So a CSG verdict of "honoured" here means "reached the backend call",
which is the claim `test_the_facade_forwards_what_it_declares` already makes by reading the source;
the geometric claim is the SDF one. Both are asserted, because a drop before the backend call is
still a drop.
"""

from __future__ import annotations

import inspect
import math

import pytest

import pybosl2.flat as facade
from pybosl2._backend import use_backend
from pybosl2._edges_lang import Anchor
from pybosl2._helpers import _segment_lengths_closed, ellipse_uniform_points
from pybosl2.defaults import use_defaults
from pybosl2.path2d import Path2D
from pybosl2.sdf._libfive import lv
from pybosl2.shapes2d.square import _rect_path

#: Resolution knobs and grouped-argument spellings. The groups are checked by their own tests
#: (SPEC G-1); `res`/`fn`/`fa`/`fs` are the ambient ones B-9 carves out.
AMBIENT = frozenset({"fn", "fa", "fs", "res", "placement", "treatment"})

#: A call every shape builds from, chosen so each probe below is visible against it.
BASES: dict[str, dict[str, object]] = {
    "circle": {"radius": 10},
    "ellipse": {"radius": [10, 6]},
    "polygon": {"points": Path2D([[0, 0], [20, 0], [20, 10], [0, 14]])},
    "rect": {"size": [20, 12]},
    "regular_ngon": {"sides": 6, "radius": 12},
    "square": {"size": 20},
    "star": {"tips": 5, "radius": 20, "inner_radius": 9},
    "text": {"text": "Ab", "size": 10},
    "trapezoid": {"height": 12, "width1": 20, "width2": 10},
}

#: Values to try for each option. A *list*, and the option counts as honoured when **any** of them
#: changes the answer: a single value is a coin toss against a default, a synonym the base already
#: fixes, or a symmetry of the base shape. Every entry here was needed -- see the module docstring.
PROBES: dict[str, list[object]] = {
    "radius": [7, 14],
    "diameter": [9, 30],
    "size": [[14, 9], 31],
    "sides": [7, 11],
    "tips": [7, 11],
    "inner_radius": [5, 14],
    "inner_diameter": [7, 27],
    "outer_radius": [11, 17],
    "outer_diameter": [23, 31],
    "side": [8, 19],
    "step": [2, 3],
    "points": [Path2D([[0, 0], [20, 0], [10, 14]])],
    "corner": [Path2D([[0, 20], [0, 0], [25, 0]])],
    "rounding": [2.5, 1.0],
    "chamfer": [2.5, 1.0],
    "realign": [True],
    "circumscribe": [True],
    "uniform": [True],
    "align_tip": [[0, 1], [1, 1]],
    "align_side": [[0, 1], [1, 1]],
    "align_pit": [[0, 1], [1, 1]],
    "anchor": [Anchor.LEFT, [-1, -1], [1, 1]],
    "spin": [30, 17],
    "center": [True, False],
    "atype": ["perim", "hull", "intersect"],
    "flip": [True],
    "height": [9, 21],
    "width1": [14, 27],
    "width2": [6, 23],
    "angle": [50, 70],
    "shift": [3, -4],
    "text": ["Cd", "WWW"],
    "font": ["Courier", "Liberation Mono"],
    "halign": ["right", "left"],
    "valign": ["top", "bottom"],
    "spacing": [1.4, 0.6],
    "direction": ["rtl", "ttb"],
    "language": ["fr", "he"],
    "script": ["hebr", "arab"],
}

#: A different base for one option, where the usual one already fixes the same quantity by another
#: name and the probe could not be seen against it. `ellipse(diameter=)` cannot show against a
#: base that gives `radius`; `regular_ngon(side=)` cannot show against one that gives `radius`;
#: `star(step=)` derives the inner radius and cannot show against one that gives it. The last is
#: different in kind: `trapezoid(flip=)` only decides which way a **negative** treatment points,
#: so there is nothing to see without one -- and a negative treatment is refused on the field, so
#: there the base itself raises and the verdict is "refused" rather than "dropped" (T157).
BASE_OVERRIDES: dict[tuple[str, str], dict[str, object]] = {
    ("ellipse", "diameter"): {},
    ("regular_ngon", "side"): {"sides": 6},
    ("star", "step"): {"tips": 7, "radius": 20},
    ("trapezoid", "flip"): {"height": 12, "width1": 20, "width2": 10, "rounding": -3},
}

#: (backend, shape, option) triples the scan accepts as *accepted and ignored*, with the reason.
#: Each is a claim, not a waiver: B-9 lets a backend ignore what describes tessellation rather
#: than shape, and nothing else gets in here. Any new entry needs a sentence of this kind, and the
#: five below are the whole of it -- every other option of every `pybosl2.flat` constructor
#: changes what the backend builds or refuses by name.
ACCEPTED_AND_IGNORED: dict[tuple[str, str, str], str] = {
    ("sdf", "circle", "spin"): (
        "a circle is its own rotation group, so turning one about its centre is a no-op in any "
        "exact representation. The CSG backend reads as honouring it only because the OpenSCAD "
        "source records the rotation it then applies to a rotationally symmetric shape."
    ),
    ("sdf", "ellipse", "realign"): (
        "where the approximating polygon's first vertex sits; a field has no vertices (B-9)."
    ),
    ("sdf", "ellipse", "circumscribe"): (
        "whether the approximating polygon is inside or outside the ideal ellipse; a field *is* "
        "the ideal ellipse, so there is no polygon to put either side of it (B-9)."
    ),
    ("sdf", "ellipse", "uniform"): (
        "whether the approximating polygon's edges are of equal length; a field has no edges "
        "(B-9). Implemented on the backend that has them -- see "
        "`pybosl2._helpers.ellipse_uniform_points`, ported from BOSL2's own refinement, and "
        "`ellipse_circum_uniform_points` for the circumscribed half, ported in T162."
    ),
    ("sdf", "text", "language"): (
        "both backends hand this to the host's font engine, which is where the glyphs come from "
        "in either case (SPEC B-10). Measured on this machine: the shaper leaves `Ab` alone for "
        "`fr` and `he` alike, so there is nothing for either backend to differ about. The CSG "
        "reading of `honoured` is the OpenSCAD source recording the argument, not the glyphs."
    ),
    ("sdf", "text", "script"): "the same font engine's business as `language`, above.",
}

GRID = [(i * 1.0, j * 1.0) for i in range(-13, 14, 2) for j in range(-13, 14, 2)]


def _fingerprint(backend: str, shape: object) -> object:
    """Return something that differs exactly when the built shape does.

    Args:
        backend: Which backend built it, which decides what evidence there is.
        shape: The built shape.

    Returns:
        The field sampled on a grid (SDF) or the OpenSCAD source (CSG). See the module docstring
        on why these are not the same strength of evidence.

    """
    if backend == "csg":
        return str(shape)
    tree = shape._sdf_fn(lv.x(), lv.y())  # type: ignore[attr-defined]
    return tuple(round(float(tree(x, y, 0.0)), 9) for x, y in GRID)


def _verdict(backend: str, name: str, option: str) -> str:
    """Return "honoured", "refused" or "dropped" for one option of one shape on one backend.

    Args:
        backend: The backend to build on.
        name: The `pybosl2.flat` constructor's name.
        option: The parameter to probe.

    Returns:
        The verdict. "dropped" is the only one that is a defect.

    """
    constructor = getattr(facade, name)
    base = BASE_OVERRIDES.get((name, option), BASES[name])
    with use_backend(backend):
        try:
            reference = _fingerprint(backend, constructor(**base))
        except Exception:
            return "refused"
        refused = False
        for value in PROBES[option]:
            try:
                if _fingerprint(backend, constructor(**base, **{option: value})) != reference:
                    return "honoured"
            except Exception:
                refused = True
    return "refused" if refused else "dropped"


def _options(name: str) -> list[str]:
    """Return the probeable options of one `pybosl2.flat` constructor.

    Args:
        name: The constructor's name.

    Returns:
        Its parameters, less the ambient knobs and whatever the base already fixes.

    """
    return [
        p
        for p in inspect.signature(getattr(facade, name)).parameters
        if p not in AMBIENT and p in PROBES and p not in BASE_OVERRIDES.get((name, p), BASES[name])
    ]


CASES = [(name, option) for name in sorted(BASES) for option in _options(name)]


@pytest.mark.parametrize(("backend", "name", "option"), [(b, n, o) for b in ("csg", "sdf") for n, o in CASES])
def test_no_declared_option_is_quietly_dropped(backend: str, name: str, option: str) -> None:
    """SPEC B-9: build it or refuse it by name -- never accept it and change nothing."""
    verdict = _verdict(backend, name, option)
    reason = ACCEPTED_AND_IGNORED.get((backend, name, option))
    if reason is not None:
        assert verdict == "dropped", (
            f"{name}({option}=) now does something on the {backend} backend. That is better than "
            f"the recorded state, so take its entry out of ACCEPTED_AND_IGNORED, where it says: "
            f"{reason}"
        )
        return
    assert verdict != "dropped", (
        f"{name}({option}=) is declared on pybosl2.flat, accepted on the {backend} backend and "
        f"changes nothing it builds: every one of {PROBES[option]!r} gave the same answer as "
        f"leaving it out, and nothing was raised. Build it, or refuse it with the parameter "
        f"named (SPEC B-9)."
    )


def test_the_scan_can_actually_see_a_drop() -> None:
    """A scan that reported "honoured" for everything would pass whatever the code did.

    The floor the parametrized test cannot provide for itself: a constructor that takes an option
    and ignores it has to come back "dropped". This is the shape `pybosl2.flat.square` was in
    before T158, reproduced in four lines so the verdict is anchored to something known.
    """

    def ignores_its_rounding(size: float = 20, rounding: float = 0) -> object:
        _ = rounding
        from pybosl2.sdf.shapes2d import rect2d

        return rect2d(size, res=10)

    with use_backend("sdf"):
        reference = _fingerprint("sdf", ignores_its_rounding())
        assert all(_fingerprint("sdf", ignores_its_rounding(rounding=r)) == reference for r in (2.5, 1.0)), (
            "the fingerprint does not even agree with itself"
        )
    # ...and the real one, with the same probe values, does not.
    assert _verdict("sdf", "square", "rounding") == "honoured"


def test_the_scan_compared_every_flat_constructor() -> None:
    """An empty or shrunken case list would make the ratchet above vacuous."""
    offered = {n for n in facade.__all__ if n[0].islower() and callable(getattr(facade, n, None))}
    assert set(BASES) == offered, f"BASES and pybosl2.flat have drifted: {offered ^ set(BASES)}"
    assert len(CASES) > 40, f"only {len(CASES)} shape/option pairs were probed"


def _worst_on(shape: object, path: "list[list[float]]") -> float:
    """Return the largest |field| over *path* -- T47's instrument, in the plane.

    A bounding box cannot tell a rounded corner from a chamfered one of the same depth, and both
    fit inside the untreated box. The strongest cross-backend statement available is whether the
    field is zero at every vertex of the outline the *other* backend builds.

    Args:
        shape: The SDF 2-D shape.
        path: The CSG outline's vertices.

    Returns:
        The worst absolute field value over them.

    """
    tree = shape._sdf_fn(lv.x(), lv.y())  # type: ignore[attr-defined]
    return max(abs(float(tree(float(p[0]), float(p[1]), 0.0))) for p in path)


@pytest.mark.parametrize("treatment", ["rounding", "chamfer"])
def test_a_treated_square_lands_on_the_csg_outline(treatment: str) -> None:
    """The dropped treatment, closed: the field is zero at every vertex the CSG square cuts to.

    `square` is `rect` with one size, which is why the fix is four arguments and not a new field:
    `square2d` had always delegated to `rect2d` and merely declined to pass these two on.
    """
    amount: dict[str, float] = {treatment: 4.0}
    path = _rect_path([20.0, 20.0], **amount, fn=64)  # type: ignore[arg-type]
    with use_backend("sdf"), use_defaults(fn=64):
        worst = _worst_on(facade.square(size=20, **amount), path)
    assert worst < 1e-12, f"the field misses the CSG {treatment} outline by {worst}mm"


def test_an_untreated_square_does_not_land_on_a_treated_outline() -> None:
    """The negative control: the shape this call used to build is measurably the wrong one.

    Without it the test above would also pass if `_rect_path` were returning the plain corners.
    The square that ignored its rounding missed BOSL2's own outline by millimetres, not microns.
    """
    path = _rect_path([20.0, 20.0], rounding=4.0, fn=64)
    from pybosl2.sdf.shapes2d import rect2d

    with use_backend("sdf"):
        worst = _worst_on(rect2d([20.0, 20.0], res=10), path)
    assert worst > 1.0, f"an untreated square is only {worst}mm from the rounded outline"


def test_a_fitted_circle_passes_through_the_points_it_was_given() -> None:
    """`circle(points=)`: the circumcircle, exact on the field -- no field had to be invented.

    Both fitted forms were closed-form arithmetic in `pybosl2._helpers` before T158, called only
    by the CSG constructor. The field path accepted the same two parameters and built a unit
    circle at the origin.
    """
    three = Path2D([[0.0, 0.0], [20.0, 0.0], [10.0, 14.0]])
    with use_backend("sdf"):
        built = facade.circle(points=three)
    assert _worst_on(built, three.to_list) < 1e-12


def test_a_corner_circle_is_tangent_to_both_of_its_legs() -> None:
    """`circle(corner=)`: tangent to both arms, which fixes the centre on the angle bisector."""
    corner = Path2D([[0.0, 20.0], [0.0, 0.0], [25.0, 0.0]])
    with use_backend("sdf"):
        built = facade.circle(corner=corner, radius=6)
    # A right-angled corner at the origin: the circle of radius 6 touches x=0 at (0,6) and y=0
    # at (6,0), and its centre is (6,6) -- the deepest point, at -6.
    assert _worst_on(built, [[0.0, 6.0], [6.0, 0.0]]) < 1e-12
    tree = built._sdf_fn(lv.x(), lv.y())  # type: ignore[attr-defined]
    assert abs(float(tree(6.0, 6.0, 0.0)) + 6.0) < 1e-12


def test_a_uniform_ellipse_has_edges_of_equal_length() -> None:
    """`ellipse(uniform=)`, which both backends ignored: the defining property, and its control.

    BOSL2 reaches this by iterative refinement and so does this port, because there is no closed
    form. The control is the polygon the call used to return: equal angular steps give edges that
    differ by millimetres on a 10x6 ellipse.
    """
    for sides in (5, 6, 8, 12):
        for realign in (False, True):
            points = ellipse_uniform_points(10.0, 6.0, sides, realign)
            assert len(points) == sides
            lengths = _segment_lengths_closed(points)
            assert max(lengths) - min(lengths) < 1e-9, f"n={sides} realign={realign}: {lengths}"
    equal_angle = [[10.0 * math.cos(2 * math.pi * i / 8), 6.0 * math.sin(2 * math.pi * i / 8)] for i in range(8)]
    spread = _segment_lengths_closed(equal_angle)
    assert max(spread) - min(spread) > 1.0, "the equal-angle polygon already had equal edges"


def test_the_two_uniform_treatments_work_together() -> None:
    """Refused by name from T158 to T162, on a reason that was about the construction.

    BOSL2 does reach the equal-sided *circumscribed* polygon with a root-find whose solution does
    not always exist -- and it picks a side count the solution exists at, so the refusal fired on
    almost every call rather than on the ones with no answer. The polygon's own properties are
    measured in `test_an_equal_sided_polygon_outside_the_ellipse.py`; what this file is for is
    that the option is reachable from the facade and does something, so that is what it asks.
    """
    with use_backend("csg"):
        both = str(facade.ellipse(radius=[10, 6], uniform=True, circumscribe=True))
        neither = str(facade.ellipse(radius=[10, 6]))
        assert both != neither
        assert "polygon" in both


@pytest.mark.parametrize("name", sorted(BASES))
@pytest.mark.parametrize("backend", ["csg", "sdf"])
def test_a_two_component_anchor_vector_means_the_same_as_a_padded_one(backend: str, name: str) -> None:
    """A 2-D corner anchor is `[-1, -1]`; three of the nine constructors used to refuse it.

    `resolve_anchor` searched the `Anchor` members for an exact match and every member's value is
    a triple, so the two-component form matched nothing and came back as "No Anchor member
    matches vector [-1, -1]" -- from `circle`, `rect` and `square`, while the other six and both
    field paths accepted it. The fix is padding, which is also what makes this test sayable.
    """
    with use_backend(backend):
        flat, padded = (
            _fingerprint(backend, getattr(facade, name)(**BASES[name], anchor=anchor))
            for anchor in ([-1, -1], [-1, -1, 0])
        )
    assert flat == padded


@pytest.mark.parametrize("atype", ["hull", "intersect", "nonsense"])
def test_rect_refuses_a_value_from_another_shapes_vocabulary_on_both_backends(atype: str) -> None:
    """An unknown option *value* is the same defect as an unknown option (SPEC B-9).

    `rect`'s anchor type is box or perimeter; "hull" and "intersect" belong to the round shapes.
    The CSG constructor has always said so by name, and the field path accepted all three -- and
    "nonsense" with them -- and anchored to the box regardless.
    """
    for backend in ("csg", "sdf"):
        with use_backend(backend), pytest.raises(ValueError, match="atype must be one of"):
            facade.rect(size=[20, 12], atype=atype)
