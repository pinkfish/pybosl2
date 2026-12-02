# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Text can be centred, and the alignment is an enum (T152, SPEC B2-1, B2-2, PAR-4).

`text3d("AB", size=10, anchor=CENTER)` left the letters **5.354mm above the origin** — measured —
and no argument would move them. That is BOSL2's behaviour and not a defect on its own: its
`atype` defaults to `"baseline"`, so a zero Y anchor means *sit on the baseline* rather than
*straddle the origin*. What was missing is BOSL2's own way to ask for the other thing:

| BOSL2 | here, before | here, now |
|---|---|---|
| `atype="ycenter"` | — | `atype=TextAnchorType.YCENTER` |
| `center=true` | — | `center=True` |

So this is a feature-parity gap (B2-1) that read like a centring bug, and the fix is the option
rather than a change of default: `text3d("AB", center=True)` now lands the ink centre at
**[-0.285, 0.001, 0.0]**, and every existing call keeps the placement it had.

**The alignment is an enum now** (B2-2: "enums replace magic strings"). `halign`/`valign` were
`str | None` in seven public signatures with their accepted spellings written out in prose, so a
misspelling aligned left in silence. They are `HAlign`/`VAlign`, and `TextAnchorType` is the third
— all `StrEnum`, so `halign="center"` still works and a typo is refused by name.

*The x residual of 0.285mm is not an error to fix.* `halign="center"` centres the **advance** box,
which is what a typesetter means by centred and what OpenSCAD and BOSL2 both do; the ink of "AB"
is not symmetric within its advances. Centring the ink instead would make a line of text shift
when its letters changed, which is worse.
"""

from __future__ import annotations

import pytest

from pybosl2 import Anchor, text, text3d, use_backend
from pybosl2.enums import HAlign, TextAnchorType, VAlign
from pybosl2.exceptions import Bosl2ValueError

#: What the letters of this string occupy at `size=10`, measured: the ink is nearly twice the
#: nominal `size` in x, which is why centring it by hand is not something a caller can guess at.
INK = (19.722, 10.764)

#: How close to the origin a centred ink box has to land. The y figure is exact to a micron; x
#: carries the advance-vs-ink asymmetry described in the module docstring.
CENTRED_Y = 1e-2
CENTRED_X = 0.5


def _centre(**kwargs: object) -> list[float]:
    return [float(v) for v in text3d("AB", size=10, height=3, **kwargs).bounds().center]  # type: ignore[arg-type]


def test_the_letters_are_nowhere_near_the_size_they_are_asked_for() -> None:
    """The measurement the whole thing rests on, pinned so the figures below mean something."""
    box = text3d("AB", size=10, height=3).bounds()
    assert (round(box.width, 3), round(box.length, 3)) == INK
    assert box.width > 1.9 * 10, "the ink is nearly twice `size`; that is what makes centring hard"


def test_a_y_centred_anchor_alone_still_sits_on_the_baseline() -> None:
    """BOSL2's default, kept deliberately: this is the behaviour every existing call has.

    The number is the one that made this look like a bug -- 5.354mm of offset on 10mm text -- and
    it is asserted here so that changing the default becomes a test failure rather than a surprise.
    """
    assert _centre(anchor=Anchor.CENTER)[1] == pytest.approx(5.354, abs=1e-3)
    assert _centre()[1] == pytest.approx(5.354, abs=1e-3), "the default anchor sits on the baseline too"


def test_center_true_centres_the_text() -> None:
    """The thing that was unaskable (SPEC B2-1), and the answer BOSL2 gives.

    `center=True` is BOSL2's `center=true`: the anchor becomes CENTER *and* `atype` becomes
    YCENTER, which is the pair that makes a y-centred anchor mean the middle of the em box.
    """
    centre = _centre(center=True)
    assert abs(centre[1]) < CENTRED_Y, f"centred text sits {centre[1]:+.3f}mm off in y"
    assert abs(centre[0]) < CENTRED_X, f"centred text sits {centre[0]:+.3f}mm off in x"
    assert centre[2] == pytest.approx(0.0, abs=1e-9), "a centred anchor centres the extrusion too"


def test_the_two_halves_of_center_can_be_asked_for_separately() -> None:
    """`center=True` is a shorthand, so the pair it stands for has to give the same answer.

    And `atype` on its own is the useful half: the default anchor ``(-1, 0, -1)`` is already
    y-centred *in its y component*, so `atype=YCENTER` centres the letters vertically while
    leaving them starting at the origin in x -- which is what a line of text wants. BOSL2 behaves
    the same way, because its own default `LEFT` is ``(-1, 0, 0)`` and so also has y = 0.
    """
    assert _centre(anchor=Anchor.CENTER, atype=TextAnchorType.YCENTER) == pytest.approx(_centre(center=True))
    alone = text3d("AB", size=10, height=3, atype=TextAnchorType.YCENTER).bounds()
    assert abs(alone.center[1]) < CENTRED_Y, f"atype alone left y at {alone.center[1]:+.3f}"
    assert alone.min_x == pytest.approx(0.181, abs=1e-3), "x stays where the default anchor puts it"
    assert alone.center[2] == pytest.approx(1.5, abs=1e-9), "and z stays on the bottom face"


def test_both_backends_centre_identically() -> None:
    """SPEC PAR-4: one rule, shared. The placement is `text_placement`, not two transcriptions."""
    with use_backend("csg"):
        csg = _centre(center=True)
    with use_backend("sdf"):
        sdf = _centre(center=True)
    assert csg == pytest.approx(sdf, abs=1e-9), f"csg {csg} against sdf {sdf}"


# -- the enums ----------------------------------------------------------------------------------


def test_the_alignments_are_enums_whose_values_are_what_the_engine_wants() -> None:
    """SPEC B2-2. The values have to be OpenSCAD's own spellings, since they are passed straight on."""
    assert [m.value for m in HAlign] == ["left", "center", "right"]
    assert [m.value for m in VAlign] == ["top", "center", "baseline", "bottom"]
    assert [m.value for m in TextAnchorType] == ["baseline", "ycenter"]
    assert HAlign.CENTER == "center", "a StrEnum, so a plain string still works at the call site"


