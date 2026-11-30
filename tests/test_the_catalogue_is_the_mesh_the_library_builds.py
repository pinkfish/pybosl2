# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Every published catalogue number is the mesh the library builds today (SPEC DOC-3, B2-1).

**What this is for.** `docs/_extra/specs/_stl/metrics.json` carries the four numbers the visual
parts catalogue prints for each of its 93 variants -- triangles, volume, bounding box,
watertightness -- measured by exporting an STL through the real PythonSCAD *app* and reading it
back. CI has no app, so the cache is committed, and until T143 the only thing that ever checked a
published number was a re-render on a developer's machine. `shapes3d-cone` published a bounding box
of **20 for a solid 19 across** for four days, because the library's geometry moved (T130) and the
committed STL did not.

T143 closed that one row with a closed form: a `cyl` is one profile revolved into an n-gon prism,
so its mesh's volume and box are arithmetic in the profile and the facet count. That reaches three
variants out of 93 and no further -- nothing revolves a profile to make a gear, a truss or a
threaded nut -- and DOC-3's note said as much.

**The reference for the other ninety.** The `pythonscad` *wheel* is a test dependency and is
installed in CI (`pip install -e '.[test]'`), while the *app* is not. So each catalogue expression
can be built in this process and meshed through `Solid.vnf()`, and the result measured with the
same four rules :func:`tests.render_stl.stl_metrics` applies to an STL. That is a second mesh of
the same solid, reached by a different route:

* it is built from **today's** library rather than from bytes committed months ago, which is the
  whole of what went wrong with the cone;
* it does not go through an STL export, a float32 round trip, or the app's ``--backend Manifold``;
* and the measuring is pybosl2's own (`VNF.bounds`, `VNF.volume`, `VNF.is_watertight`) rather than
  the test harness's STL reader.

What it is *not* is independent of the CSG kernel: most of these solids are booleans, and the same
kernel evaluates them in either process. A reference that shared nothing with the renderer would
have to re-derive 53 parts by hand. This one answers the question the catalogue actually got wrong
-- *are the published numbers still this library's* -- and it answers it for 93 variants instead of
three.

