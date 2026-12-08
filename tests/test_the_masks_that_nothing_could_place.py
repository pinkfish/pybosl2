# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Every BOSL2 mask can be placed where you say; until T165 none of this port's could.

`masks.scad` declares twenty mask constructors and every one of them ends in
``attachable(anchor, spin, ...)`` -- the twelve three-dimensional ones with ``orient`` too. This
port has nine mask constructors: eight of that family, and `fillet`, which upstream keeps in
`shapes3d.scad` and forwards to `rounding_edge_mask`. Not one took any of the three, so the only
way to place a cutter was to transform it afterwards -- and BOSL2's own documented spelling,
``rounding_edge_mask(l=100, r=25, anchor=BOTTOM)``, had no translation here at all.
`docs/_argcovgen.py` is what found that: the gap is identical on every member of the family,
which is exactly the shape a file-level coverage table cannot show, because `masks.scad` has been
ported for releases (SPEC B2-1, S-26, C-10).

What is checked here, and why each is not the next one:

| Test | Why it is not one of the others |
|---|---|
| `test_the_anchor_lands_where_bosl2_puts_it` | the 27-entry `override` table, read off the
  upstream source a second time |
| `test_the_diagonal_anchor_is_the_arcs_own_point` | the one entry derivable from the geometry, with no table at all |
| `test_every_mask_constructor_can_be_placed` | the family-wide statement, which is the test
  that would have failed before T165 |
| `test_an_anchor_moves_the_cutter` | that the argument *does* something, which a signature scan cannot see (PLAN X-8) |
| `test_the_centre_anchor_moves_nothing` | that giving none is what every existing caller already got |
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np
import pytest

from pybosl2 import use_backend
from pybosl2._edges_lang import Anchor
from pybosl2.masking import Mask2D, chamfer_edge_mask, rounding_edge_mask
from pybosl2.shapes3d import fillet

if TYPE_CHECKING:
    from pybosl2.points import Point

#: A concrete cutter to measure: a taper, so an anchor that reads the wrong radius is visible.
LENGTH, R1, R2 = 50.0, 10.0, 25.0

