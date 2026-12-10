# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: docs/_argcovgen.py
#    Generates docs/bosl2_arguments.rst: every argument BOSL2's own `module`/`function` headers
#    declare, against the pybosl2 callable of the same name. `_covgen.py` answers the same question
#    one file at a time, which is the granularity at which an argument is invisible -- T162 and
#    T163 each found a missing one by reading the .scad source by hand. This is that reading,
#    mechanised.
#
#    Re-run after changing a signature:   python3 docs/_argcovgen.py
#    Re-read the upstream sources:        python3 docs/_argcovgen.py --refresh
#    tests/test_the_arguments_upstream_has.py holds the ratchet and the negative controls.
#
# FileGroup: pybosl2

from __future__ import annotations

import importlib
import inspect
import json
import pkgutil
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from docs._covgen import BOSL2_TREE, BOSL2_VERSION, COVERAGE  # noqa: E402

#: The parsed upstream headers, committed so neither the docs build nor the test suite needs the
#: network. Written by ``--refresh``, which fetches the tree `_covgen.py` pins.
SIGNATURES = Path(__file__).resolve().parent / "bosl2_signatures.json"

#: The upstream files whose residue is triaged argument by argument: every name the scan reports
#: for one of these is either in the vocabulary below with a reason, or in the gap list with a
#: note. `shapes2d.scad` and `shapes3d.scad` are the two files the port's own shape constructors
#: come from, and the two T162 and T163 read by hand; `masks.scad` is the first file read because
#: *this* scan pointed at it (T165). The rest of the catalogue is measured but not yet triaged --
#: the test carries a per-file budget for it, which is the honest shape of partial work
#: (SPEC-PAR-4 does the same).
TRIAGED = ("masks.scad", "shapes2d.scad", "shapes3d.scad")

#: Upstream spelling -> (the pybosl2 spellings that mean it, why the names differ).
#:
#: This is PLAN-B-P2's table pointed outwards. BOSL2 writes OpenSCAD's abbreviations because
#: OpenSCAD has no keyword-only arguments and every call site is positional; this port spells them
#: out (SPEC-P-5b, SPEC-C-21), so a scan that compares names letter by letter reports a rename as a
#: missing feature. Each row is a rename *checked by reading both signatures*, never inferred from
#: a shared prefix.
#:
#: A row here applies to every callable, which is only safe for a name that means one thing
#: throughout BOSL2 -- `r` is a radius everywhere. A name that does not goes in `RECORDED` against
#: the one callable instead: upstream's `R` is `egg`'s blending arc in `shapes2d.scad` and a matrix
#: in `back_substitute`, and a table cannot tell those apart by name.
EXPANSIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "r": (("radius",), "the abbreviation spelled out"),
    "r1": (("radius1",), "the abbreviation spelled out"),
    "r2": (("radius2",), "the abbreviation spelled out"),
    "d": (("diameter",), "the abbreviation spelled out"),
    "d1": (("diameter1",), "the abbreviation spelled out"),
    "d2": (("diameter2",), "the abbreviation spelled out"),
    "or": (("outer_radius",), "`or` is a Python keyword, so this rename is forced"),
    "or1": (("outer_radius1",), "the abbreviation spelled out"),
    "or2": (("outer_radius2",), "the abbreviation spelled out"),
    "od": (("outer_diameter",), "the abbreviation spelled out"),
    "od1": (("outer_diameter1",), "the abbreviation spelled out"),
    "od2": (("outer_diameter2",), "the abbreviation spelled out"),
    "ir": (("inner_radius",), "the abbreviation spelled out"),
    "ir1": (("inner_radius1",), "the abbreviation spelled out"),
    "ir2": (("inner_radius2",), "the abbreviation spelled out"),
    "id": (("inner_diameter",), "`id` shadows a builtin, so this rename is forced"),
    "id1": (("inner_diameter1",), "the abbreviation spelled out"),
    "id2": (("inner_diameter2",), "the abbreviation spelled out"),
    # The six numbered inner/outer rows above change no answer *today*: `SdfBackend._OWN_NAMES`
    # keeps `ir1`, `id1`, `od1` and friends as upstream spells them, so the union of the public
    # spellings already holds them (PLAN B-P2). They stay because the CSG side really does make
    # this rename, and a table that only describes whichever backend is currently the more
    # literal one would answer differently for a reason that has nothing to do with the caller.
    "height": (("length",), "this port measures the axis of these by their length"),
    "length": (("height",), "this port measures the axis of these by their height"),
    "irounding": (("inner_rounding",), "the abbreviation spelled out"),
    "irounding1": (("inner_rounding1",), "the abbreviation spelled out"),
    "irounding2": (("inner_rounding2",), "the abbreviation spelled out"),
    "ichamfer": (("inner_chamfer",), "the abbreviation spelled out"),
    "ichamfer1": (("inner_chamfer1",), "the abbreviation spelled out"),
    "ichamfer2": (("inner_chamfer2",), "the abbreviation spelled out"),
    "orounding": (("rounding",), "the outer rounding is the unqualified one here"),
    "orounding1": (("rounding1",), "the outer rounding is the unqualified one here"),
    "orounding2": (("rounding2",), "the outer rounding is the unqualified one here"),
    "ochamfer": (("chamfer",), "the outer chamfer is the unqualified one here"),
    "ochamfer1": (("chamfer1",), "the outer chamfer is the unqualified one here"),
    "ochamfer2": (("chamfer2",), "the outer chamfer is the unqualified one here"),
    "h": (("height", "length"), "one dimension, named for what it measures"),
    "l": (("length", "height"), "one dimension, named for what it measures"),
    "ang": (("angle",), "the abbreviation spelled out"),
    "w": (("width",), "the abbreviation spelled out"),
    "chamfang": (("chamfer_angle",), "the abbreviation spelled out"),
    "chamfang1": (("chamfer_angle1",), "the abbreviation spelled out"),
    "chamfang2": (("chamfer_angle2",), "the abbreviation spelled out"),
    "cap_h": (("cap_height",), "the abbreviation spelled out"),
    "cp": (("center",), "the abbreviation spelled out"),
    "cw": (("clockwise",), "the abbreviation spelled out"),
    "ccw": (("counterclockwise",), "the abbreviation spelled out"),
    "circum": (("circumscribe",), "the abbreviation spelled out"),
    # Two spellings, because the port says which kind of thing is being excluded: `edge_profile`
    # takes `except_edges` and `corner_profile` takes `except_corners`. Reading the row as
    # `except_edges` alone reported `corner_profile(except=)` as a gap this port really has
    # (T165) -- the false-alarm direction, which is the one this table is allowed to err in.
    "except": (
        ("except_edges", "except_corners"),
        "`except` is a Python keyword, so this rename is forced; the port says which kind",
    ),
    "r_maj": (("major_radius",), "the abbreviation spelled out"),
    "r_min": (("minor_radius",), "the abbreviation spelled out"),
    "d_maj": (("major_diameter",), "the abbreviation spelled out"),
    "d_min": (("minor_diameter",), "the abbreviation spelled out"),
    "shoulder_r": (("shoulder_radius",), "the abbreviation spelled out"),
    "k": (("curvature",), "the acronym spelled out, as `rounding.py` documents it"),
    "n": (
        ("sides", "tips", "count", "steps", "num_sides"),
        "BOSL2's one `n` is several quantities; each shape names the one it counts",
    ),
    "w1": (("width1",), "the abbreviation spelled out"),
    "w2": (("width2",), "the abbreviation spelled out"),
}