**Measured agreement, across all 93.** The bounding box agrees on every axis of every variant to
**3e-6 mm** -- the float32 precision an STL stores a coordinate in, so the two meshes agree as
closely as the file can record. The volume agrees to 0.0035% at worst (`gears-helical`).
Watertightness agrees on 90 and disagrees on three for a reason that is written down below. The
triangle *count* is the one column the two routes do not share, differing on four variants by up
to 5.4%.
"""

from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

import numpy as np
import pytest

if TYPE_CHECKING:
    from pybosl2.vnf import VNF

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from docs._specgen import SETUP, VARIANTS, format_bbox  # noqa: E402
from pybosl2 import use_backend  # noqa: E402
from tests.render_stl import parse_stl  # noqa: E402

STL_DIR = REPO_ROOT / "docs" / "_extra" / "specs" / "_stl"
CACHE: dict[str, dict[str, dict[str, Any]]] = json.loads((STL_DIR / "metrics.json").read_text())

#: Every catalogue variant, as `(module, id, expression)` -- taken from `_specgen`'s own table so
#: this reference cannot quietly stop covering a variant somebody added to the catalogue.
ROWS: list[tuple[str, str, str]] = [
    (mod, vid, expr) for mod, variants in VARIANTS.items() for vid, _label, expr in variants
]
IDS = [f"{mod}-{vid}" for mod, vid, _expr in ROWS]
EXPRESSIONS = {f"{mod}-{vid}": expr for mod, vid, expr in ROWS}


def _real_wheel_installed() -> bool:
    """True when `pythonscad` is the installed wheel rather than `tests/mock_libfive`'s stand-in.

    `find_spec` cannot answer this: `conftest` has already put the mock in `sys.modules` by the
    time this module is imported, and the mock has no `__spec__`, so `find_spec` raises. The
    distribution metadata is the question actually being asked -- is the wheel installed -- and
    the mock's own marker covers the case where it shadows a wheel that is.
    """
    try:
        distribution("pythonscad")
    except PackageNotFoundError:
        return False
    return not getattr(sys.modules.get("pythonscad"), "_pybosl2_mock", False)


# Without the real wheel, `conftest` stands pybosl2's numeric mock in for `pythonscad` and every
# solid below would be measured against stubs. That is worth skipping out loud for: a green run on
# the mock would mean nothing at all, and `tests/test_backend_type_parity.py` skips the same way.
pytestmark = pytest.mark.skipif(
    not _real_wheel_installed(),
    reason="pythonscad is not installed, so these solids would be measured against the numeric mock",
)

# --- how far the two routes to one mesh are allowed to differ, and why -------------------------
#
# `bbox` is compared against the **unrounded** extents the cache has carried since T144, not
# against the three integers the page prints, and this is the strongest of the four columns by a
# long way: the library's own mesh and the committed STL agree on every axis of every one of the
# 93 variants to **3e-6 mm**, worst case. That is not a coincidental agreement, it is the limit of
# the file: an STL stores each coordinate as a float32, whose 24-bit mantissa quantises 96.229 mm
# at about 1e-5, and the worst relative disagreement measured is 5e-8. So the tolerance is a
# relative 1e-6 -- roughly sixteen float32 quanta, a factor of 20 over what was measured -- with
# an absolute floor for small axes. The cone's defect was 0.66 mm, four orders of magnitude out.
BOX_TOLERANCE_REL = 1e-6
BOX_TOLERANCE_ABS = 1e-5
#
# An entry written before T144 has no `size`, and then the only thing available is the printed
# string, compared at half a millimetre -- half-open, because **7 axes across 4 variants sit
# exactly on the rounding boundary** (`tripod_mounts-rc2-*` at 52.5 and 10.5,
# `linear_bearings-housing` at 24.5), where an extent is equally correctly printed either way.
# `round()` settles that tie on the exact float, which is why the committed 10.5 prints 10 while
# the same plate meshed in this process measures 10.500000000000004 and prints 11.
PRINTED_BOX_TOLERANCE = 0.5 + 1e-6
#
# `vol` is published to one decimal, which on the catalogue's smallest solid
# (`screw_drive-phillips`, 29.3 mm^3) is itself worth 0.12%. So the allowance is the looser of half
# a printed unit and a relative floor. The worst *real* disagreement is `gears-helical` at 0.0035%
# -- a helical gear's tooth flanks tessellated two ways -- so 0.1% leaves a factor of 28, and the
# cone's 1.679% is a factor of 17 outside it.
VOL_ABSOLUTE = 0.05
VOL_RELATIVE = 0.001
#
# `tris` is not a reference and is not treated as one. The app re-triangulates what it is handed,
# so the two routes genuinely count different triangles for one solid: `walls-thinning-triangle`
# 74 against 78, `walls-sparse-cuboid` 346 against 338, `walls-sparse` 564 against 568,
# `gears-herringbone` 8,700 against 8,680, and every other variant identical. 10% is a sanity
# bound on "the same mesh, to the same order" -- it would catch a solid that lost a feature -- not
# a claim that the number is reproducible. T143 measured the same thing between two *app* renders.
TRIS_TOLERANCE = 0.10

#: The three variants where the published watertightness is **not** the library's, with the reason.
#:
#: A `WireBundle` is hex-packed: its wires are built as separate closed tubes that *touch*.
#: `VNF.is_watertight()` reads face indices, so it sees several closed shells and says closed. The
#: app's boolean union welds them, and a weld along a tangency produces edges incident to **four**
#: faces -- which `stl_metrics` reports as open, correctly, for the mesh it is looking at. This is
#: the half of the T134 disagreement that was never a defect: two meshes, not two rules.
#:
#: The counts are the four-valent edges in the committed STL, and
#: `test_the_three_disagreements_are_a_weld_and_not_a_sliver` re-measures them rather than taking
#: them on trust -- the degenerate-triangle bug T134 fixed looked identical from here.
WELDED_AT_A_TANGENCY: dict[str, int] = {"wiring-13": 441, "wiring-7": 196, "wiring-thick": 196}


class Measured(NamedTuple):
    """What the library's own mesh says, in the four columns the catalogue publishes."""

    tris: int
    volume: float
    size: tuple[float, float, float]
    watertight: bool
    shells: int


