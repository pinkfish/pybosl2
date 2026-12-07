# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Parity is measured per option, not just per shape (SPEC PAR-4).

`tests/test_backend_matrix.py` builds the same *shapes* on both backends and that has always
passed. PAR-4 asks for more: if the CSG cuboid takes `rounding`, `chamfer`, `edges` and
`except_edges`, the SDF cuboid takes the same ones. Nothing walked the two constructors' parameter
lists and compared them until T39, which found **176** options one backend has and the other does
not. T40 and T41 closed 88 of them, and what they closed says more than the count.

T40, 63 of which none needed a distance field anyone had to invent:

* 38 were `spin` and `orient`, missing from *every* SDF constructor. A rotation about Z and a
  rotation of +Z onto a direction are exact in a field; they had simply never been written.
* 11 were `center`, which is not a shape option at all -- it is `anchor` spelled as a boolean.
* 14 were pure forwarding: `cube` is `cuboid`, and `cylinder` and `zcyl` are `cyl`, on both
  backends -- but the SDF aliases each kept their own field and so quietly lacked the rim
  treatments and the `shift` the thing they alias had built all along.

T41, the 25 texture options, which looked like the hard ones and were not. The CSG backend has no
"texture" primitive either: `textured_cylinder_vnf` reduces every texture to a grid of heights and
*then* places vertices. The displacement map exists before either backend sees it, so building a
field from it crosses nothing (B-5). See `tests/test_sdf_texture.py`.

T42, 47 more: `chamfer_angle`, `from_end` and `extra` (nine options across five cylinder spellings
that are one field), and `cuboid`'s two-corner form. The CSG backend states the rim as a **2-D
profile** it revolves, which gives an exact thing to check -- the field is zero at every vertex of
it. See `tests/test_sdf_rim.py`.

T43, `prismoid`'s six edge treatments, which this backend's own docstring called out of scope. The
CSG backend derives nothing either: it hulls the two end cross-sections, and a hull's slice is the
Minkowski blend `(1-t)A + tB`, which for a rounded or chamfered rectangle is the same shape with
its size and its amount interpolated. See `tests/test_sdf_prismoid.py`.

T44, `rect_tube`'s remaining fifteen. It is an outer prismoid with an inner one taken out of it on
both backends, so once T43 landed there was nothing left to write but the subtraction -- and
somewhere shared to put the eighty lines of rule that get from its twenty-odd arguments to those
two shapes (`pybosl2._helpers.resolve_rect_tube`).

T45, `teardrop=` and `clip_angle=` on the five cylinder spellings -- the first gap here that was
different in kind. A fillet clipped at an angle is a **non-convex** corner, so it is a union rather
than an intersection: the full fillet `min`-ed with the wedge between the chord and the end face.
Everything closed before it was an intersection of convex pieces. See `tests/test_sdf_rim.py`.

T46, the `teardrop` *shape*'s per-end caps and chamfers -- `prismoid`'s argument again: the CSG
backend hulls a chain of cross-sections, so the section runs piecewise-linearly along the axis and
a chamfered end is one more station in that chain.

T47, `trimcorners` -- and the instrument, which was there all along. `PyOpenSCAD.mesh()` returns
real vertices, so the strongest cross-backend statement available is "is the field zero at every
vertex of the mesh the other backend builds". No box could have settled this one: the trimmed and
untrimmed solids have the *same* box and differ by one vertex out of 24.

T48, `regular_prism`'s `shift` -- the last option one backend built and the other refused.

**Two remain, and neither is a parity gap**: `cuboid`/`cube`'s `teardrop` raises
`Bosl2NotImplementedError` on the *CSG* backend too, so it is a feature neither backend has. From
176 to nothing that one side can do and the other cannot.

Two things this separates, because they are different defects:

* **A missing option** is honest parity debt. A caller who passes it gets
  `UnsupportedByBackendError` naming the parameter (B-9), which is the right answer while it is
  missing. Ratcheted per shape below; the number only goes down.
* **A missing *translation*** is not. Where a backend spells the same option differently, PAR-4
  says the difference lives in one central table -- and a name absent from that table reaches the
  refusal and comes back as "the sdf backend cannot do this", which is false when it can and
  merely calls it something else. `tube(outer_radius1=8)` built on CSG and refused on SDF until
  T39, whose `outer_r1` is the same option. That half has no budget.
