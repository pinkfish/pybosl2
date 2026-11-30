# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause


"""The catalogue's measured metrics have something to be measured against (SPEC DOC-3).

DOC-3 says the visual catalogue "renders each featured part through the real PythonSCAD binary and
reports measured metrics -- triangles, volume, bounding box, watertightness", and its own note says
what T141 found out the hard way: *a measured metric nobody has a reference value for is a number
on a page*. A squircle missing a third of its area published a correct triangle count, a bounding
box that rounded to the right integers, and a volume wrong by a third; only the watertightness
column said anything, and it had been saying it since the first commit of the port.

``shapes3d-cone`` published the same kind of number with nothing at all to say. T130 moved the
tapered rim onto the wall BOSL2 measures it against, which moved the cone, and the catalogue went
on publishing the cone from before:

======================  ==========================  ==========================
``cone(height=20, radius1=10, radius2=3, chamfer=1)``
-------------------------------------------------------------------------------
                        published until T143        what the code builds
======================  ==========================  ==========================
volume                  2,902.4 mm**3               **2,853.7 mm**3**
bounding box            20x20x20                    **19x19x20**
triangles               360                         360
watertight              yes                         yes
======================  ==========================  ==========================

Two of the four columns were wrong for four days, the two that were right were right for reasons
that have nothing to do with the solid, and the staleness gate could not see any of it: it compared
the triangle count and the volume at **5%**, and the volume had moved 1.679%. The bounding box --
the column that moved by a whole millimetre on two axes -- was not in the gate at all.

**The cylinder family does not need the renderer to have a reference.** A ``cyl`` is one profile
revolved into an n-gon prism, so the volume and the bounding box of the mesh are closed-form in the
profile and the facet count, both of which this library computes. :func:`_prism_of_revolution` is
that formula; it agrees with the app's own render of all three cylinder-family variants to four
decimal places of volume and five of every bounding-box axis, and it runs in CI, where there is no
CAD binary at all.

So the three cylinder-family rows of the catalogue are checked here against the library rather than
against a cache of themselves, and ``metrics_moved`` -- the gate that let the cone through -- is
checked against the noise that made it loose in the first place.
"""

from __future__ import annotations

import json
import math
import sys
from itertools import pairwise
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from docs._specgen import format_bbox, metrics_moved  # noqa: E402
from pybosl2._helpers import frag_count  # noqa: E402
from pybosl2.shapes3d.cylinder import cyl_profile  # noqa: E402
from tests.render_stl import stl_metrics  # noqa: E402

STL_DIR = REPO_ROOT / "docs" / "_extra" / "specs" / "_stl"
CACHE: dict[str, dict[str, dict[str, object]]] = json.loads((STL_DIR / "metrics.json").read_text())


def _prism_of_revolution(profile: list[list[float]], sides: int) -> tuple[float, tuple[float, float, float]]:
    """The exact volume and bounding box of *profile* revolved into a *sides*-gon prism.

    The cross-section at height ``z`` is a regular *sides*-gon of circumradius ``r(z)``, whose area
    is ``sides/2 * sin(2*pi/sides) * r(z)**2``; ``r`` is piecewise linear along the profile, and
    ``integral r**2 dz`` over a segment is ``h/3 * (ra**2 + ra*rb + rb**2)``. The box comes from the
    widest ring and the n-gon's own vertex angles, which start at zero -- so the x extent is the
    full diameter whenever *sides* is even, and the y extent only when *sides* is a multiple of
    four. 30 facets is the first and not the second, which is why the cone measures 19.339 by
    19.233 rather than square.

    Args:
        profile: The ``[radial, axial]`` path, as :func:`pybosl2.shapes3d.cylinder.cyl_profile`
            returns it.
        sides: Facet count of the prism the profile is revolved into.

    Returns:
        ``(volume, (x, y, z))`` -- the enclosed volume and the bounding box side lengths.

    """
    face = sides / 2.0 * math.sin(2.0 * math.pi / sides)
    integral = sum((zb - za) / 3.0 * (ra * ra + ra * rb + rb * rb) for (ra, za), (rb, zb) in pairwise(profile))
    angles = [2.0 * math.pi * k / sides for k in range(sides)]
    reach = max(r for r, _z in profile)
    axial = [z for _r, z in profile]
    return abs(face * integral), (
        reach * (max(math.cos(a) for a in angles) - min(math.cos(a) for a in angles)),
        reach * (max(math.sin(a) for a in angles) - min(math.sin(a) for a in angles)),
        max(axial) - min(axial),
    )