#: Upstream argument -> why it has no pybosl2 counterpart anywhere, by construction rather than by
#: omission. These are not gaps and never will be, so they are excluded before the count rather
#: than carried as debt.
PLUMBING: dict[str, str] = {
    "convexity": "an OpenSCAD preview hint; it describes the renderer, not the solid",
    "debug": "an upstream development switch, not part of the shape",
    "debug_pos": "an upstream development switch, not part of the shape",
    "hide_debug": "an upstream development switch, not part of the shape",
    "show_stats": "an upstream development switch, not part of the shape",
    "show_box": "an upstream development switch, not part of the shape",
    "show_frameref": "an upstream development switch, not part of the shape",
    "p": "OpenSCAD has no methods, so an upstream function takes its subject as `p`",
    "pts": "OpenSCAD has no methods, so an upstream function takes its subject as `pts`",
}

#: "file.scad:name" -> {upstream argument: why it is not a gap}. One callable at a time, because
#: these reasons do not generalise: the same name is a rename on one constructor and a genuine
#: absence on the next.
#: Upstream callables this port ports under a different name. Without these the scan skips them
#: silently: it matches on the name, so a renamed callable is indistinguishable from an unported
#: one, while `_covgen.py` -- which answers "is it ported" per *file* -- calls its file ported. A
#: row here is read in both directions by
#: `tests/test_the_callables_the_scan_cannot_see.py`, because a wrong row hides a whole callable's
#: arguments rather than one of them.
PORTED_AS: dict[str, str] = {
    "masks.scad:mask2d_teardrop": "mask2d_tear",
}