def test_a_string_still_works_everywhere_an_enum_does() -> None:
    """Widening, not narrowing: `StrEnum` is what keeps every existing call valid (T115's lesson)."""
    assert _centre(anchor=Anchor.CENTER, atype="ycenter") == pytest.approx(_centre(center=True))
    assert _centre(halign="center", valign="center") == pytest.approx(
        _centre(halign=HAlign.CENTER, valign=VAlign.CENTER)
    )


@pytest.mark.parametrize(
    ("argument", "value", "expected"),
    [
        ("halign", "centre", r"halign='centre' is not a horizontal alignment"),
        ("valign", "middle", r"valign='middle' is not a vertical alignment"),
        ("atype", "centred", r"atype='centred' is not a text anchor type"),
        ("halign", "LEFTISH", r"not a horizontal alignment"),
    ],
)
def test_a_misspelled_alignment_is_refused_by_name(argument: str, value: str, expected: str) -> None:
    """SPEC E-4, and the reason the enums are worth having: these used to align left in silence."""
    with pytest.raises(Bosl2ValueError, match=expected):
        text3d("AB", **{argument: value})  # type: ignore[arg-type]


def test_the_case_of_a_spelling_does_not_matter() -> None:
    """`"CENTER"` is the same request as `"center"`, as `norm_atype` has always allowed for atype."""
    assert _centre(halign="CENTER", valign="Center") == pytest.approx(
        _centre(halign=HAlign.CENTER, valign=VAlign.CENTER)
    )


def test_the_two_dimensional_text_takes_them_too() -> None:
    """Seven signatures carried these as strings; the 2-D entries are four of them."""
    flat = text("AB", size=10, halign=HAlign.CENTER, valign=VAlign.CENTER).bounds()
    assert abs(flat.center[1]) < CENTRED_Y
    with use_backend("sdf"):
        field = text("AB", size=10, halign=HAlign.CENTER, valign=VAlign.CENTER).bounds()
    assert (round(field.width, 3), round(field.length, 3)) == (round(flat.width, 3), round(flat.length, 3))