# The three catalogue variants that are a `cyl` -- id, the `cyl_profile` call behind the published
# expression, and the radius the facet count is taken from.
CYL_FAMILY: dict[str, tuple[dict[str, float], float]] = {
    # cylinder(height=20, radius=8)
    "cylinder": ({"radius1": 8.0, "radius2": 8.0, "length": 20.0}, 8.0),
    # cone(height=20, radius1=10, radius2=3, chamfer=1)
    "cone": ({"radius1": 10.0, "radius2": 3.0, "length": 20.0, "chamfer1": 1.0, "chamfer2": 1.0}, 10.0),
    # cylinder(height=20, radius=10, chamfer=2)
    "chamfered-cylinder": ({"radius1": 10.0, "radius2": 10.0, "length": 20.0, "chamfer1": 2.0, "chamfer2": 2.0}, 10.0),
}


def _reference(vid: str) -> tuple[float, tuple[float, float, float]]:
    """The closed-form volume and box of catalogue variant *vid*, with no renderer involved."""
    kwargs, radius = CYL_FAMILY[vid]
    return _prism_of_revolution(cyl_profile(**kwargs), frag_count(radius))


def _published(vid: str) -> tuple[float, str]:
    """The volume and bounding-box string the catalogue publishes for *vid*."""
    entry = CACHE["shapes3d"][vid]
    return float(str(entry["vol"]).replace(",", "")), str(entry["bbox"])


@pytest.mark.parametrize("vid", sorted(CYL_FAMILY))
def test_the_published_metrics_are_the_solid_the_library_builds(vid: str) -> None:
    """Every cylinder-family row of the catalogue agrees with the closed form (SPEC DOC-3).

    This is the check that was missing. It needs no CAD binary, so unlike the render tests it runs
    in CI -- and it fails the moment a change moves one of these solids without the catalogue being
    regenerated, which is exactly what T130 did to the cone and nothing noticed for four days.
    """
    volume, size = _reference(vid)
    cached_vol, cached_box = _published(vid)
    assert format_bbox(size) == cached_box, (
        f"the catalogue publishes a bounding box of {cached_box} for shapes3d-{vid}, but the "
        f"library builds {format_bbox(size)} ({[round(v, 4) for v in size]}); regenerate "
        f"with `python3 docs/_specgen.py`"
    )
    assert f"{volume:,.1f}" == f"{cached_vol:,.1f}", (
        f"the catalogue publishes {cached_vol:,.1f} mm^3 for shapes3d-{vid}, but the library "
        f"builds {volume:,.1f} mm^3; regenerate with `python3 docs/_specgen.py`"
    )


@pytest.mark.parametrize("vid", sorted(CYL_FAMILY))
def test_the_committed_stl_is_the_solid_the_library_builds(vid: str) -> None:
    """The committed render is the same solid too, not just the same numbers.

    The cache and the STL are written together, so a cache that agrees with the library while the
    STL beside it does not would mean the two had come apart. Measuring the committed bytes also
    says the closed form is the renderer's answer and not merely a self-consistent story: it holds
    to four decimals of volume and a micron on each axis, across a plain cylinder, a chamfered one
    and a chamfered cone.
    """
    volume, size = _reference(vid)
    measured = stl_metrics(STL_DIR / f"shapes3d-{vid}.stl")
    assert abs(measured.volume - volume) < 1e-3, (
        f"shapes3d-{vid}.stl encloses {measured.volume:.4f} mm^3; the library builds {volume:.4f}"
    )
    for axis, (got, want) in enumerate(zip(measured.size, size, strict=True)):
        assert abs(float(got) - want) < 1e-4, (
            f"shapes3d-{vid}.stl measures {float(got):.6f} on axis {axis}; the library builds {want:.6f}"
        )