#: Why each public upstream callable in a triaged file is not compared. A file triaged "argument
#: by argument" is only triaged across the callables the scan reaches, so for those three files
#: the unreached ones are listed rather than left to be inferred from the absence of a row.
SKIPPED_NOTES: dict[str, str] = {
    "masks.scad:chamfer_corner_mask": "not ported -- the corner cutters have no equivalent here.",
    "masks.scad:chamfer_cylinder_mask": "not ported -- the cylinder-rim cutters have no equivalent here.",
    "masks.scad:corner_mask": (
        "not ported -- the attachment operator that sweeps a corner cutter, as `edge_mask` does for edges."
    ),
    "masks.scad:face_mask": "not ported -- the attachment operator for a face cutter.",
    "masks.scad:mask2d_dovetail": "not ported.",
    "masks.scad:mask2d_ogee": "not ported.",
    "masks.scad:mask2d_rabbet": "not ported.",
    "masks.scad:mask2d_smooth": "not ported.",
    "masks.scad:polygon_edge_mask": "not ported.",
    "masks.scad:rounding_angled_corner_mask": "deprecated upstream, which forwards it to `rounding_corner_mask`.",
    "masks.scad:rounding_angled_edge_mask": "deprecated upstream, which forwards it to `rounding_edge_mask`.",
    "masks.scad:rounding_corner_mask": "not ported -- the corner cutters have no equivalent here.",
    "masks.scad:rounding_cylinder_mask": "not ported -- the cylinder-rim cutters have no equivalent here.",
    "masks.scad:rounding_hole_mask": "not ported.",
    "masks.scad:teardrop_corner_mask": "not ported -- the corner cutters have no equivalent here.",
    "masks.scad:teardrop_edge_mask": (
        "not ported -- the overhang-limited edge cutter, which is `rounding_edge_mask` with a teardrop profile."
    ),
    "shapes2d.scad:gs_get_tangent_R": "an upstream helper for `squircle`, not part of its public vocabulary.",
    "shapes2d.scad:semicircle": "not ported.",
    "shapes2d.scad:squircle_radius_se": "an upstream helper for `squircle`, not part of its public vocabulary.",
    "shapes3d.scad:hemicyl": "not ported.",
}

RECORDED: dict[str, dict[str, str]] = {
    "shapes2d.scad:egg": {
        "R": "the blending arc's radius, which this port calls `arc_radius`",
        "D": "the blending arc's diameter, which this port calls `arc_diameter`",
    },
    "shapes2d.scad:ring": {
        "cp": "`ring` reaches its arc through `circle`'s own three-point form here",
        "points": "the three-point arc form lives on `arc`, which `ring` is built from",
        "corner": "the corner form lives on `arc`, which `ring` is built from",
        "width": "the chord form lives on `arc`, which `ring` is built from",
        "thickness": "the chord form lives on `arc`, which `ring` is built from",
        "start": "the chord form lives on `arc`, which `ring` is built from",
        "long": "the chord form lives on `arc`, which `ring` is built from",
        "full": "`full=false` is the arc form; `ring` here is the closed ring",
        "cw": "the chord form lives on `arc`, which `ring` is built from",
        "ccw": "the chord form lives on `arc`, which `ring` is built from",
    },
    "shapes3d.scad:textured_tile": {
        "anchor": "`textured_tile` is reached through `cuboid(texture=)` here, which anchors",
        "spin": "`textured_tile` is reached through `cuboid(texture=)` here, which spins",
        "orient": "`textured_tile` is reached through `cuboid(texture=)` here, which orients",
        "atype": "`textured_tile` is reached through `cuboid(texture=)` here",
        "diff": "upstream's tag plumbing; this port composes with `difference()`",
    },
    "shapes3d.scad:plot3d": {
        "anchor": "the plot helpers return a VNF here, and a VNF is anchored by the shape it builds",
        "spin": "the plot helpers return a VNF here, and a VNF is spun by the shape it builds",
        "orient": "the plot helpers return a VNF here",
        "atype": "the plot helpers return a VNF here",
        "cp": "the plot helpers return a VNF here",
    },
    "shapes3d.scad:plot_revolution": {
        "anchor": "the plot helpers return a VNF here, and a VNF is anchored by the shape it builds",
        "spin": "the plot helpers return a VNF here, and a VNF is spun by the shape it builds",
        "orient": "the plot helpers return a VNF here",
        "atype": "the plot helpers return a VNF here",
        "cp": "the plot helpers return a VNF here",
    },
}