"""

from __future__ import annotations

import inspect

import pytest

from pybosl2._csg import CsgBackend
from pybosl2.sdf import SdfBackend

#: Controls that describe *tessellation* rather than shape. SPEC B-9 already says a backend with no
#: facets is not missing a feature when it cannot honour these, so they are not a parity gap.
TESSELLATION = frozenset({"fn", "fa", "fs", "res", "realign", "circumscribe"})

#: How many options the SDF backend lacks, per shape. Honest parity debt: each is refused with the
#: parameter named (B-9) rather than silently dropped. Only shrinks -- and as of T63 it is **empty**.
#: The last two were `cube`/`cuboid`'s `teardrop=`, which were at parity by neither backend having
#: it: CSG refused and SDF had no such parameter. A row here is a promise one backend keeps and the
#: other does not; adding one back needs a spec item saying which and why.
OPTION_GAPS: dict[str, int] = {}


def _facade_shapes() -> list[str]:
    """Every shape the façade offers that both backends claim to build."""
    import pybosl2.solid as facade

    return sorted(n for n in facade.__all__ if callable(getattr(facade, n, None)))


def _options(backend: object, shape: str) -> set[str] | None:
    """Return the options a backend's constructor for *shape* declares, or None if it has none."""
    try:
        constructor = backend.constructor(shape)  # type: ignore[attr-defined]
    except Exception:
        return None
    return set(inspect.signature(constructor).parameters) - TESSELLATION - {"self"}


def _reverse_gaps() -> dict[str, list[str]]:
    """Return, per shape, the options *SDF* takes that CSG has no spelling for.

    :func:`_gaps` asks whether the SDF constructor keeps every promise the CSG one makes, and that
    has been the measure of parity since T39. PAR-4 is mutual, and this is its other half: a
    backend can also be *ahead*, and then the gap is in the one the parity figure treats as the
    reference, so the figure reads zero while a caller's call still refuses on one side.

    It found two the moment it was written -- `regular_prism`'s `outer_radius=`/`outer_diameter=`,
    BOSL2's `or=`/`od=`, built on the SDF backend and never on the CSG one -- and pulling that
    thread is what found T130's rim geometry.
    """
    csg, sdf = CsgBackend(), SdfBackend()
    reverse = {v: k for k, v in SdfBackend._OWN_NAMES.items()}
    out: dict[str, list[str]] = {}
    for shape in _facade_shapes():
        c, s = _options(csg, shape), _options(sdf, shape)
        if c is None or s is None:
            continue
        missing = sorted(name for name in s - c if reverse.get(name, name) not in c)
        if missing:
            out[shape] = missing
    return out


def _gaps() -> dict[str, list[str]]:
    """Return, per shape, the options CSG takes that SDF has no spelling for."""
    csg, sdf = CsgBackend(), SdfBackend()
    own = SdfBackend._OWN_NAMES
    out: dict[str, list[str]] = {}
    for shape in _facade_shapes():
        c, s = _options(csg, shape), _options(sdf, shape)
        if c is None or s is None:
            continue
        missing = sorted(name for name in c - s if own.get(name, name) not in s)
        if missing:
            out[shape] = missing
    return out


GAPS = _gaps()
REVERSE_GAPS = _reverse_gaps()


def test_both_backends_were_actually_compared() -> None:
    """A comparison that found no shared shapes would make the checks below vacuous."""
    csg, sdf = CsgBackend(), SdfBackend()
    shared = [s for s in _facade_shapes() if _options(csg, s) and _options(sdf, s)]
    assert len(shared) > 15, f"only {len(shared)} shapes are built by both backends"


def test_no_shape_has_an_option_gap_at_all() -> None:
    """SPEC PAR-4, stated directly now that the measure is zero.

    The per-shape ratchet below parametrizes over the shapes carrying debt, so with none left it
    parametrizes over nothing. Before T83 that reported as a **skip** -- and a skip is what it
    would also report if `GAPS` were empty because the scan had broken. The `or ["(none)"]`
    fallback stops the silence; this states the rule, which is the part a fallback cannot do.
    """
    live = {shape: sorted(options) for shape, options in GAPS.items() if options}
    assert not live, f"options one backend takes and the other does not: {live}"
    # `GAPS` holds only the shapes that *have* a gap, so it is empty when the measure is zero and
    # says nothing about whether anything was compared. `test_both_backends_were_actually_compared`
    # above is the floor -- which is why it exists separately, and why this does not repeat it.


