# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Text takes an em as well as a size (T163, SPEC B2-1, B-9, D-5, E-4).

BOSL2's text modules take **two spellings of one dimension**. `size` is OpenSCAD's font size, and
OpenSCAD has a long-standing bug there: `text(size=s)` builds a font whose em is `s / 0.72`. `em`
is the typographer's number -- the side of the invisible square the glyphs are designed inside, the
font's own declared size -- and upstream resolves it with
`size = first_defined([size, u_mul(em, 0.72), 10])`.

**Six public spellings here took `size` and none of them took `em`:**

| spelling | before | now |
|---|---|---|
| `flat.text` | `TypeError: unexpected keyword argument 'em'` | `em=` |
| `shapes2d.ops.text` | same | `em=` |
| `sdf.shapes2d.text2d` | same | `em=` |
| `solid.text3d` | same | `em=` |
| `shapes3d.extrusions.text3d` | same | `em=` |
| `sdf.shapes3d.text3d` | same | `em=` |

So a caller who meant "a 10 mm em", which is what "10 point type" means, had to know OpenSCAD's bug
and write `size=7.2`. Writing `size=10` instead gave letters **1/0.72 = 1.389x too big** -- on the
machine this was written on, `text("Ab")` goes from 13.72 x 7.81 to 19.06 x 10.85.

**The finding is why no instrument saw it.** B-9 is measured four ways -- the reach scan over the
façade, the per-option parity measure, the AST scan that reads the façade's source, and T158's
behavioural scan that builds each shape with each declared option -- and every one of them asks a
question about *the two backends*: what one has that the other lacks, or what the façade exposes of
their union. `em` was on neither, so all four agreed and the parity measure read clean. The same
blind spot covers `path_text`, which was missing BOSL2's `language` and `script` too; both are
added here, both plain pass-throughs to the font engine. Nothing in this repository compares a
signature against **upstream's**, so a gap of this kind has only ever been written down by hand:
`em`'s note was written in T152 and sat for eleven tasks, and `path_text`'s was never written at
all. The argument-level scan against the BOSL2 sources is recorded as its own task.

**Every figure asserted here is a relationship, not a measurement**, for the reason T146 recorded
and `test_the_text_centres_where_it_says.py` repeats: a font *name* does not pin a font. "Ab" at
`size=10` inks a different box on CI than here, so the tests assert that `em=E` builds exactly what
`size=0.72*E` builds, and that the two differ from `size=E` by the factor 0.72 -- which holds
whatever font the host resolved. Measured on the host, the ratio is 0.72 to within 2e-9 relative;
`em=E` against `size=0.72*E` is identity, because one resolves to the other before anything is
built.