#: "file.scad:name" -> what the arguments the scan reports for it would take. One entry per
#: triaged callable, read against the upstream source rather than guessed from the names: a note
#: is the difference between a measured gap and a number.
GAP_NOTES: dict[str, str] = {
    "masks.scad:corner_profile": (
        "`axis`, which turns the corner cutter so the 2-D profile is read in the X or Y corner "
        "rather than the Z one. This port's corner cutter is built in Z and mirrored into the "
        "eight corners."
    ),
    "masks.scad:edge_profile": (
        "`excess`, how far the swept mask runs past each end of the edge so the cut clears the "
        "neighbouring faces. This port sweeps `size[axis] + 0.1` -- upstream's own figure to "
        "within a factor of five, but a constant in the body where upstream has an argument."
    ),
    "masks.scad:edge_profile_asym": (
        "what makes an *asymmetric* profile work: `flip`, which turns the profile the other way "
        'round on an edge, `corner_type` (`"none"`, `"chamfer"`, `"round"`), which says what '
        "to build where two of them meet, the `size` that patch is cut from, and `excess`."
    ),
    "masks.scad:face_profile": (
        "`excess`, as `edge_profile` above -- it forwards to it -- and `axis`, which it forwards to `corner_profile`."
    ),
    "masks.scad:mask2d_teardrop": (
        "the whole 2-D mask family's `inset`, `mask_angle`, `flat_top` and `excess`, the `angle` "
        "of the teardrop's flat, and the `d`/`h`/`height`/`cut`/`joint` spellings of its one "
        "dimension. **None of these had ever been compared**: upstream is `mask2d_teardrop` and "
        "this port spells it `mask2d_tear`, so the scan skipped the name exactly as it skips a "
        "name nobody ported (T169). The port also declares a `maxgap` that BOSL2 has nowhere, "
        "documented as unused and discarded in the body."
    ),
    "masks.scad:mask2d_cove": (
        "`bulge`, which lifts the scoop off the circular arc onto one through a point that far "
        "off the chord, `quarter_round`, which cuts the corner square instead, and the `h`/"
        "`height` spelling of its dimension. `d`, `inset`, `mask_angle` and `flat_top` were on "
        "this row until T167."
    ),
    "masks.scad:mask2d_roundover": (
        "the other three spellings of the one dimension (`cut`, `joint` and `h`/`height`), "
        "`clip_angle`, which cuts the arc flat before its tangent, and `quarter_round`, which "
        "uses a quarter circle of the given radius whatever the mask angle. `mask_angle` and "
        "`flat_top` were on this row until T166."
    ),
    "masks.scad:rounding_edge_mask": (
        "the `rounding`/`chamfer` family, which treats the two *ends* of the cutter so a mask can "
        "be blended into the face it stops at. `ang` was on this row until T166, which built it "
        "along with the anchor table that depends on it."
    ),
    "shapes2d.scad:glued_circles": (
        "two *different* circle radii, and the blend controls `bulge`, `blendR`/`blendD` and "
        "`width` that shape the join. This port glues two circles of one radius."
    ),
    "shapes2d.scad:polygon": (
        "`paths`, which draws several outlines as one polygon with the even-odd rule. A "
        ":class:`~pybosl2.regions.Region` is how this port holds that, and `polygon` takes one "
        "outline."
    ),
    "shapes2d.scad:rect": ("`corner_flip`, which mirrors the rounding or chamfer of alternate corners outward."),
    "shapes2d.scad:teardrop2d": (
        "`bot_corner`, which flattens the bottom of the circle as the top is already flattened."
    ),
    "shapes2d.scad:trapezoid": (
        "`atype`, the box-or-perimeter anchor vocabulary. `rect` and `squircle` both have it here "
        "(T160); the trapezoid is the third of BOSL2's shapes that offers it and the one left."
    ),
    "shapes3d.scad:cuboid": (
        "`clip_angle`, which cuts the teardrop flat at a given angle instead of at its tangent "
        "-- the same argument `cyl` has here and this does not -- and `extra`, which lengthens "
        "the teardrop past the face it is cut into."
    ),
    "shapes3d.scad:surface": (
        "the OpenSCAD `surface()` builtin's own arguments: a height-map `file` to read, the "
        "`center` flag and `invert`. This port builds a surface from a callable or an array "
        "rather than from a file on disk."
    ),
    "shapes3d.scad:cyl": "`style`, which picks the triangulation of the generated VNF.",
    "shapes3d.scad:xcyl": "`style`, which picks the triangulation of the generated VNF.",
    "shapes3d.scad:ycyl": "`style`, which picks the triangulation of the generated VNF.",
    "shapes3d.scad:zcyl": "`style`, which picks the triangulation of the generated VNF.",
    "shapes3d.scad:fillet": (
        "the `rounding`/`chamfer` family, as `rounding_edge_mask` above: this forwards to it, so "
        "the two gaps are one gap. The attachment arguments were the other half of this row "
        "until T165 gave the mask family all three."
    ),
    "shapes3d.scad:onion": "`realign`, the half-step turn of the facets T162 built for `ellipse`.",
    "shapes3d.scad:path_text": (
        "`valign`, and the reason is specific rather than an omission (T163): upstream's is a "
        'number *or* a keyword with an optional numeric suffix (`"ycenter-2"`), it computes a '
        '`vadjustment` from the font\'s ascent and descent, and it asserts `valign=="baseline"` '
        "unless `textmetrics` is available -- a vocabulary with a host dependency, not a "
        "forwarded argument."
    ),
    "shapes3d.scad:plot_revolution": (
        "`arclength`, which parametrises the profile by arc length rather than by its own "
        "variable, and `reverse`, which turns the surface inside out."
    ),
    "shapes3d.scad:prismoid": (
        "`xang` and `yang`, which size the top face from the angles of the sides instead of from "
        '`size2`. One of the two may be `undef`, which upstream reads as "that axis is vertical".'
    ),
    "shapes3d.scad:regular_prism": (
        "the tapered prism: per-end inner and outer radii and diameters, per-end side lengths, a "
        "cone `ang`, the chamfer angles, teardrop and clip-angle shaping, the from-the-end "
        "chamfers, the texture family and the VNF `style`. This port builds the prism of one "
        "radius pair, and `cyl` is where the tapering arguments live."
    ),
    "shapes3d.scad:spheroid": (
        "`style`, the triangulation of the generated VNF, and `dual`, which builds the dual of "
        "the icosahedral tessellation."
    ),
    "shapes3d.scad:teardrop": (
        "`bot_corner`, `bot_corner1` and `bot_corner2`, which flatten the bottom of the "
        "cylinder's circles as `cap_h` already flattens the top."
    ),
    "shapes3d.scad:textured_tile": (
        "the tile shapes that are not a square: a separate `ysize`, the trapezoid widths `w1`/"
        "`w2` and angle `ang`, a `shift`, and a depth. This port's `textured_tile` is square."
    ),
    "shapes3d.scad:tube": (
        "the inner edge treatments per end (`rect_tube` has them and `tube` does not), teardrop "
        "and clip-angle shaping, an axial `shift`, a separate facet count for the inner wall "
        "(`ifn`, `rounding_fn`), and the circumscribed form."
    ),
}