@pytest.mark.parametrize("shape", sorted(set(GAPS) | set(OPTION_GAPS)) or ["(none)"])
def test_no_shape_grows_its_option_gap(shape: str) -> None:
    """SPEC PAR-4: the two backends' option sets converge, never diverge."""
    actual, budget = len(GAPS.get(shape, [])), OPTION_GAPS.get(shape, 0)
    if actual > budget:
        pytest.fail(
            f"{shape}: the SDF backend lacks {actual} of the CSG options, budget {budget}. "
            f"New: {sorted(set(GAPS[shape]))[:5]}. Implement it on both backends, or add the "
            f"spelling to SdfBackend._OWN_NAMES if it is the same option by another name (PAR-4)."
        )
    if actual < budget:
        pytest.fail(f"{shape} is down to {actual} from {budget}; lower its entry in OPTION_GAPS.")


def test_neither_backend_is_ahead_of_the_other() -> None:
    """Parity is mutual: an option one backend takes, the other takes or translates (SPEC PAR-4).

    There is no budget to go with this one, because a row here is not honest debt the way a row in
    `OPTION_GAPS` is. There, the missing option refuses with its own name (B-9) and the parity
    figure counts it. Here the figure reads zero and the call still refuses, which is the worse
    failure of the two -- so the only way to add a shape to this list is to take an option off the
    backend that has it.
    """
    assert not REVERSE_GAPS, (
        "the sdf backend declares options the csg backend has no spelling for: "
        + "; ".join(f"{shape}({', '.join(options)})" for shape, options in sorted(REVERSE_GAPS.items()))
        + ". Build them on csg too, or take them off sdf -- a backend being *ahead* leaves the "
        "parity figure reading zero while the call still refuses on one side (SPEC PAR-4)."
    )


def test_the_reverse_scan_can_actually_see_a_gap() -> None:
    """An empty result has to be distinguishable from a scan that compares nothing.

    `test_both_backends_were_actually_compared` does this for the forward direction; this does it
    for the reverse, by the same means and for the same reason. The reverse scan reported nothing
    for every shape in this library until it was written, because it did not exist.
    """
    csg, sdf = CsgBackend(), SdfBackend()
    shared = [s for s in _facade_shapes() if _options(csg, s) and _options(sdf, s)]
    assert len(shared) > 15, f"only {len(shared)} shapes are built by both backends"
    # The translation table has to invert, or every renamed option would read as a reverse gap and
    # the assertion above would be noise rather than a measure.
    reverse = {v: k for k, v in SdfBackend._OWN_NAMES.items()}
    assert len(reverse) == len(SdfBackend._OWN_NAMES), "two csg names map to one sdf name; the inverse is lossy"
    assert reverse["num_sides"] == "sides", "the inverse table does not invert"


def test_the_budget_names_no_shape_that_is_gone() -> None:
    """A row for a shape neither backend builds makes the debt look larger than it is."""
    shapes = set(_facade_shapes())
    assert not set(OPTION_GAPS) - shapes, (
        f"OPTION_GAPS names shapes the façade does not offer: {sorted(set(OPTION_GAPS) - shapes)}"
    )