**Giving both is refused**, which is deliberately stricter than BOSL2 and inconsistently so with it:
upstream's `text3d` asserts "Cannot give both \"size\" and \"em\"", while its 2-D `text` echoes a
console warning and lets `size` win. E-4 says bad input raises naming the fix, and a warning in a
log is not an answer to a call that cannot mean what it says -- nor is one dimension disagreeing
with the other about the same pair of arguments.
"""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, Any

import pytest

from pybosl2 import flat, solid
from pybosl2._backend import use_backend
from pybosl2._helpers import DEFAULT_TEXT_SIZE, EM_TO_SIZE, text_size
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.sdf import shapes2d as sdf2
from pybosl2.sdf import shapes3d as sdf3
from pybosl2.sdf._libfive import lv
from pybosl2.shapes2d import ops as csg2
from pybosl2.shapes3d import extrusions as csg3

if TYPE_CHECKING:
    from collections.abc import Callable

#: The string every case is built from. Two letters, one with a counter and an ascender, so the box
#: is set by real glyph ink rather than by a single stem.
WORD = "Ab"

#: Ems to sweep. 1 and 25.4 are at the ends of a printable range (a millimetre, and an inch), 7.2
#: is the size a 10-unit em resolves to -- so `em=7.2` and `size=7.2` are both in the sweep and must
#: *not* agree.
EMS = (1.0, 5.0, 7.2, 10.0, 12.7, 25.4)

#: How far the 0.72 relationship between `em=E` and `size=E` may miss. The host rounds a glyph
#: outline at the size it was asked for rather than scaling one outline, so the ratio is 0.72 to a
#: few parts in 1e9 and not to the last bit.
SCALE_TOLERANCE = 1e-7


def _fingerprint(shape: object) -> Any:
    """Return something that differs exactly when the built geometry does.

    Args:
        shape: A built 2-D or 3-D shape from either backend.

    Returns:
        The OpenSCAD source for a CSG shape -- which records the resolved `size` verbatim, so it is
        the direct evidence for what `em` became -- or the field sampled on a grid for an SDF one.

    """
    sdf_fn: Callable[..., Any] | None = getattr(shape, "_sdf_fn", None)
    if sdf_fn is None:
        return str(shape)
    axes = (lv.x(), lv.y(), lv.z())
    arity = len(inspect.signature(sdf_fn).parameters)
    tree = sdf_fn(*axes[:arity])
    points = [(x, y, z) for x in (-8.0, 0.0, 3.0, 11.0) for y in (-2.0, 0.0, 4.0, 9.0) for z in (0.0, 0.5)]
    return tuple(round(float(tree(*point)), 9) for point in points)


def _flat_text(**kwargs: Any) -> Any:
    return flat.text(WORD, **kwargs)


def _solid_text(**kwargs: Any) -> Any:
    return solid.text3d(WORD, height=2, **kwargs)


def _csg2_text(**kwargs: Any) -> Any:
    return csg2.text(WORD, **kwargs)


def _sdf2_text(**kwargs: Any) -> Any:
    return sdf2.text2d(WORD, **kwargs)


def _csg3_text(**kwargs: Any) -> Any:
    return csg3.text3d(WORD, height=2, **kwargs)


def _sdf3_text(**kwargs: Any) -> Any:
    return sdf3.text3d(WORD, height=2, **kwargs)


#: Every public spelling of text, with the backend each has to be built under. The two façade rows
#: appear twice because the façade is the one that can build on either.
SPELLINGS: tuple[tuple[str, str, Callable[..., Any]], ...] = (
    ("flat.text", "csg", _flat_text),
    ("flat.text", "sdf", _flat_text),
    ("solid.text3d", "csg", _solid_text),
    ("solid.text3d", "sdf", _solid_text),
    ("shapes2d.ops.text", "csg", _csg2_text),
    ("sdf.shapes2d.text2d", "sdf", _sdf2_text),
    ("shapes3d.extrusions.text3d", "csg", _csg3_text),
    ("sdf.shapes3d.text3d", "sdf", _sdf3_text),
)

CASES = [pytest.param(build, backend, id=f"{name}-{backend}") for name, backend, build in SPELLINGS]


@pytest.mark.parametrize(("build", "backend"), CASES)
@pytest.mark.parametrize("em", EMS)
def test_an_em_builds_exactly_what_the_size_it_resolves_to_builds(
    build: Callable[..., Any], backend: str, em: float
) -> None:
    """`em=E` is `size=0.72*E` and nothing else: one resolves to the other before anything is built.

    Identity rather than a tolerance, on both backends and in both dimensions, because this is the
    whole of what `em` means (SPEC B2-1).
    """
    with use_backend(backend):
        assert _fingerprint(build(em=em)) == _fingerprint(build(size=em * EM_TO_SIZE))


@pytest.mark.parametrize(("build", "backend"), CASES)
@pytest.mark.parametrize("em", EMS)
def test_an_em_is_not_the_size_of_the_same_number(build: Callable[..., Any], backend: str, em: float) -> None:
    """The control for the test above, without which it would pass on an ignored argument.

    `em=10` and `size=10` are the same number in two units, so if the first silently became the
    second every identity above would still hold and the option would do nothing -- which is
    exactly what T158 found six other declared options doing.
    """
    with use_backend(backend):
        assert _fingerprint(build(em=em)) != _fingerprint(build(size=em))


@pytest.mark.parametrize("em", EMS)
@pytest.mark.parametrize("backend", ["csg", "sdf"])
def test_an_em_shrinks_the_letters_by_exactly_the_072_openscad_loses(em: float, backend: str) -> None:
    """The relationship a caller can see, rather than an extent this machine happens to ink.

    A font name does not pin a font (T146), so the box is not assertable; the *ratio* of the two
    boxes is, and it is the 0.72 OpenSCAD's font-size bug costs.
    """
    with use_backend(backend):
        by_em = flat.text(WORD, em=em).bounds()
        by_size = flat.text(WORD, size=em).bounds()
    assert by_em.width / by_size.width == pytest.approx(EM_TO_SIZE, rel=SCALE_TOLERANCE)
    assert by_em.length / by_size.length == pytest.approx(EM_TO_SIZE, rel=SCALE_TOLERANCE)


@pytest.mark.parametrize(("build", "backend"), CASES)
def test_giving_neither_is_still_the_documented_ten(build: Callable[..., Any], backend: str) -> None:
    """Making `size` default to None must not change what a call that gives neither builds.

    The six signatures went from `size=10` to `size=None` so that "both given" can be told from
    "size left out", which is the same move `radius`/`diameter` made (SPEC D-5). Every existing
    call has to come out byte-identical.
    """
    with use_backend(backend):
        assert _fingerprint(build()) == _fingerprint(build(size=DEFAULT_TEXT_SIZE))


@pytest.mark.parametrize(("build", "backend"), CASES)
def test_giving_both_a_size_and_an_em_is_refused_naming_the_conversion(build: Callable[..., Any], backend: str) -> None:
    """A call that cannot mean what it says raises, and the message says what to write (SPEC E-4).

    Stricter than BOSL2's 2-D `text`, which warns to the console and lets `size` win, and the same
    as its `text3d`, which asserts. The message names the arithmetic so the caller does not have to
    look it up.
    """
    with use_backend(backend), pytest.raises(Bosl2ValueError) as refused:
        build(size=10, em=10)
    message = str(refused.value)
    assert "give size or em, not both" in message
    assert "size=7.2" in message, message


@pytest.mark.parametrize("backend", ["csg", "sdf"])
def test_the_em_sets_the_three_dimensional_anchor_box_too(backend: str) -> None:
    """BOSL2 anchors `text3d` to `size x size x h`, so the resolved size moves the anchor.

    Not a side effect to be worked around: `attach_geom(size=[size,size,h])` is upstream's own
    anchor box, and `em` feeds it through `size` exactly as a smaller `size` would. Checked at
    `anchor=RIGHT`, where the box is what decides where the letters land.
    """
    from pybosl2 import Anchor

    with use_backend(backend):
        by_em = solid.text3d(WORD, height=2, em=10, anchor=Anchor.RIGHT).bounds()
        by_size = solid.text3d(WORD, height=2, size=7.2, anchor=Anchor.RIGHT).bounds()
        default = solid.text3d(WORD, height=2, anchor=Anchor.RIGHT).bounds()
    assert by_em.min_x == by_size.min_x
    assert by_em.max_x == by_size.max_x
    # The anchor really moved: an em of 10 reaches 0.72 of the way the default size does.
    assert by_em.min_x / default.min_x == pytest.approx(EM_TO_SIZE, rel=SCALE_TOLERANCE)


@pytest.mark.parametrize("em", EMS)
def test_the_two_backends_agree_on_an_em_to_the_last_digit(em: float) -> None:
    """Neither backend derives a glyph, so they share the font engine and must not differ (B-10)."""
    boxes = {}
    for backend in ("csg", "sdf"):
        with use_backend(backend):
            box = flat.text(WORD, em=em).bounds()
            boxes[backend] = (box.min_x, box.min_y, box.max_x, box.max_y)
    assert boxes["csg"] == boxes["sdf"]


def test_the_resolver_handles_the_three_cases_it_has() -> None:
    """The helper the six spellings share, asserted where its docstring points.

    One rule in one place rather than a sixth copy of `first_defined([size, em*0.72, 10])`.
    """
    assert text_size(None, None) == DEFAULT_TEXT_SIZE
    assert text_size(None, 10) == pytest.approx(7.2)
    assert text_size(12, None) == 12
    assert text_size(None, None, dflt=3) == 3
    with pytest.raises(Bosl2ValueError):
        text_size(10, 10)


def _declared(name: str) -> frozenset[str]:
    """Return the parameter names of the public text callable *name* names.

    Args:
        name: One of the keys of :data:`SPELLINGS`, as ``module.attribute``.

    Returns:
        Every parameter name in that callable's signature.

    """
    module_path, _, attribute = name.rpartition(".")
    lookup = {
        "flat": flat,
        "solid": solid,
        "shapes2d.ops": csg2,
        "sdf.shapes2d": sdf2,
        "shapes3d.extrusions": csg3,
        "sdf.shapes3d": sdf3,
    }
    return frozenset(inspect.signature(getattr(lookup[module_path], attribute)).parameters)


def test_every_spelling_of_text_takes_an_em() -> None:
    """The reach claim itself, read off the signatures rather than from the built cases above.

    A seventh spelling arriving without `em` is how this gap came about in the first place -- six
    signatures were kept in step on nine other arguments and not on this one.
    """
    names = sorted({name for name, _backend, _build in SPELLINGS})
    assert len(names) == 6, names
    missing = [name for name in names if "em" not in _declared(name)]
    assert not missing, f"these text spellings do not take an em: {missing}"


def test_path_text_is_the_spelling_that_has_no_em() -> None:
    """The control for the test above: it is a real reach check, not a scan that matches nothing.

    BOSL2's `path_text` takes no `em` either, so the list is six and not seven, and a scan that
    simply found `em` everywhere would also pass the test above.
    """
    from pybosl2 import path_text

    assert "em" not in inspect.signature(path_text).parameters


@pytest.mark.parametrize("backend", ["csg", "sdf"])
def test_path_text_hands_the_language_and_the_script_to_the_font_engine(backend: str) -> None:
    """BOSL2's `path_text` takes `language=` and `script=` per glyph; this one took neither.

    The CSG evidence is the dump, which records the arguments the font engine was given -- the
    asymmetric evidence T158 set out, and the right strength here: whether a shaper acts on a
    language code is the host's business (B-10), while whether the argument reaches it is ours.
    """
    from pybosl2 import Path3D, path_text

    arc = Path3D([[0, 0, 0], [40, 0, 10], [80, 0, 0]])
    with use_backend(backend):
        plain = path_text(arc, "A", size=10, thickness=2, textmetrics=True)
        tagged = path_text(arc, "A", size=10, thickness=2, textmetrics=True, language="fr", script="hebrew")
        if backend == "csg":
            assert 'language = "fr"' in str(tagged)
            assert 'language = "fr"' not in str(plain)
        else:
            # The field's glyph outlines come from the same engine; that the call is accepted and
            # built is what this backend can show, the dump being the other one's.
            assert tagged.bounds().size == pytest.approx(plain.bounds().size)