@lru_cache(maxsize=None)
def _environment(mod: str) -> dict[str, Any]:
    """The namespace a catalogue expression for *mod* is evaluated in.

    The same preamble `_specgen` hands the renderer: ``from pybosl2 import *`` plus the module's
    own `SETUP` lines. `math` is explicit because one expression (`hooks-custom`) uses it.
    """
    env: dict[str, Any] = {"math": math}
    exec("from pybosl2 import *", env)  # the catalogue's own preamble
    exec(SETUP.get(mod, ""), env)  # the catalogue's own setup lines
    return env


def _shell_count(mesh: "VNF") -> int:
    """How many connected components the mesh's faces form, by shared vertex index."""
    parent = list(range(len(mesh.vertices)))

    def root(node: int) -> int:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for face in mesh.faces:
        first = root(int(face[0]))
        for index in face[1:]:
            other = root(int(index))
            if other != first:
                parent[other] = first
                first = root(first)
    return len({root(int(index)) for face in mesh.faces for index in face})


@lru_cache(maxsize=None)
def _measure(mod: str, expr: str) -> Measured:
    """Build the catalogue's expression in this process and measure the mesh it produces.

    Pinned to the CSG backend, which is what `_specgen` renders through: the catalogue's numbers
    are a CSG backend measurement, and a test that ran after something called
    `set_default_backend("sdf")` would otherwise be comparing a field's mesh against them.
    """
    with use_backend("csg"):
        mesh = eval(expr, _environment(mod)).vnf()  # the catalogue's own expression
    box = mesh.bounds()
    return Measured(
        tris=sum(max(0, len(face) - 2) for face in mesh.faces),
        volume=mesh.volume(),
        size=(float(box.width), float(box.length), float(box.height)),
        watertight=mesh.is_watertight(),
        shells=_shell_count(mesh),
    )


def _box_agrees(published: dict[str, Any], size: tuple[float, float, float]) -> bool:
    """Whether *size* is the box the cache records, to the precision the cache records it in.

    Against `"size"` -- the unrounded extents, present since T144 -- the comparison is the STL's
    own float32 precision. Against an older entry it can only be the three printed integers, at
    half a millimetre.
    """
    cached = published.get("size")
    if cached is not None and len(cached) == 3:
        return all(
            abs(float(a) - float(c)) <= max(BOX_TOLERANCE_ABS, BOX_TOLERANCE_REL * abs(float(c)))
            for a, c in zip(size, cached, strict=True)
        )
    axes = [int(v) for v in str(published["bbox"]).split("×")]
    return len(axes) == 3 and all(abs(a - p) <= PRINTED_BOX_TOLERANCE for a, p in zip(size, axes, strict=True))


def contradictions(published: dict[str, Any], measured: Measured) -> list[str]:
    """Which published columns the library's own mesh contradicts, with the figures.

    Shared by the 93 rows and by the control below, so the control exercises the comparison the
    rows are checked with rather than a second spelling of it.

    Args:
        published: A `metrics.json` entry: `{"tris", "vol", "bbox", "wt"}`, and `"size"` since
            T144 -- the unrounded extents, which is what the box is compared against when it is
            there.
        measured: What :func:`_measure` found.

    Returns:
        One ``"column: published vs measured"`` string per column that disagrees, empty when the
        published row still describes the solid this library builds.

    """
    found: list[str] = []
    volume = abs(measured.volume)
    cached_vol = float(str(published["vol"]).replace(",", ""))
    if abs(volume - cached_vol) > max(VOL_ABSOLUTE, VOL_RELATIVE * cached_vol):
        found.append(
            f"vol: published {published['vol']}, library builds {volume:,.4f} "
            f"({abs(volume - cached_vol) / max(cached_vol, 1e-9) * 100:.4f}% out)"
        )
    if not _box_agrees(published, measured.size):
        found.append(
            f"bbox: published {published['bbox']} {published.get('size', '(extents not cached)')}, "
            f"library builds {format_bbox(measured.size)} ({[round(v, 6) for v in measured.size]})"
        )
    if measured.watertight != bool(published["wt"]):
        found.append(f"wt: published {bool(published['wt'])}, library builds {measured.watertight}")
    cached_tris = float(published["tris"])
    if abs(measured.tris - cached_tris) / max(cached_tris, 1.0) > TRIS_TOLERANCE:
        found.append(f"tris: published {published['tris']}, library builds {measured.tris}")
    return found