def test_no_option_is_refused_that_is_only_spelled_differently() -> None:
    """PAR-4's other half, which has no budget: a rename is not a capability gap.

    A near-synonym pair -- `outer_radius1` against `outer_r1`, `sides` against `num_sides` -- means
    both backends can do the thing and disagree about its name. Left out of the translation table
    it surfaces as `UnsupportedByBackendError`, telling the caller the backend cannot do something
    it can. The heuristic is deliberately narrow: two names count as the same option when one is an
    abbreviation of the other formed by dropping whole words or vowels.
    """

    def looks_like(a: str, b: str) -> bool:
        """Whether *b* reads as an abbreviation of *a* (or the reverse)."""
        short, long = sorted((a, b), key=len)
        if short == long:
            return False
        # `outer_radius1` -> `outer_r1`: same first and last character of every underscore part.
        parts_long, parts_short = long.split("_"), short.split("_")
        if len(parts_long) == len(parts_short):
            return all(p.startswith(q[0]) and p[-1] == q[-1] for p, q in zip(parts_long, parts_short, strict=True))
        # `inner_diameter1` -> `id1`: initials of the words, plus any trailing digits.
        initials = "".join(p[0] for p in parts_long) + "".join(c for c in parts_long[-1] if c.isdigit())
        return initials == short

    csg, sdf = CsgBackend(), SdfBackend()
    own = SdfBackend._OWN_NAMES
    untranslated: list[str] = []
    for shape in _facade_shapes():
        c, s = _options(csg, shape), _options(sdf, shape)
        if c is None or s is None:
            continue
        for missing in sorted(c - s):
            if own.get(missing, missing) in s:
                continue
            for candidate in sorted(s - c):
                if looks_like(missing, candidate):
                    untranslated.append(f"{shape}: {missing!r} (csg) is {candidate!r} (sdf)")
    assert not untranslated, (
        "the same option under two names, with no entry in SdfBackend._OWN_NAMES (SPEC PAR-4, "
        "PLAN B-P2). The caller is told the backend cannot do something it can:\n  " + "\n  ".join(untranslated)
    )


@pytest.mark.parametrize(
    ("shape", "kwargs"),
    [
        ("cuboid", {"size": [40, 20, 10]}),
        ("cube", {"size": 20}),
        ("prismoid", {"size1": [20, 20], "size2": [10, 10], "height": 10}),
        ("wedge", {"size": [20, 10, 10]}),
        ("cyl", {"height": 20, "radius": 5}),
        ("sphere", {"radius": 10}),
    ],
)
def test_spin_and_orient_place_the_same_on_both_backends(shape: str, kwargs: dict[str, object]) -> None:
    """SPEC PAR-4 and PAR-5: the same options, and the same result from them.

    `spin` and `orient` were missing from every SDF constructor -- 38 of the 176 gaps -- and
    nothing about a distance field made them hard. They are a rotation about Z and a rotation of
    +Z onto a direction, which a field expresses exactly; they had simply never been written.

    Shapes that are round about Z were compared on `orient` only until T49: their geometry
    matched, but the SDF box grew under a spin that could not move them, because `rotate`
    recomputed it from the rotated *corner box*. They are compared on the spin too now, which is
    what the exclusion existed to wait for.
    """
    from pybosl2 import Anchor, use_backend
    from pybosl2 import solid as facade

    for placement in ({"orient": Anchor.RIGHT}, {"spin": 45}, {"spin": 30, "orient": Anchor.BACK}):
        sizes = {}
        for backend in ("csg", "sdf"):
            with use_backend(backend):
                sizes[backend] = [round(v, 1) for v in getattr(facade, shape)(**kwargs, **placement).bounds().size]
        assert sizes["csg"] == pytest.approx(sizes["sdf"], abs=0.2), f"{shape} {placement}: {sizes}"


@pytest.mark.parametrize(
    ("shape", "kwargs"),
    [
        ("cube", {"size": 10}),
        ("prismoid", {"size1": [20, 20], "size2": [10, 10], "height": 10}),
        ("wedge", {"size": [20, 10, 10]}),
        ("rect_tube", {"height": 10, "size": 20, "wall": 2}),
        ("tube", {"height": 10, "outer_radius": 8, "inner_radius": 4}),
        ("torus", {"outer_radius": 10, "inner_radius": 4}),
        ("xcyl", {"height": 10, "radius": 5}),
        ("ycyl", {"height": 10, "radius": 5}),
        ("zcyl", {"height": 10, "radius": 5}),
    ],
)
def test_center_places_the_same_on_both_backends(shape: str, kwargs: dict[str, object]) -> None:
    """`center=` is `anchor=` wearing a boolean, and it means the same thing on either backend.

    Eleven of the 176 gaps were this one option. It is not geometry: True is CENTER and False is
    whatever this shape sits on -- BOTTOM for the cylinders, BOTTOM_FRONT_LEFT for the boxes --
    and `pybosl2.groups.resolve_center_anchor` is the single place that says so.
    """
    from pybosl2 import solid as facade
    from pybosl2 import use_backend

    for centred in (True, False):
        placed = {}
        for backend in ("csg", "sdf"):
            with use_backend(backend):
                box = getattr(facade, shape)(**kwargs, center=centred).bounds()
                placed[backend] = [round(v, 1) for v in box.center]
        assert placed["csg"] == pytest.approx(placed["sdf"], abs=0.1), f"{shape} center={centred}: {placed}"