# ── parsing the upstream headers ────────────────────────────────────────────────────────────────

# Anchored at column 0 on purpose. BOSL2 declares local helpers *inside* module bodies --
# `rounding_edge_mask` alone has `make_path` and `getarc` -- and an indented match counted
# those as upstream callables, inflating the denominator by 51 across the 56 files.
_HEADER = re.compile(r"^(?:module|function)[ \t]+([A-Za-z_]\w*)[ \t]*\(", re.M)
_ARG = re.compile(r"\$?[A-Za-z_]\w*")


def _strip_comments(text: str) -> str:
    """Remove ``/* */`` and ``//`` comments, so a commented-out argument is not read as one."""
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", text, flags=re.S))


def _balanced(text: str, open_at: int) -> str:
    """Return the text between the bracket at *open_at* and its match."""
    depth = 0
    for i in range(open_at, len(text)):
        if text[i] in "([{":
            depth += 1
        elif text[i] in ")]}":
            depth -= 1
            if depth == 0:
                return text[open_at + 1 : i]
    return ""


def _top_level_commas(text: str) -> list[str]:
    """Split on the commas that are not inside a bracket or a string."""
    out: list[str] = []
    depth, in_string, start = 0, False, 0
    for i, char in enumerate(text):
        if in_string:
            in_string = char != '"'
        elif char == '"':
            in_string = True
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            out.append(text[start:i])
            start = i + 1
    out.append(text[start:])
    return [piece for piece in out if piece.strip()]


def parse_scad(text: str) -> dict[str, list[str]]:
    """Return ``{callable name: argument names}`` for one ``.scad`` file's headers.

    A name declared as both a module and a function -- which is most of BOSL2's shapes -- gets the
    union of the two, in first-seen order, because a caller of this port cannot tell which of the
    two upstream spellings it is standing in for.

    Args:
        text: the contents of a BOSL2 ``.scad`` file.

    Returns:
        Each declared name mapped to the arguments its header names, ``$``-prefixed special
        variables included and spelled as upstream spells them.
    """
    clean = _strip_comments(text)
    found: dict[str, list[str]] = {}
    for match in _HEADER.finditer(clean):
        args = found.setdefault(match.group(1), [])
        for piece in _top_level_commas(_balanced(clean, match.end() - 1)):
            name = piece.split("=")[0].strip()
            if _ARG.fullmatch(name) and name not in args:
                args.append(name)
    return found


def upstream() -> dict[str, dict[str, list[str]]]:
    """Return the committed fixture's ``{file: {callable: arguments}}``, checking its pin."""
    data = json.loads(SIGNATURES.read_text())
    if data["tree"] != BOSL2_TREE:
        raise SystemExit(f"{SIGNATURES.name} is pinned to {data['tree'][:12]}, _covgen.py to {BOSL2_TREE[:12]}")
    files: dict[str, dict[str, list[str]]] = data["files"]
    return files