# ---------------------------------------------------------------------------
# The reference


@pytest.mark.parametrize(("mod", "vid", "expr"), ROWS, ids=IDS)
def test_the_published_row_is_the_mesh_the_library_builds(mod: str, vid: str, expr: str) -> None:
    """Each of the 93 published rows still describes the solid the expression above it builds.

    This is the check the catalogue never had, and the one the cone needed: a published number is
    compared against geometry built *now*, so a change in the library moves the measurement and
    leaves the cache behind, which is exactly what happened and was invisible for four days.
    """
    measured = _measure(mod, expr)
    found = contradictions(CACHE[mod][vid], measured)
    expected = ["wt"] if f"{mod}-{vid}" in WELDED_AT_A_TANGENCY else []
    columns = [item.split(":")[0] for item in found]
    assert columns == expected, f"{mod}-{vid} ({expr}) no longer matches its published row:\n  " + "\n  ".join(found)


@pytest.mark.parametrize(("mod", "vid", "expr"), ROWS, ids=IDS)
def test_every_catalogue_solid_winds_outward(mod: str, vid: str, expr: str) -> None:
    """A negative volume is a mesh built inside out, which `VNF.volume()` is signed to report.

    Free alongside the measurement, and not otherwise asked anywhere: `stl_metrics` takes the
    absolute value, so the catalogue could publish a plausible volume for a solid wound inwards.
    """
    assert _measure(mod, expr).volume > 0.0, f"{mod}-{vid} builds a mesh wound inside out"


def test_every_catalogue_expression_can_be_measured() -> None:
    """All 93 expressions produce a mesh -- the premise the 93 rows above rest on.

    `hex_mask(size=3, l=10)` is the one catalogue expression that does not end in `.shape`:
    `hex_mask` is an alias for the *class*, so it evaluates to a part rather than a solid. Parts
    delegated `show`, `export` and `bounds` to their shape and not `vnf`, so that single row was
    unmeasurable and the gap went the whole width of the parts library -- `part.vnf()` raised
    `AttributeError` on all 48 that mix `Buildable` in (T144 added it there).
    """
    unmeasurable = []
    for mod, vid, expr in ROWS:
        try:
            _measure(mod, expr)
        except Exception as exc:
            unmeasurable.append(f"{mod}-{vid}: {type(exc).__name__}: {exc}")
    assert not unmeasurable, "catalogue expressions that build no mesh:\n  " + "\n  ".join(unmeasurable)


def test_the_reference_covers_every_published_row() -> None:
    """The variant table and the committed cache are the same 93 rows, in both directions.

    A reference that silently skips a variant is the failure mode this whole task is about, so the
    coverage is asserted rather than counted: every row of `_specgen.VARIANTS` has a cache entry
    and a committed STL, and every cache entry is a row of `_specgen.VARIANTS`.
    """
    table = set(IDS)
    cached = {f"{mod}-{vid}" for mod, variants in CACHE.items() for vid in variants}
    assert table == cached, f"table-only {sorted(table - cached)}, cache-only {sorted(cached - table)}"
    missing = [name for name in sorted(table) if not (STL_DIR / f"{name}.stl").is_file()]
    assert not missing, f"published rows with no committed STL: {missing}"
    assert len(table) == 93, f"the catalogue has {len(table)} variants; update the figures in the docstrings"


# ---------------------------------------------------------------------------
# Controls: what the reference would see


def test_the_reference_would_see_the_cone_that_was_published() -> None:
    """The control for all 93 rows: the superseded cone row fails on the two columns it moved.

    The row the catalogue carried until T143 -- 2,902.4 mm^3 and 20x20x20, the pre-T130 chamfer --
    put through the same comparison the rows above use. Both columns reject it, and the triangle
    count does not, which is why a gate on triangles and volume at 5% let it through.
    """
    superseded = {"tris": 360, "vol": "2,902.4", "bbox": "20×20×20", "wt": True}
    measured = _measure("shapes3d", EXPRESSIONS["shapes3d-cone"])
    columns = [item.split(":")[0] for item in contradictions(superseded, measured)]
    assert columns == ["vol", "bbox"], f"the reference would have reported {columns}"