@pytest.mark.parametrize("shape", ["cyl", "cylinder", "zcyl", "xcyl", "ycyl"])
@pytest.mark.parametrize("shift", [[3, 0], [0, 3], [2, -1], [-4, 2]])
def test_an_oblique_cylinder_leans_the_same_way_on_both_backends(shape: str, shift: list[float]) -> None:
    """SPEC PAR-5. Two defects lived here, and a symmetric test case would have hidden both.

    `shift` is the offset of the far end's centre *relative to the near one*, and the shear is
    taken about the mid-plane -- the CSG backend's shear matrix is `x' = x + shift_x * z / length`
    on a cylinder spanning `z = -h/2 .. h/2`. The SDF backend measured its interpolation from the
    bottom face instead, so it built the same lean half a shift away from where CSG built it, and
    then reported a box widened by the whole shift at *both* ends when each end carries its own
    radius: a 13-wide box for a solid 10 wide.

    Every case here is asymmetric on purpose. `_AXIS_LEAN` carries `shift` through the rotation
    that turns a `cyl` into an `xcyl`, and its first version had every sign inverted -- which
    `shift=[3, 3]` on a symmetric cone would have passed.
    """
    from pybosl2 import solid as facade
    from pybosl2 import use_backend

    boxes = {}
    for backend in ("csg", "sdf"):
        with use_backend(backend):
            box = getattr(facade, shape)(height=10, radius1=5, radius2=2, shift=shift).bounds()
            boxes[backend] = [round(v, 1) for v in (*box.size, *box.center)]
    assert boxes["csg"] == pytest.approx(boxes["sdf"], abs=0.15), f"{shape} shift={shift}: {boxes}"


#: Options the aliased shape has and the alias is *right* not to: the CSG backend does not put
#: them on the alias either, so carrying them here would be a reverse asymmetry rather than
#: parity. `cube` is `cuboid` with one size (so no `size1`/`size2`, and no two-corner `p1`/`p2`
#: form -- BOSL2 puts that on `cuboid` alone), and `center` is resolved before the delegation.
_NOT_ON_THE_ALIAS = frozenset({"center", "size1", "size2", "p1", "p2"})


def test_an_alias_offers_everything_the_shape_it_aliases_does() -> None:
    """`cube` is `cuboid`; `cylinder` and `zcyl` are `cyl`. An alias that drops options is a gap.

    This is how 14 of the 176 arose: each SDF alias had grown its own field rather than calling
    the thing it aliases, so `cylinder(rounding=1)` came back "the sdf backend cannot do this"
    while `cyl(rounding=1)` built it. The refusal was false, which is the half of PAR-4 that has
    no budget.
    """
    import inspect

    from pybosl2.sdf import shapes3d

    for alias, aliased in (("cube", "cuboid"), ("cylinder", "cyl"), ("zcyl", "cyl")):
        offered = set(inspect.signature(getattr(shapes3d, alias)).parameters)
        available = set(inspect.signature(getattr(shapes3d, aliased)).parameters)
        missing = available - offered - _NOT_ON_THE_ALIAS
        assert not missing, f"sdf.{alias} drops what sdf.{aliased} builds: {sorted(missing)}"