#: Upstream's ``override`` table for `rounding_edge_mask`, evaluated at ``ang == 90``, transcribed
#: from `masks.scad` independently of `_rounding_edge_anchor`: ``tan(ang/2)`` is 1, ``left_dir``
#: is ``BACK``, and ``cutfact`` is ``1/sin(45) - 1``. Two transcriptions of one table is the point
#: -- a single one checked against itself would pass however wrong it was.
_CUT = (1 / math.sin(math.radians(45)) - 1) / math.sqrt(2)
OVERRIDES: list[tuple[str, Anchor | Point, tuple[float, float, float]]] = [
    ("CENTER", Anchor.CENTER, (0.0, 0.0, 0.0)),
    ("TOP", Anchor.TOP, (0.0, 0.0, LENGTH / 2)),
    ("BOT", Anchor.BOTTOM, (0.0, 0.0, -LENGTH / 2)),
    ("FWD", Anchor.FRONT, ((R1 + R2) / 4, 0.0, 0.0)),
    ("FWD+BOT", Anchor.FRONT + Anchor.BOTTOM, (R1 / 2, 0.0, -LENGTH / 2)),
    ("FWD+TOP", Anchor.FRONT + Anchor.TOP, (R2 / 2, 0.0, LENGTH / 2)),
    ("LEFT", Anchor.LEFT, (0.0, (R1 + R2) / 4, 0.0)),
    ("LEFT+BOT", Anchor.LEFT + Anchor.BOTTOM, (0.0, R1 / 2, -LENGTH / 2)),
    ("LEFT+TOP", Anchor.LEFT + Anchor.TOP, (0.0, R2 / 2, LENGTH / 2)),
    ("LEFT+FWD", Anchor.LEFT + Anchor.FRONT, (0.0, 0.0, 0.0)),
    ("LEFT+FWD+TOP", Anchor.LEFT + Anchor.FRONT + Anchor.TOP, (0.0, 0.0, LENGTH / 2)),
    ("LEFT+FWD+BOT", Anchor.LEFT + Anchor.FRONT + Anchor.BOTTOM, (0.0, 0.0, -LENGTH / 2)),
    ("RIGHT", Anchor.RIGHT, ((R1 + R2) / 2, 0.0, 0.0)),
    ("RIGHT+TOP", Anchor.RIGHT + Anchor.TOP, (R2, 0.0, LENGTH / 2)),
    ("RIGHT+BOT", Anchor.RIGHT + Anchor.BOTTOM, (R1, 0.0, -LENGTH / 2)),
    ("RIGHT+FWD", Anchor.RIGHT + Anchor.FRONT, ((R1 + R2) / 2, 0.0, 0.0)),
    ("RIGHT+TOP+FWD", Anchor.RIGHT + Anchor.TOP + Anchor.FRONT, (R2, 0.0, LENGTH / 2)),
    ("RIGHT+BOT+FWD", Anchor.RIGHT + Anchor.BOTTOM + Anchor.FRONT, (R1, 0.0, -LENGTH / 2)),
    ("BACK", Anchor.BACK, (0.0, (R1 + R2) / 2, 0.0)),
    ("BACK+BOT", Anchor.BACK + Anchor.BOTTOM, (0.0, R1, -LENGTH / 2)),
    ("BACK+TOP", Anchor.BACK + Anchor.TOP, (0.0, R2, LENGTH / 2)),
    ("BACK+LEFT", Anchor.BACK + Anchor.LEFT, (0.0, (R1 + R2) / 2, 0.0)),
    ("BACK+BOT+LEFT", Anchor.BACK + Anchor.BOTTOM + Anchor.LEFT, (0.0, R1, -LENGTH / 2)),
    ("BACK+TOP+LEFT", Anchor.BACK + Anchor.TOP + Anchor.LEFT, (0.0, R2, LENGTH / 2)),
    ("BACK+RIGHT", Anchor.BACK + Anchor.RIGHT, (_CUT * (R1 + R2) / 2, _CUT * (R1 + R2) / 2, 0.0)),
    ("BACK+RIGHT+TOP", Anchor.BACK + Anchor.RIGHT + Anchor.TOP, (_CUT * R2, _CUT * R2, LENGTH / 2)),
    ("BACK+RIGHT+BOT", Anchor.BACK + Anchor.RIGHT + Anchor.BOTTOM, (_CUT * R1, _CUT * R1, -LENGTH / 2)),
]


def _centre(shape: object) -> list[float]:
    """Return the centre of *shape*'s bounding box, as a plain list."""
    return [float(v) for v in shape.bounds().center]  # type: ignore[attr-defined]


def _moved(anchor: object, **kwargs: object) -> list[float]:
    """Return how far anchoring the tapered cutter at *anchor* moved it."""
    here = _centre(rounding_edge_mask(length=LENGTH, radius1=R1, radius2=R2, anchor=anchor, **kwargs))  # type: ignore[arg-type]
    there = _centre(rounding_edge_mask(length=LENGTH, radius1=R1, radius2=R2))
    return [here[i] - there[i] for i in range(3)]


# ── the 3-D edge cutters ────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("name", "anchor", "want"), OVERRIDES, ids=[row[0] for row in OVERRIDES])
def test_the_anchor_lands_where_bosl2_puts_it(
    name: str, anchor: Anchor | Point, want: tuple[float, float, float]
) -> None:
    """Anchoring translates the cutter by minus the point upstream's `override` table names."""
    assert _moved(anchor) == pytest.approx([-want[0], -want[1], -want[2]], abs=1e-6), name


def test_the_diagonal_anchor_is_the_arcs_own_point() -> None:
    """The one entry that needs no table: `BACK+RIGHT` is where the arc comes closest to the edge.

    The rounding arc of a straight cutter is centred at ``(r, r)`` with radius ``r``, so the point
    of it nearest the sharp edge on the Z axis sits at ``r * (1 - 1/sqrt(2))`` on both axes.
    Upstream reaches the same number through ``cutfact = 1/sin(ang/2) - 1``, which at 90 degrees
    is ``sqrt(2) - 1`` before the projection onto the bisector -- so if the transcription above
    were wrong in both places, this still says so.
    """
    radius = 12.0
    straight = _centre(rounding_edge_mask(length=LENGTH, radius=radius))
    placed = _centre(rounding_edge_mask(length=LENGTH, radius=radius, anchor=Anchor.BACK + Anchor.RIGHT))
    nearest = radius * (1 - 1 / math.sqrt(2))
    assert [placed[i] - straight[i] for i in range(2)] == pytest.approx([-nearest, -nearest], abs=1e-6)