# ── the port side ───────────────────────────────────────────────────────────────────────────────


def _parameters(obj: object) -> frozenset[str]:
    try:
        return frozenset(inspect.signature(obj).parameters)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return frozenset()


def port_signatures() -> dict[str, frozenset[str]]:
    """Return ``{name: every parameter any public pybosl2 callable of that name accepts}``.

    The union is deliberate, and it is the generous direction: SPEC-B-9 makes the facade the union
    of what the backends build, so an argument reachable through *any* spelling of a shape is
    reachable. Which backend has it is SPEC-PAR-4's question and `tests/test_option_parity.py`'s
    instrument; this one asks only whether the argument exists at all.

    Returns:
        One entry per public callable name -- module-level functions and the public methods of
        public classes -- mapped to the union of their parameter names, ``self`` excluded.
    """
    import pybosl2

    found: dict[str, set[str]] = {}
    walked = pkgutil.walk_packages(pybosl2.__path__, "pybosl2.")
    modules = ["pybosl2"] + [info.name for info in walked]
    for name in modules:
        try:
            module = importlib.import_module(name)
        except Exception:  # an optional backend that will not import is not a gap
            continue
        for attr, obj in vars(module).items():
            if attr.startswith("_"):
                continue
            if inspect.isfunction(obj):
                found.setdefault(attr, set()).update(_parameters(obj))
            elif inspect.isclass(obj):
                for member, value in vars(obj).items():
                    if not member.startswith("_") and inspect.isfunction(value):
                        found.setdefault(member, set()).update(_parameters(value) - {"self"})
    return {name: frozenset(params) for name, params in found.items()}


# ── the scan ────────────────────────────────────────────────────────────────────────────────────


def _reachable(arg: str, have: frozenset[str], key: str) -> bool:
    """Return whether *arg* is reachable under some recorded name, or recorded as not a gap."""
    if arg in have or arg.startswith("_") or arg in PLUMBING:
        return True
    if arg in RECORDED.get(key, {}):
        return True
    if arg.startswith("tex_") and "texture" in have:
        return True  # the texture arguments travel as one spec object (SPEC-G-1)
    return any(spelling in have for spelling in EXPANSIONS.get(arg, ((), ""))[0])


def _port_name(scad: str, name: str, port: "dict[str, frozenset[str]]") -> str | None:
    """Return the pybosl2 callable standing in for upstream *name*, or None if there is none.

    Upstream's own name first; then `PORTED_AS`, for the callables this port renamed. Matching on
    the name alone is what let `mask2d_teardrop` sit unexamined: the port has it as `mask2d_tear`,
    so the scan skipped it exactly as it skips a name nobody ported, and its thirteen arguments
    were never compared with anything.

    Args:
        scad: the upstream file's name.
        name: the upstream callable's name.
        port: this port's signatures, by callable name.

    Returns:
        The pybosl2 name to compare against, or None.

    """
    if name in port:
        return name
    renamed = PORTED_AS.get(f"{scad}:{name}")
    return renamed if renamed is not None and renamed in port else None


def residue() -> dict[str, list[str]]:
    """Return ``{"file.scad:name": arguments upstream declares and this port cannot be given}``.

    Only names this port has a callable for are compared -- under upstream's own name or under
    `PORTED_AS`. Whether a *name* is ported at all is `_covgen.py`'s question, and answering both
    here would let a wholly unported file swamp the figure that matters; `skipped()` names the
    ones this leaves out, for the files that claim to be triaged.

    Returns:
        One entry per upstream callable with at least one unreachable argument, its arguments in
        upstream's own declaration order. Callables with none are absent rather than empty.
    """
    port = port_signatures()
    out: dict[str, list[str]] = {}
    for scad, callables in sorted(upstream().items()):
        for name, args in sorted(callables.items()):
            ours = _port_name(scad, name, port)
            if ours is None:
                continue
            key = f"{scad}:{name}"
            missing = [a for a in args if not _reachable(a.lstrip("$"), port[ours], key)]
            if missing:
                out[key] = missing
    return out


def skipped() -> dict[str, list[str]]:
    """Return ``{"file.scad": public callables the scan does not compare}`` for the triaged files.

    The page has always said that whether a name is ported is the coverage table's question. That
    table answers it one *file* at a time, so for a file it calls ported nothing said which of its
    callables were -- and `masks.scad` is "ported" with 17 of its 27 public callables uncompared.
    This is that list, so the triage claim is bounded by something published rather than by
    inference from a missing row.

    Returns:
        One entry per triaged file, its uncompared public callables in upstream's own order.

    """
    port = port_signatures()
    out: dict[str, list[str]] = {}
    for scad in TRIAGED:
        names = [
            name
            for name in sorted(upstream().get(scad, {}))
            if not name.startswith("_") and _port_name(scad, name, port) is None
        ]
        if names:
            out[scad] = names
    return out