def test_the_oblique_shear_is_taken_about_the_mid_plane() -> None:
    """The half of the `shift` defect a bounds comparison cannot see (SPEC PAR-5).

    An SDF shape's `bounds()` is the box it *declares*, not a measurement of its field, so a shear
    applied from the wrong plane moves the geometry and leaves the reported box untouched --
    `test_an_oblique_cylinder_leans_the_same_way_on_both_backends` passes with this defect put
    back. This one asks the field where the material is.

    `shift` is the far end's offset relative to the near one, and CSG takes the shear about the
    mid-plane: the section centre at height *z* is `shift * z / length`, so for a 10-tall cone
    with `shift=[6, 0]` the bottom disc sits at x=-3 (radius 5, spanning -8..2) and the top at
    x=+3 (radius 2, spanning 1..5). Measuring the interpolation from the bottom face instead
    leaves the bottom at x=0 and puts the top at x=+6 -- the same lean, three units across from
    where the CSG backend builds it.
    """
    from pybosl2.sdf import shapes3d as sdf

    field = sdf.cyl(height=10, radius1=5, radius2=2, shift=[6, 0]).mesh()
    # Bottom disc: centred x=-3, radius 5. Sharpest discriminator -- the two conventions put its
    # centre three units apart, and its radius is large enough that both probes land inside one
    # of them and outside the other.
    assert float(field.sample(-7.0, 0.0, -4.9)) < 0, "the bottom disc has not slid to -shift/2"
    assert float(field.sample(4.0, 0.0, -4.9)) > 0, "the bottom disc is still centred on the axis"
    # Top disc: centred x=+3, radius 2.
    assert float(field.sample(3.0, 0.0, 4.9)) < 0, "the top disc is not at +shift/2"
    assert float(field.sample(6.0, 0.0, 4.9)) > 0, "the top disc has slid the whole shift"


def test_the_design_note_states_the_measured_gap() -> None:
    """`docs/design/sdf-csg-compatibility.md` names a number, so something has to keep it true.

    That file's own preamble records having drifted into fiction twice, and it warns the reader
    off trusting it. A figure written into it is a claim (SPEC B2-1), and this is the thing that
    makes this one true: the same pattern `test_the_measured_coverage_matches_what_the_spec_claims`
    uses for §12.2's parts count.
    """
    import pathlib

    note = (pathlib.Path(__file__).resolve().parent.parent / "docs" / "design" / "sdf-csg-compatibility.md").read_text()
    total = sum(len(options) for options in GAPS.values())
    assert f"{total} options one backend takes and the other does not" in note, (
        f"the design note does not state the measured figure, which is {total} options across {len(GAPS)} shapes"
    )


# --------------------------------------------------------------------------------------------
# The same measure, in the plane (T158).
#
# Everything above reads `pybosl2.solid`, and did from T39 to T157 -- `_facade_shapes()` walks
# `solid.__all__` and `_options()` asks `backend.constructor()`, which looks only in
# `pybosl2.shapes3d`. The nine shapes of `pybosl2.flat` were never compared, by this instrument or
# by either of the other two, which is how `flat.square(rounding=)` came to be honoured on one
# backend and silently dropped on the other (T158). `backend.constructor_2d()` is the lookup that
# was missing; the categories below are what the comparison needs to be honest rather than noisy.
#
# First measurement, before any of T158's fixes: **26 forward, 2 reverse**. Of the 26, fifteen were
# `anchor`/`spin`, which in two dimensions the façade applies itself, and two were spellings. The
# real residue was nine, and six of them were silent drops.
# --------------------------------------------------------------------------------------------

#: Applied by the façade, not by either 2-D primitive: `pybosl2.flat._placed_2d` anchors and spins
#: the field shape with `reanchor`/`rotate` (SPEC C-10), and only `rect2d`/`square2d` take an
#: `anchor` of their own. This is the opposite choice from the 3-D one, where T40 put `spin` and
#: `orient` on all 38 SDF constructors -- a difference worth knowing about, and the reason it is
#: *recorded* rather than waived is that `tests/test_a_declared_option_does_something.py` proves
#: the façade honours both on both backends for all nine shapes. An exemption nothing checks is
#: how the 3-D blind spot lasted nine tasks.
FACADE_PLACED = frozenset({"anchor", "spin"})

#: Options the façade reduces to something the backend already builds, per shape, so the backend
#: never needs the parameter. `circle(points=)`/`circle(corner=)` are solved to a centre and a
#: radius by `pybosl2._helpers.circle_fit_2d` and handed over as a translated `circle2d`;
#: `square(center=)` is an anchor spelled as a boolean, which is what T40 found it to be in 3-D.
#: Each entry is honoured end to end -- the behavioural scan builds all four and checks them
#: against the CSG outline -- which is what separates this list from honest debt.
FACADE_BUILT: dict[str, frozenset[str]] = {
    "circle": frozenset({"points", "corner"}),
    "square": frozenset({"center"}),
}

