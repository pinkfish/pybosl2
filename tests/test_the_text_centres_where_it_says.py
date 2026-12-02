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

**Every figure in this file is a relationship, not a measurement.** "AB" at `size=10` inks
19.722 x 10.764 on the machine this was written on and 17.768 x 9.555 on CI -- same font *name*,
different font -- so the first draft of these tests failed on three literals. T146 recorded that
trap ("a test threshold can be a claim about a machine, not about geometry") and this file walked
into it anyway. What is asserted now is what no font can change: centred text has its ink centred,
baseline text sits entirely above the origin, and the two spellings of centred agree.

*The x residual of 0.285mm (locally) is not an error to fix.* `halign="center"` centres the **advance** box,
which is what a typesetter means by centred and what OpenSCAD and BOSL2 both do; the ink of "AB"
is not symmetric within its advances. Centring the ink instead would make a line of text shift
when its letters changed, which is worse.
"""

from __future__ import annotations

import pytest

from pybosl2 import Anchor, text, text3d, use_backend
from pybosl2.enums import HAlign, TextAnchorType, VAlign
from pybosl2.exceptions import Bosl2ValueError

#: How close to the origin a centred ink box has to land. The y figure is absolute because
#: centring in y is exact to a micron whatever the font; x is a FRACTION OF THE INK WIDTH, because
#: what sits there is the advance-vs-ink asymmetry of the particular letters in the particular
#: font -- 0.285mm of 19.722 here, and a different pair of numbers on any other machine.
CENTRED_Y = 1e-2
CENTRED_X_FRACTION = 0.05

#: What a side bearing may be, as a fraction of the ink width: the gap between the origin and the
#: first stem. Same reasoning -- it is the font's, not this library's -- and it is an *absolute*
#: bound because a bearing can be negative: measured across four fonts the ratio runs from
#: **-0.0008** (Courier, whose ink overhangs the origin) to +0.0096, so "the ink starts at or after
#: the origin" is not a fact about fonts in general.
BEARING_FRACTION = 0.05


def _centre(**kwargs: object) -> list[float]:
    return [float(v) for v in text3d("AB", size=10, height=3, **kwargs).bounds().center]  # type: ignore[arg-type]


def test_the_letters_are_nowhere_near_the_size_they_are_asked_for() -> None:
    """The fact the whole thing rests on: `size` is not the extent, so centring cannot be guessed.

    Asserted as a *relationship*, not a measurement. "AB" at `size=10` inks 19.722 x 10.764 on the
    machine this was written on and **17.768 x 9.555** on CI, because the two have different fonts
    behind the same name -- which is the trap T146 recorded and this file fell into anyway. What is
    true of any font is that two capitals are wider than one `size` and about as tall as one.
    """
    box = text3d("AB", size=10, height=3).bounds()
    assert box.width > 1.5 * 10, f"two capitals measure {box.width:.3f} at size=10"
    assert 0.6 * 10 < box.length < 1.4 * 10, f"the cap height measures {box.length:.3f} at size=10"
    assert box.height == pytest.approx(3.0), "the extrusion is the one dimension that is exact"


def test_a_y_centred_anchor_alone_still_sits_on_the_baseline() -> None:
    """BOSL2's default, kept deliberately: this is the behaviour every existing call has.

    *Sitting on the baseline* is what has to be asserted, and it is a relationship: the ink starts
    at the origin and therefore straddles half its own height. The offset that made this look like
    a bug is that half-height -- 5.354mm locally, 4.777mm on CI, both of them "the whole cap height
    above the origin" and neither of them a number this library chooses.
    """
    for kwargs in ({}, {"anchor": Anchor.CENTER}):
        box = text3d("AB", size=10, height=3, **kwargs).bounds()  # type: ignore[arg-type]
        assert abs(box.min_y) < BEARING_FRACTION * box.length, (
            f"the letters start at y={box.min_y:+.3f}, so they are not sitting on the baseline"
        )
        assert box.center[1] == pytest.approx(box.length / 2, rel=0.05), (
            "a baseline anchor leaves the ink entirely above the origin"
        )


def test_center_true_centres_the_text() -> None:
    """The thing that was unaskable (SPEC B2-1), and the answer BOSL2 gives.

    `center=True` is BOSL2's `center=true`: the anchor becomes CENTER *and* `atype` becomes
    YCENTER, which is the pair that makes a y-centred anchor mean the middle of the em box.
    """
    box = text3d("AB", size=10, height=3, center=True).bounds()
    assert abs(box.center[1]) < CENTRED_Y, f"centred text sits {box.center[1]:+.3f}mm off in y"
    assert abs(box.center[0]) < CENTRED_X_FRACTION * box.width, (
        f"centred text sits {box.center[0]:+.3f}mm off in x, more than the advance asymmetry explains"
    )
    assert box.center[2] == pytest.approx(0.0, abs=1e-9), "a centred anchor centres the extrusion too"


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
    assert abs(alone.min_x) < BEARING_FRACTION * alone.width, (
        f"x moved: the letters start at {alone.min_x:+.3f}, further from the origin than a bearing"
    )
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


@pytest.mark.parametrize("font", ["Liberation Sans", "Totally Not A Font 12345"])
def test_the_claims_hold_whatever_font_is_behind_the_name(font: str) -> None:
    """The guard on this file's own method, and the reason it exists twice over.

    The first draft asserted the ink of "AB" as 19.722 x 10.764 and failed on CI, where the same
    font *name* resolves to a different font and the ink is 17.768 x 9.555. An unknown name
    substitutes silently (B-10), which is the cheapest way to get a second font here: measured
    across four, the ink width runs 16.07 to 19.72 and the centred x offset 1.0% to 1.9% of it,
    while **every** relationship below holds exactly.
    """
    baseline = text3d("AB", size=10, height=3, font=font).bounds()
    centred = text3d("AB", size=10, height=3, font=font, center=True).bounds()
    assert baseline.center[1] == pytest.approx(baseline.length / 2, rel=0.02), (
        f"{font}: baseline text does not sit on the origin"
    )
    assert abs(centred.center[1]) < CENTRED_Y, f"{font}: centred y is {centred.center[1]:+.4f}"
    assert abs(centred.center[0]) < CENTRED_X_FRACTION * centred.width, (
        f"{font}: centred x is {centred.center[0]:+.4f}, {abs(centred.center[0]) / centred.width:.4f} of the width"
    )
    assert (centred.width, centred.length) == pytest.approx((baseline.width, baseline.length)), (
        f"{font}: centring changed the ink, not just where it sits"
    )