def compared() -> int:
    """Return how many upstream callables the scan actually compares, for a vacuity check."""
    port = port_signatures()
    return sum(
        1 for scad, callables in upstream().items() for name in callables if _port_name(scad, name, port) is not None
    )


# ── the page ────────────────────────────────────────────────────────────────────────────────────

_PAGE = """BOSL2 argument coverage
=======================

.. This page is generated by docs/_argcovgen.py -- edit that, not this file.

:doc:`The coverage table <bosl2_coverage>` answers the parity question one upstream *file* at a
time. An argument is invisible at that granularity, and twice in a row an argument turned out to
be where the gap was: BOSL2's ``ellipse`` defaults ``realign`` to an expression rather than to
``false`` (T162), and ``text()`` and ``text3d()`` both take an ``em`` that none of this port's six
text constructors did (T163). Both were found by reading the ``.scad`` source by hand. This page is
that reading, mechanised: every argument BOSL2's own ``module`` and ``function`` headers declare,
against the pybosl2 callable of the same name.

The third one the scan found itself: all twenty of BOSL2's mask constructors take ``anchor`` and
``spin``, and the twelve three-dimensional ones take ``orient``, while not one of this port's nine took
any of the three -- so the whole family could only be placed by transforming it afterwards (T165).
A gap that uniform is exactly what a file-level table cannot show: ``masks.scad`` has been ported
for releases, module for module. Reading that file for the triage also turned up the next one:
BOSL2 rounds an edge of *any* angle, and this port built the right-angled cutter and refused the
rest by name (T166), on the roundover first and then on the cove and the chamfer (T167). Doing so
falsified two of this page's own rename rows, which had been true: ``mask2d_chamfer``'s ``w`` and
``h`` are the slanted face's run and rise, equal to the two set-backs only at a right angle, so a
scan that matched them by name counted four arguments reachable that were not (T168).

Matching by name is also how a whole callable went unexamined. This port spells upstream's
``mask2d_teardrop`` as ``mask2d_tear``, so the scan skipped that name exactly as it skips a name
nobody ported, while :doc:`the coverage table <bosl2_coverage>` -- which answers "is it ported"
one *file* at a time -- called ``masks.scad`` ported. Nothing was wrong in either instrument and
nothing joined them up, so **thirteen arguments had never been compared with anything** (T169).
The rename table below closes that case; the callables the scan still does not reach are listed at
the foot of this page rather than left to be inferred. T169 also anchored the header pattern at
column 0: it had matched any indentation, so the local helpers BOSL2 declares *inside* module
bodies counted as upstream callables, 51 of them across the 56 files.

Checked against BOSL2 **{version}** (tree ``{tree}``). {callables} upstream callables carry
{args} arguments between them; {compared} of those names exist in pybosl2 and are compared here,
and **{reachable} of their {in_scope} arguments can be given**, by upstream's own name or by the
name this port spells it with.

What the scan does not claim:

* **Whether a name is ported at all** is the coverage table's question. A wholly unported file
  would swamp this figure, so a name pybosl2 does not have is not counted here.
* **Which backend has the argument** is backend parity's question (SPEC PAR-4), measured by
  ``tests/test_option_parity.py``. This scan reads the union of every public spelling, because
  SPEC B-9 makes the facade the union of what the backends build.
* **That an accepted argument does something.** A signature scan cannot see a dropped argument;
  that is what ``tests/test_a_declared_option_does_something.py`` is for.

Names that differ
-----------------

BOSL2 writes OpenSCAD's abbreviations, because OpenSCAD has no keyword-only arguments and every
call site is positional. This port spells them out, so these are the same argument under two
names, not {count} missing features:

.. list-table::
   :header-rows: 1
   :widths: 14 30 56

   * - BOSL2
     - pybosl2
     - Why the names differ
{renames}
Arguments with no pybosl2 spelling
----------------------------------

{triage}

.. list-table::
   :header-rows: 1
   :widths: 22 30 48

   * - Upstream callable
     - Arguments that cannot be given
     - What they would take
{gaps}
Callables the scan does not compare
-----------------------------------

A file triaged argument by argument is only triaged across the callables this scan *reaches*, and
it reaches a callable by name. Above, ``masks.scad`` is described as ported module for module; it
has {skipped_count} public callables that nothing here compares, and until T169 one of them was
ported all along -- upstream's ``mask2d_teardrop`` is this port's ``mask2d_tear``, so the scan
skipped the name exactly as it skips a name nobody ported, and its thirteen arguments had never
been measured against anything. That one is compared now, through the rename table; the rest are
listed, so the triage claim is bounded by something published rather than by the absence of a row.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Upstream callable
     - Why it is not compared
{skipped}"""