def test_bosl2s_own_documented_example_lands_on_the_cube_it_cuts() -> None:
    """``difference(){ cube(100); rounding_edge_mask(l=100, r=25, anchor=BOTTOM); }``.

    `cube(100)` with no `center` runs 0..100 on every axis, so the mask has to run 0..100 on Z and
    keep its sharp edge on the Z axis. That is the whole reason the argument exists, and before
    T165 this call raised a `TypeError` about an unexpected keyword.
    """
    box = rounding_edge_mask(length=100, radius=25, anchor=Anchor.BOTTOM).bounds()
    assert (box.min_z, box.max_z) == pytest.approx((0.0, 100.0), abs=1e-6)
    # The excess carries the flat sides a little past the faces; the corner is still on the axis.
    assert (box.min_x, box.min_y) == pytest.approx((-0.1, -0.1), abs=1e-6)
    assert (box.max_x, box.max_y) == pytest.approx((25.0, 25.0), abs=0.01)


def test_the_chamfer_cutter_anchors_on_the_box_upstream_declares() -> None:
    """`chamfer_edge_mask` is the plain case: upstream gives it a real size and no overrides.

    ``size=[chamfer*2, chamfer*2, l]`` -- the diamond's reach along each axis, and `l` rather than
    `l + excess`, so changing the excess does not move the anchor.
    """
    chamfer, length = 4.0, 20.0
    for excess in (0.1, 2.0):
        placed = chamfer_edge_mask(length=length, chamfer=chamfer, excess=excess, anchor=Anchor.BOTTOM)
        plain = chamfer_edge_mask(length=length, chamfer=chamfer, excess=excess)
        moved = [_centre(placed)[i] - _centre(plain)[i] for i in range(3)]
        assert moved == pytest.approx([0.0, 0.0, length / 2], abs=1e-6)
    right = chamfer_edge_mask(length=length, chamfer=chamfer, anchor=Anchor.RIGHT).bounds()
    assert (right.min_x, right.max_x) == pytest.approx((-2 * chamfer, 0.0), abs=1e-6)


def test_the_spin_turns_about_the_anchor_and_not_about_the_corner() -> None:
    """`attachable` translates first and spins second, so the order is visible and checkable.

    Spinning a cutter already pushed 25 mm off the axis sweeps it round a 25 mm circle; spinning
    it first and pushing afterwards leaves it 25 mm out along the *new* direction. The two land in
    different places, which is why this is a test and not a comment.
    """
    spun = _centre(rounding_edge_mask(length=LENGTH, radius=R2, anchor=Anchor.RIGHT, spin=90))
    plain = _centre(rounding_edge_mask(length=LENGTH, radius=R2))
    # Anchor first: `RIGHT` is `[r, 0, 0]` on a straight cutter, so the body slides to -r on X.
    anchored = [plain[0] - R2, plain[1], plain[2]]
    # Then 90 degrees about Z, which sends (x, y) to (-y, x).
    assert spun == pytest.approx([-anchored[1], anchored[0], anchored[2]], abs=1e-6)
    # The other order -- spin the cutter where it stands, then slide it -- lands somewhere else.
    other_way = [-plain[1] - R2, plain[0], plain[2]]
    assert spun != pytest.approx(other_way, abs=0.01)


def test_the_orient_sends_the_cutters_axis_where_it_is_pointed() -> None:
    """A mask aimed at a horizontal edge is `orient=`, not a `rotate` the caller has to compose."""
    box = rounding_edge_mask(length=LENGTH, radius=R2, orient=Anchor.RIGHT).bounds()
    assert box.size[0] == pytest.approx(LENGTH, abs=0.01)
    assert box.size[2] == pytest.approx(R2 + 0.1, abs=0.01)