#: Where the approximating polygon's vertices go, which B-9 carves out for a backend with no
#: facets. `uniform` joins the 3-D list because it is `realign`'s and `circumscribe`'s kind of
#: control: it asks for equal-length edges, and a field has no edges. Implemented on the CSG side
#: by T158 (`pybosl2._helpers.ellipse_uniform_points`), having been declared and ignored there.
TESSELLATION_2D = TESSELLATION | {"uniform"}

#: How many options the SDF 2-D constructors lack, per shape. **Empty, and it got there by
#: measurement.** The last two were both `atype`, and both were held by the same thing: the two
#: backends did not anchor a flat shape to the same place, so neither anchor type could be
#: offered. `rect(atype=PERIM)` was refused by name on the field for want of an outline to measure
#: and `star(atype=)` sat behind an anchoring disagreement of up to 11.18mm (T157, T158). T159
#: measured where a 2-D anchor actually lands, found the field answering every one off its
#: bounding box -- off the shape entirely for six of the nine constructors -- and gave both
#: backends BOSL2's own 2-D anchor geometries, after which both options are just options.
#: `tests/test_the_anchor_lands_on_the_shape.py` holds the measurement. Only shrinks.
OPTION_GAPS_2D: dict[str, int] = {}


def _facade_shapes_2d() -> list[str]:
    """Every 2-D shape the flat façade offers."""
    import pybosl2.flat as facade

    return sorted(n for n in facade.__all__ if n[0].islower() and callable(getattr(facade, n, None)))


def _options_2d(backend: object, shape: str) -> set[str] | None:
    """Return the options a backend's 2-D constructor for *shape* declares, or None if it has none."""
    try:
        constructor = backend.constructor_2d(shape)  # type: ignore[attr-defined]
    except Exception:
        return None
    declared = set(inspect.signature(constructor).parameters) - TESSELLATION_2D - {"self"}
    return declared - FACADE_PLACED - FACADE_BUILT.get(shape, frozenset())


def _translations_2d() -> dict[str, str]:
    """The CSG-to-SDF name map that applies in the plane: the 3-D table plus the two 2-D ones."""
    return {**SdfBackend._OWN_NAMES, **SdfBackend._OWN_NAMES_2D}


def _gaps_2d() -> dict[str, list[str]]:
    """Return, per 2-D shape, the options CSG takes that SDF has no spelling for."""
    csg, sdf = CsgBackend(), SdfBackend()
    own = _translations_2d()
    out: dict[str, list[str]] = {}
    for shape in _facade_shapes_2d():
        c, s = _options_2d(csg, shape), _options_2d(sdf, shape)
        if c is None or s is None:
            continue
        missing = sorted(name for name in c - s if own.get(name, name) not in s)
        if missing:
            out[shape] = missing
    return out


def _reverse_gaps_2d() -> dict[str, list[str]]:
    """Return, per 2-D shape, the options SDF takes that CSG has no spelling for.

    Asked without inverting the translation table, because in the plane it does not invert:
    `sides` and `tips` both mean `num_sides`. Per shape only one of them is in play, so the
    question "does some CSG name this backend takes map to it" is both answerable and exact,
    where a global inverse would have to pick one spelling and call the other a gap.
    """
    csg, sdf = CsgBackend(), SdfBackend()
    own = _translations_2d()
    out: dict[str, list[str]] = {}
    for shape in _facade_shapes_2d():
        c, s = _options_2d(csg, shape), _options_2d(sdf, shape)
        if c is None or s is None:
            continue
        missing = sorted(name for name in s - c if not any(own.get(x, x) == name for x in c))
        if missing:
            out[shape] = missing
    return out


GAPS_2D = _gaps_2d()
REVERSE_GAPS_2D = _reverse_gaps_2d()