def test_the_superseded_cone_numbers_were_the_pre_t130_chamfer() -> None:
    """The control: the numbers the catalogue used to publish were the *old* cone, to every digit.

    Without this the republished cone would rest on an assumption -- that the code moved rather
    than the renderer. It did not have to be an assumption. Before T130 the chamfer's wall-side
    point sat on the vertical line through the nominal radius, one unit *up the axis*; T130 put it
    one unit along the cone wall, where BOSL2 writes it. Revolving the superseded profile reproduces
    2,902.4 mm^3 and 20x19.890438x20 exactly, so the discrepancy is that one change and nothing
    about the tessellator -- and it is also why the old box read 20: a chamfer that reaches the
    nominal radius is a chamfer that has not cut the corner off.
    """
    superseded = [[0.0, -10.0], [9.0, -10.0], [10.0, -9.0], [3.0, 9.0], [2.0, 10.0], [0.0, 10.0]]
    volume, size = _prism_of_revolution(superseded, frag_count(10.0))
    assert f"{volume:,.1f}" == "2,902.4", f"the superseded profile gives {volume:,.1f}, not the published 2,902.4"
    assert [round(v, 6) for v in size] == [20.0, 19.890438, 20.0], f"got {[round(v, 6) for v in size]}"
    assert format_bbox(size) == "20×20×20"
    current, _ = _reference("cone")
    assert abs(volume - current) / current > 0.016, (
        "the two chamfers would have to differ by more than the 0.5% gate for this to be the "
        f"explanation, and they differ by {abs(volume - current) / current * 100:.3f}%"
    )


def test_the_reference_would_see_a_rim_that_moved() -> None:
    """The control for the reference itself: a rim one percent out fails both columns.

    A check that cannot fail is the thing DOC-3 is complaining about, so move the cone's widest
    ring in by 1% -- far less than T130 moved it -- and confirm the published volume and the
    published box both reject it.
    """
    profile = [list(p) for p in cyl_profile(**CYL_FAMILY["cone"][0])]
    widest = max(range(len(profile)), key=lambda i: profile[i][0])
    profile[widest][0] *= 0.99
    volume, size = _prism_of_revolution(profile, frag_count(10.0))
    cached_vol, cached_box = _published("cone")
    assert f"{volume:,.1f}" != f"{cached_vol:,.1f}", "a 1% rim change left the published volume unchanged"
    assert [round(v, 4) for v in size][:2] != [round(v, 4) for v in _reference("cone")[1][:2]], (
        "a 1% rim change left the measured box unchanged"
    )


def test_the_gate_sees_the_bounding_box_the_old_one_could_not() -> None:
    """`metrics_moved` reports the cone, on the two columns that actually moved."""
    superseded = {
        "tris": 360,
        "vol": "2,902.4",
        "bbox": "20×20×20",
        "wt": True,
        "size": [20.0, 19.890438, 20.0],
    }
    volume, size = _reference("cone")
    assert metrics_moved(superseded, 360, volume, size, True) == ["vol", "bbox"]


def test_an_entry_from_before_the_extents_were_cached_still_gates() -> None:
    """T144 added `size` to the cache; an entry written without it compares the printed string.

    Worth its own case because the fallback is the only path that still has the rounding hazard,
    and a silent fallback that gated on *nothing* would be worse than the string it replaced.
    """
    legacy = {"tris": 360, "vol": "2,902.4", "bbox": "20×20×20", "wt": True}
    volume, size = _reference("cone")
    assert metrics_moved(legacy, 360, volume, size, True) == ["vol", "bbox"]