def test_fillet_forwards_all_three() -> None:
    """`fillet` is `rounding_edge_mask` plus an angle check, so placing one places the other.

    It was the gap the scan named by itself: `shapes3d.scad:fillet` carried nine unreachable
    arguments and three of them were these.
    """
    # The excess is passed through rather than left to the two defaults, which differ: `fillet`
    # defaults to 0.01 and `rounding_edge_mask` to 0.1, as upstream's own two spellings of this
    # mask do. Not this task's to settle, but it would make the two cutters 0.09 mm different.
    for anchor in (Anchor.BOTTOM, Anchor.RIGHT, Anchor.BACK + Anchor.RIGHT):
        theirs = _centre(fillet(length=LENGTH, radius=R2, excess=0.1, anchor=anchor))
        ours = _centre(rounding_edge_mask(length=LENGTH, radius=R2, excess=0.1, anchor=anchor))
        assert theirs == pytest.approx(ours, abs=1e-9)
    spun = _centre(fillet(length=LENGTH, radius=R2, excess=0.1, spin=37, orient=Anchor.LEFT))
    mask = _centre(rounding_edge_mask(length=LENGTH, radius=R2, excess=0.1, spin=37, orient=Anchor.LEFT))
    assert spun == pytest.approx(mask, abs=1e-9)


# ── the 2-D profiles ────────────────────────────────────────────────────────────────────────────

PROFILES = {
    "roundover": lambda **kw: Mask2D.roundover(4, **kw),
    "chamfer": lambda **kw: Mask2D.chamfer(4, **kw),
    "cove": lambda **kw: Mask2D.cove(4, **kw),
    "tear": lambda **kw: Mask2D.tear(4, **kw),
    "step": lambda **kw: Mask2D.step(4, **kw),
    "groove": lambda **kw: Mask2D.groove(4, **kw),
}


@pytest.mark.parametrize("name", sorted(PROFILES))
def test_a_profiles_anchor_lands_on_its_own_outline(name: str) -> None:
    """Upstream passes ``two_d=true, path=path``, which is extent anchoring on the outline.

    So the anchored point is the outline's extreme in that direction -- not a bounding-box corner,
    which for these L-shaped profiles is a point no part of the mask reaches. Measured as the
    reach of the placed profile: anchoring at LEFT puts the leftmost point of the outline at
    ``x == 0``, so nothing is left of the origin.
    """
    placed = PROFILES[name](anchor=Anchor.LEFT)
    assert placed.bounds().min_x == pytest.approx(0.0, abs=1e-9)
    assert PROFILES[name](anchor=Anchor.BACK).bounds().max_y == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize("name", sorted(PROFILES))
def test_a_profile_spins_about_the_origin_after_it_is_anchored(name: str) -> None:
    """180 degrees of spin is a point reflection, so every coordinate changes sign."""
    plain = np.asarray(PROFILES[name]().to_list, dtype=float)
    spun = np.asarray(PROFILES[name](spin=180).to_list, dtype=float)
    np.testing.assert_allclose(spun, -plain, atol=1e-9)


@pytest.mark.parametrize("name", sorted(PROFILES))
def test_the_centre_anchor_moves_nothing(name: str) -> None:
    """Giving no anchor must build exactly what it built before T165.

    BOSL2's `attachable` resolves ``anchor=CENTER`` to the geometry's own centre point, which for
    a path geometry is the origin -- so the default is a no-op upstream too, and every caller that
    passes a mask to `edge_profile` or builds one by hand is unaffected. This is the regression
    the whole task turns on: the profiles are not centred, they sit in the corner they cut.
    """
    centred = np.asarray(PROFILES[name](anchor=Anchor.CENTER).to_list, dtype=float)
    np.testing.assert_allclose(centred, np.asarray(PROFILES[name]().to_list, dtype=float), atol=1e-12)


def test_the_centre_anchor_moves_no_3d_cutter_either() -> None:
    """The same guarantee for the two edge cutters, whose consumers are `cubetruss` and friends."""
    assert _moved(Anchor.CENTER) == pytest.approx([0.0, 0.0, 0.0], abs=1e-12)
    plain = chamfer_edge_mask(length=20, chamfer=3)
    assert _centre(chamfer_edge_mask(length=20, chamfer=3, anchor=Anchor.CENTER)) == pytest.approx(
        _centre(plain), abs=1e-12
    )