def _rename_rows() -> str:
    out = []
    for name in sorted(EXPANSIONS):
        spellings, why = EXPANSIONS[name]
        ours = " or ".join(f"``{s}``" for s in spellings)
        out.append(f"   * - ``{name}``\n     - {ours}\n     - {why}\n")
    return "".join(out)


def _gap_rows(found: dict[str, list[str]]) -> str:
    out = []
    for key in sorted(found):
        args = ", ".join(f"``{a}``" for a in found[key])
        note = GAP_NOTES.get(key, "not yet read against the source" if key.split(":")[0] not in TRIAGED else "")
        out.append(f"   * - ``{key}``\n     - {args}\n     - {note}\n")
    return "".join(out)


def _skipped_rows() -> str:
    out = []
    for scad, names in skipped().items():
        for name in names:
            key = f"{scad}:{name}"
            note = SKIPPED_NOTES.get(key, "not read against the source yet.")
            out.append(f"   * - ``{key}``\n     - {note}\n")
    return "".join(out)


def _triage_note(found: dict[str, list[str]]) -> str:
    done = sum(len(v) for k, v in found.items() if k.split(":")[0] in TRIAGED)
    rest = sum(len(v) for k, v in found.items() if k.split(":")[0] not in TRIAGED)
    files = ", ".join(f"``{f}``" for f in TRIAGED)
    return (
        f"{files} are triaged argument by argument: each of the {done} below is a feature this port\n"
        f"does not have yet, and the task log says so. The other {rest} are measured and not yet\n"
        f"read -- a renaming this table does not know about looks exactly like a gap, so the figure\n"
        f"is an upper bound until each row has been read against the source."
    )


def render() -> str:
    """Return the reStructuredText for the argument-coverage page."""
    files = upstream()
    port = port_signatures()
    callables = sum(len(c) for c in files.values())
    args = sum(len(a) for c in files.values() for a in c.values())
    # `_port_name`, not `n in port`: a renamed callable's arguments are in scope exactly when
    # `residue()` compares them, or its gaps come off a total that never counted them.
    in_scope = sum(len(a) for scad, c in files.items() for n, a in c.items() if _port_name(scad, n, port) is not None)
    found = residue()
    return _PAGE.format(
        version=BOSL2_VERSION,
        tree=BOSL2_TREE[:12],
        callables=callables,
        args=args,
        compared=compared(),
        in_scope=in_scope,
        reachable=in_scope - sum(len(v) for v in found.values()),
        count=len(EXPANSIONS),
        renames=_rename_rows(),
        triage=_triage_note(found),
        gaps=_gap_rows(found),
        skipped=_skipped_rows(),
        skipped_count=sum(len(v) for v in skipped().values()),
    )


def refresh() -> int:
    """Re-read the pinned BOSL2 tree and rewrite the committed fixture."""
    import subprocess
    import tarfile
    import tempfile

    url = f"https://codeload.github.com/BelfrySCAD/BOSL2/tar.gz/{BOSL2_TREE}"
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "bosl2.tar.gz"
        # curl, not urllib: this interpreter has no CA bundle configured, as `_covgen.py` records.
        subprocess.run(["curl", "-fsSL", "--max-time", "120", "-o", str(archive), url], check=True)
        with tarfile.open(archive) as tar:
            # PEP 706's filter, which needs 3.11.4 or newer. This is a maintenance path that
            # wants the network, so it never runs in CI or in the suite; the fixture it writes is
            # what both of those read.
            tar.extractall(tmp, filter="data")
        roots = [p for p in Path(tmp).iterdir() if p.is_dir()]
        files = {p.name: parse_scad(p.read_text(errors="replace")) for p in sorted(roots[0].glob("*.scad"))}
    unknown = sorted(set(files) - set(COVERAGE))
    if unknown:
        print("not in _covgen.COVERAGE (add them there first):", ", ".join(unknown))
        return 1
    body = {"version": BOSL2_VERSION, "tree": BOSL2_TREE, "files": files}
    SIGNATURES.write_text(json.dumps(body, indent=1, sort_keys=True) + "\n")
    print(f"wrote {SIGNATURES} -- {len(files)} files, {sum(len(c) for c in files.values())} callables")
    return 0


def main() -> int:
    """Write the page; with ``--refresh``, first re-read the upstream sources."""
    if "--refresh" in sys.argv and refresh():
        return 1
    target = Path(__file__).resolve().parent / "bosl2_arguments.rst"
    target.write_text(render())
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