def test_the_gate_does_not_republish_a_box_that_sits_on_a_rounding_boundary() -> None:
    """The printed box is not a safe comparison: 7 axes in the catalogue land exactly on x.5.

    `tripod_mounts-rc2-*` measure 52.5 and 10.5. `round()` breaks the tie to even on the exact
    float, so the committed 10.5 prints 10 while the same plate meshed in-process measures
    10.500000000000004 and prints **11** -- a millimetre of published bounding box turning on
    4e-15 mm. Gating on the string alone republishes three STLs for that; gating on the numbers
    does not. The second half of the test is the control: a real millimetre still moves it.
    """
    cached = {"tris": 112, "vol": "19,569.5", "bbox": "42×52×10", "wt": True, "size": [42.4, 52.5, 10.5]}
    knife_edge = [42.4, 52.5, 10.500000000000004]
    assert format_bbox(knife_edge) == "42×52×11", "the premise is that the printed string flips"
    assert metrics_moved(cached, 112, 19569.4521, knife_edge, True) == []
    assert metrics_moved(cached, 112, 19569.4521, [42.4, 52.5, 11.5], True) == ["bbox"]


def test_the_old_gate_is_what_let_the_cone_through() -> None:
    """The control: the superseded rule -- triangles and volume, at 5% -- reports nothing.

    Spelled out rather than cited, because the point of the change is the difference between the
    two rules on this one solid.
    """
    volume, _size = _reference("cone")
    tris_delta = abs(360 - 360) / 360
    vol_delta = abs(volume - 2902.4472) / 2902.4472
    assert tris_delta <= 0.05, "the old rule would have caught it on the triangle count after all"
    assert vol_delta <= 0.05, "the old rule would have caught it on the volume after all"
    assert vol_delta > 0.005, f"the volume moved {vol_delta * 100:.3f}%, which the new gate must see"


@pytest.mark.parametrize(
    ("label", "cached", "tris", "volume", "size", "watertight"),
    [
        # gears-bevel: 3,400 -> 3,440 triangles, with the volume identical to seven digits and the
        # box identical to the micron. The same solid, tessellated differently.
        (
            "a re-tessellation",
            {
                "tris": 3400,
                "vol": "36,770.3",
                "bbox": "85×85×13",
                "wt": True,
                "size": [85.44000244140625, 85.44000244140625, 13.226951599121094],
            },
            3440,
            36770.3146,
            [85.44000244140625, 85.44000244140625, 13.226951599121094],
            True,
        ),
        # gears-herringbone: 8,700 -> 8,680 triangles and 2 mm^3 in 71,880.
        (
            "a re-tessellation that moves the volume a little",
            {
                "tris": 8700,
                "vol": "71,880.4",
                "bbox": "96×96×12",
                "wt": True,
                "size": [96.22900390625, 96.22900390625, 12.0],
            },
            8680,
            71882.3633,
            [96.22900390625, 96.22900390625, 12.0],
            True,
        ),
        # screw_drive-phillips: the worst volume noise in the catalogue, 0.123%, on its smallest
        # solid -- so the published 29.3 is also the case where rounding the cache costs the most.
        (
            "the worst volume noise measured",
            {
                "tris": 176,
                "vol": "29.3",
                "bbox": "6×6×4",
                "wt": True,
                "size": [6.0, 6.0, 4.329361915588379],
            },
            176,
            29.2641,
            [6.0, 6.0, 4.329361915588379],
            True,
        ),
    ],
)
def test_the_gate_does_not_republish_on_the_noise_it_was_measured_against(
    label: str,
    cached: dict[str, object],
    tris: int,
    volume: float,
    size: list[float],
    watertight: bool,
) -> None:
    """Tightening three of the four columns costs no churn on the renderer's own repeatability."""
    assert metrics_moved(cached, tris, volume, size, watertight) == [], f"{label} would be republished"


def test_the_gate_sees_each_column_on_its_own() -> None:
    """A move in any one of the four columns is enough, which is the half that was missing."""
    base = {"tris": 1000, "vol": "1,000.0", "bbox": "10×10×10", "wt": True, "size": [10.0, 10.0, 10.0]}
    box = [10.0, 10.0, 10.0]
    assert metrics_moved(base, 1000, 1000.0, box, True) == []
    assert metrics_moved(base, 1060, 1000.0, box, True) == ["tris"]
    assert metrics_moved(base, 1000, 1006.0, box, True) == ["vol"]
    assert metrics_moved(base, 1000, 1000.0, [10.0, 10.0, 9.0], True) == ["bbox"]
    assert metrics_moved(base, 1000, 1000.0, box, False) == ["wt"]