# ── the family-wide statements ──────────────────────────────────────────────────────────────────


#: The port's mask constructors, and which of the three upstream declares for each: the 2-D
#: profiles are `attachable(..., two_d=true)`, which has no `orient` to give.
PLACEABLE: dict[str, tuple[object, tuple[str, ...]]] = {
    "rounding_edge_mask": (rounding_edge_mask, ("anchor", "spin", "orient")),
    "chamfer_edge_mask": (chamfer_edge_mask, ("anchor", "spin", "orient")),
    "fillet": (fillet, ("anchor", "spin", "orient")),
    **{f"Mask2D.{n}": (getattr(Mask2D, n), ("anchor", "spin")) for n in PROFILES},
}


@pytest.mark.parametrize("name", sorted(PLACEABLE))
def test_every_mask_constructor_can_be_placed(name: str) -> None:
    """The statement the task is about: a mask is a shape, and a shape is placed where you say.

    This is the test that would have failed before T165 -- for all nine of them.
    """
    import inspect

    func, expected = PLACEABLE[name]
    params = inspect.signature(func).parameters  # type: ignore[arg-type]
    missing = [arg for arg in expected if arg not in params]
    assert not missing, f"{name} still cannot be given {missing}; every BOSL2 mask takes them"
    for arg in expected:
        assert params[arg].kind is inspect.Parameter.KEYWORD_ONLY, (
            f"{name}({arg}=) must be keyword-only: it is placement, not a dimension (PLAN O-2)"
        )


#: Every box anchor but the two that are genuinely this cutter's own origin: `CENTER`, and the
#: sharp edge `LEFT+FRONT` that the cutter is aimed at, which is already on the Z axis.
_NO_OP = ("CENTER", "LEFT+FWD")

_MOVERS = [row for row in OVERRIDES if row[0] not in _NO_OP]


@pytest.mark.parametrize(("name", "anchor", "want"), _MOVERS, ids=[row[0] for row in _MOVERS])
def test_an_anchor_moves_the_cutter(name: str, anchor: Anchor | Point, want: tuple[float, float, float]) -> None:
    """A declared option that changes nothing is the defect PLAN X-8 and T155 are both about."""
    _ = want
    assert any(abs(v) > 1e-9 for v in _moved(anchor)), f"anchor={name} left the cutter where it was"


def test_the_two_backends_place_a_mask_identically() -> None:
    """The cutter is built through the facade, so anchoring must not depend on who built it.

    A straight cutter, because a tapered one needs `linear_extrude(scale=)` and refuses on a field
    backend under its own name (SPEC PAR-3).
    """
    with use_backend("csg"):
        on_csg = rounding_edge_mask(length=LENGTH, radius=R2, anchor=Anchor.BOTTOM).bounds()
    with use_backend("sdf"):
        on_sdf = rounding_edge_mask(length=LENGTH, radius=R2, anchor=Anchor.BOTTOM).bounds()
    assert (on_csg.min_z, on_csg.max_z) == pytest.approx((on_sdf.min_z, on_sdf.max_z), abs=0.05)
    assert (on_csg.min_x, on_csg.min_y) == pytest.approx((on_sdf.min_x, on_sdf.min_y), abs=0.05)


def test_the_scan_no_longer_reports_the_placement_arguments() -> None:
    """The measurement that opened the task, closed: `docs/_argcovgen.py` agrees it is done.

    Asserted against the scan rather than the signatures so that the page, the ratchet in
    `tests/test_the_arguments_upstream_has.py` and this file cannot disagree about what was fixed.
    """
    from docs._argcovgen import residue

    found = residue()
    for key in ("masks.scad:rounding_edge_mask", "masks.scad:chamfer_edge_mask", "shapes3d.scad:fillet"):
        assert not {"anchor", "spin", "orient"} & set(found.get(key, [])), key
    for key in ("masks.scad:mask2d_roundover", "masks.scad:mask2d_chamfer", "masks.scad:mask2d_cove"):
        assert not {"anchor", "spin"} & set(found.get(key, [])), key