def test_both_backends_were_actually_compared_in_the_plane() -> None:
    """A floor, for the same reason the 3-D scan has one: an empty comparison proves nothing."""
    csg, sdf = CsgBackend(), SdfBackend()
    shared = [s for s in _facade_shapes_2d() if _options_2d(csg, s) and _options_2d(sdf, s)]
    assert len(shared) == 9, f"{len(shared)} of the flat façade's shapes are built by both backends, not 9"
    # And the two tables the comparison leans on have to be non-trivial, or the scan is measuring
    # its own exemptions rather than the backends.
    assert SdfBackend._OWN_NAMES_2D, "the 2-D translation table is empty"
    assert set(FACADE_BUILT) <= set(_facade_shapes_2d())


def test_no_flat_shape_has_an_option_gap_at_all() -> None:
    """SPEC PAR-4 in the plane, stated directly now that the 2-D measure is zero.

    The per-shape ratchet below parametrizes over the shapes carrying debt, so with none left it
    has only its `or ["(none)"]` fallback to run -- which keeps it audible but cannot state the
    rule. This states it. `test_both_backends_were_actually_compared_in_the_plane` is the floor
    that says nine shapes were looked at; this says what was found.
    """
    live = {shape: sorted(options) for shape, options in GAPS_2D.items() if options}
    assert not live, f"2-D options one backend takes and the other does not: {live}"


@pytest.mark.parametrize("shape", sorted(set(GAPS_2D) | set(OPTION_GAPS_2D)) or ["(none)"])
def test_no_flat_shape_grows_its_option_gap(shape: str) -> None:
    """SPEC PAR-4 in the plane: the two backends' 2-D option sets converge, never diverge."""
    actual, budget = len(GAPS_2D.get(shape, [])), OPTION_GAPS_2D.get(shape, 0)
    if actual > budget:
        pytest.fail(
            f"{shape}: the SDF 2-D constructor lacks {actual} of the CSG options, budget {budget}. "
            f"New: {sorted(GAPS_2D[shape])[:5]}. Implement it on both backends, add the spelling "
            f"to SdfBackend._OWN_NAMES_2D if it is the same option by another name, or -- if the "
            f"façade reduces it to something the backend already has -- record it in FACADE_BUILT "
            f"*and* give it a case in test_a_declared_option_does_something.py (SPEC PAR-4)."
        )
    if actual < budget:
        pytest.fail(f"{shape} is down to {actual} from {budget}; lower its entry in OPTION_GAPS_2D.")


def test_neither_backend_is_ahead_of_the_other_in_the_plane() -> None:
    """Parity is mutual here too: an option one 2-D backend takes, the other takes or translates."""
    assert not REVERSE_GAPS_2D, (
        "the sdf backend's 2-D constructors declare options the csg ones have no spelling for: "
        + "; ".join(f"{shape}({', '.join(options)})" for shape, options in sorted(REVERSE_GAPS_2D.items()))
        + ". Build them on csg too, or add the spelling to SdfBackend._OWN_NAMES_2D (SPEC PAR-4)."
    )


def test_the_2d_budget_names_no_shape_that_is_gone() -> None:
    """A row for a shape the façade no longer offers makes the debt look larger than it is."""
    shapes = set(_facade_shapes_2d())
    gone = set(OPTION_GAPS_2D) - shapes
    assert not gone, f"OPTION_GAPS_2D names shapes the flat façade no longer offers: {sorted(gone)}"


def test_effective_defaults_answers_in_both_dimensions() -> None:
    """SPEC B-3's report is readable for a 2-D shape, which it was not before T158.

    `effective_defaults` read `solid`'s globals and the 3-D constructor lookup, so every 2-D name
    came back as `the sdf backend has no shape constructor 'rect'` -- the one tool that says what
    an omitted argument resolves to could not be pointed at the flat façade at all.
    """
    from pybosl2.solid import effective_defaults

    assert effective_defaults("cuboid")["size"] == (1, 1, 1)
    for shape in _facade_shapes_2d():
        reported = effective_defaults(shape)
        assert reported, f"{shape} reports no defaults at all"
        assert "res" not in reported, "the ambient knobs are not defaults a bare call resolves to"
    assert effective_defaults("rect")["rounding"] == 0
    assert effective_defaults("star")["tips"] == 5
    # No name is used in both dimensions, which is what makes one function able to answer for
    # either without being told which.
    import pybosl2.flat as flat
    import pybosl2.solid as solid

    assert not set(flat.__all__) & set(solid.__all__)