def test_the_reference_would_see_a_micron_on_one_axis() -> None:
    """Sensitivity, stated as a quantity: a micron on one axis is reported, a float32 tick is not.

    The box is the finest of the four columns because the cache carries the extents unrounded, so
    the claim is not "it rounds to the same integer" but "it is the same box to the precision the
    STL can hold". The last line is the floor: 4e-15 mm is the float noise that made the *printed*
    column unstable, and it must stay below the bound.
    """
    row = CACHE["shapes3d"]["cuboid"]
    good = _measure("shapes3d", EXPRESSIONS["shapes3d-cuboid"])
    assert contradictions(row, good) == []
    assert contradictions(row, good._replace(size=(30.0, 20.0, 15.001)))[0].startswith("bbox:")
    assert contradictions(row, good._replace(size=(30.0, 20.0, 15.0 + 4e-15))) == []


def test_an_entry_without_cached_extents_falls_back_to_the_printed_box() -> None:
    """The older-entry path, and the reason it is the weaker of the two.

    Half a millimetre is all three printed integers can carry, so the fallback would pass a solid
    this library builds 0.4 mm narrower than the one that was published -- which is why T144 put
    the extents in the cache rather than leaving the string as the only comparison.
    """
    legacy = {k: v for k, v in CACHE["shapes3d"]["cuboid"].items() if k != "size"}
    good = _measure("shapes3d", EXPRESSIONS["shapes3d-cuboid"])
    assert contradictions(legacy, good) == []
    assert contradictions(legacy, good._replace(size=(30.0, 19.6, 15.0))) == []
    assert contradictions(CACHE["shapes3d"]["cuboid"], good._replace(size=(30.0, 19.6, 15.0)))[0].startswith("bbox:")
    assert contradictions(legacy, good._replace(size=(30.0, 19.4, 15.0)))[0].startswith("bbox:")


def test_the_three_disagreements_are_a_weld_and_not_a_sliver() -> None:
    """The reason the wire bundles are allowed to disagree, measured from the committed STLs.

    T134 found that a *degenerate* triangle -- two corners the same point -- turns a closed mesh's
    edge into a four-face one and makes `stl_metrics` report a solid open; a plain `cone()` had 120
    of them. That bug and this weld look identical in the `wt` column, so the exception is pinned
    by the distinction: these three STLs carry **no** degenerate triangle and still have hundreds
    of four-valent edges, which is two surfaces meeting along a tangency rather than a sliver.

    `wiring-1` is the control. One wire has nothing to touch, and it is published watertight.
    """
    for name, expected in WELDED_AT_A_TANGENCY.items():
        valence, degenerate = _edge_valences(STL_DIR / f"{name}.stl")
        assert degenerate == 0, f"{name} has {degenerate} degenerate triangles; that is T134, not a weld"
        assert valence.get(4, 0) == expected, f"{name} has {valence.get(4, 0)} four-valent edges, not {expected}"
        assert set(valence) == {2, 4}, f"{name} has edges of valence {sorted(valence)}"
        assert _measure("wiring", EXPRESSIONS[name]).shells > 1, (
            f"{name} is allowed to disagree because the library builds it as several shells"
        )
    valence, degenerate = _edge_valences(STL_DIR / "wiring-1.stl")
    assert (degenerate, set(valence)) == (0, {2}), "the single-wire control is not a closed manifold after all"
    assert bool(CACHE["wiring"]["1"]["wt"]) is True


def _edge_valences(path: Path) -> tuple[dict[int, int], int]:
    """How many faces meet at each edge of an STL, and how many triangles are degenerate.

    The same rounding and the same degenerate-triangle rule `stl_metrics` uses, reported as a
    histogram instead of a boolean, so a `wt` disagreement can be told apart from T134's slivers.
    """
    triangles = np.round(parse_stl(path), 4)
    counts: dict[tuple[tuple[float, ...], ...], int] = {}
    degenerate = 0
    for triangle in triangles:
        corners = [tuple(corner) for corner in triangle]
        if len(set(corners)) < 3:
            degenerate += 1
            continue
        for first, second in ((0, 1), (1, 2), (2, 0)):
            edge = tuple(sorted((corners[first], corners[second])))
            counts[edge] = counts.get(edge, 0) + 1
    histogram: dict[int, int] = {}
    for count in counts.values():
        histogram[count] = histogram.get(count, 0) + 1
    return histogram, degenerate
