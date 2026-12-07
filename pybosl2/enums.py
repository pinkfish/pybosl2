# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# DocCategory: Foundational
# LibFile: pybosl2/enums.py
# FileSummary: Strongly-typed enums for pybosl2.
# FileGroup: BOSL2

"""Strongly-typed enums for pybosl2."""

from enum import StrEnum


class Gender(StrEnum):
    """Part gender for dovetail joints."""

    MALE = "male"
    FEMALE = "female"


class AttachTag(StrEnum):
    """Attachment tags for boolean resolution.

    These values determine how attached shapes are combined with their parent
    shape during realization (e.g. keep/remove/intersect).
    """

    KEEP = "keep"
    REMOVE = "remove"
    INTERSECT = "intersect"


class EdgeTreatmentKind(StrEnum):
    """What an edge treatment does to an edge: round it, chamfer it, or leave it sharp.

    The two are mutually exclusive on one edge, which is why they are members of one enum rather
    than two independent sizes (SPEC G-1, G-7).
    """

    NONE = "none"
    ROUNDING = "rounding"
    CHAMFER = "chamfer"


class RoundingMethod(StrEnum):
    """Corner-rounding strategy for :func:`round_corners` and :func:`smooth_path`."""

    CIRCLE = "circle"
    SMOOTH = "smooth"
    CHAMFER = "chamfer"


class VNFStyle(StrEnum):
    """Quad-subdivision style for :func:`vnf_vertex_array` and related functions."""

    DEFAULT = "default"
    ALT = "alt"
    MIN_EDGE = "min_edge"
    MIN_AREA = "min_area"
    CONVEX = "convex"
    CONCAVE = "concave"
    QUINCUNX = "quincunx"
    QUAD = "quad"
    FLIP1 = "flip1"
    FLIP2 = "flip2"


class SweepMethod(StrEnum):
    """Cross-section orientation method for :func:`path_sweep`."""

    INCREMENTAL = "incremental"
    MANUAL = "manual"
    NATURAL = "natural"


class SkinMethod(StrEnum):
    """Vertex-connection method for :func:`skin` / :meth:`VNF.from_skin`."""

    DIRECT = "direct"
    REINDEX = "reindex"


class PartitionCutType(StrEnum):
    """Cut profile style for :func:`partition` and :func:`partition_mask`.

    One enum, two vocabularies. ``square``, ``triangle``, ``halfsine`` and ``semicircle`` are
    *section* profiles, used in a :func:`partition_path` descriptor; they have no tiling form, so
    they cannot be repeated along a cut and refuse as ``cutpath=``. The other eight tile.
    """

    FLAT = "flat"
    SAWTOOTH = "sawtooth"
    SINEWAVE = "sinewave"
    COMB = "comb"
    FINGER = "finger"
    DOVETAIL = "dovetail"
    HAMMERHEAD = "hammerhead"
    JIGSAW = "jigsaw"
    SQUARE = "square"
    TRIANGLE = "triangle"
    HALFSINE = "halfsine"
    SEMICIRCLE = "semicircle"


class Measure(StrEnum):
    """Rounding size specification for :func:`round_corners`."""

    RADIUS = "radius"
    CUT = "cut"
    JOINT = "joint"
    WIDTH = "width"


class EdgeMode(StrEnum):
    """Edge-treatment mode for SDF primitives."""

    ROUND = "round"
    CHAMFER = "chamfer"


class HAlign(StrEnum):
    """Horizontal alignment of text against its origin (OpenSCAD ``halign``).

    A ``StrEnum``, so ``halign="center"`` still works and ``halign=HAlign.CENTER`` is what the
    signature asks for: enums replace magic strings (SPEC B2-2), and a misspelling is refused by
    name instead of silently aligning left.
    """

    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"


class VAlign(StrEnum):
    """Vertical alignment of text against its origin (OpenSCAD ``valign``).

    ``BASELINE`` is the typographic origin -- the line the letters sit on, with descenders below
    it -- and is what text defaults to. ``CENTER`` centres the em box, which is what a caller
    asking for centred text means.
    """

    TOP = "top"
    CENTER = "center"
    BASELINE = "baseline"
    BOTTOM = "bottom"


class TextAnchorType(StrEnum):
    """What a y-centred anchor means for 3-D text (BOSL2 ``text3d(atype=)``).

    BOSL2's own switch, and the reason `anchor=CENTER` alone does not centre text vertically:
    with ``BASELINE`` (the default, matching BOSL2) a zero Y anchor means *sit on the baseline*,
    so the letters stand above the origin. ``YCENTER`` makes it mean what it looks like.
    `text3d(center=True)` selects it, as BOSL2's `center=true` does.

    Distinct from the attachment ``AnchorType`` (hull/box/intersect), which answers a different
    question under the same BOSL2 parameter name.
    """

    BASELINE = "baseline"
    YCENTER = "ycenter"


class RectAnchorType(StrEnum):
    """What a rounded or chamfered rectangle anchors to (BOSL2 ``rect(atype=)``).

    ``BOX`` is the bounding box and ``PERIM`` the treated outline, and the two differ **at the
    four corner anchors**: a 20x10 rect rounded by 2 anchors its BACK_RIGHT corner 0.586mm in on
    each axis under ``PERIM``, on the middle of the corner's arc, where ``BOX`` puts it on the box
    corner the arc has cut away. An *edge* anchor is the same point under either, because a
    straight edge is at the box face -- which is what BOSL2 does, overriding only the corners.

    This docstring used to say the two differ at LEFT as well, by ``5 - rounding``. They did, and
    it was a defect rather than a meaning: the perimeter anchor read the hull of the treated
    outline, the 2-D hull had no tie-breaking, and the left edge's two tangent points tie for
    leftmost -- so it answered one of them instead of the middle (T159).

    A third meaning of BOSL2's ``atype`` parameter name, alongside :class:`TextAnchorType` and the
    attachment type, which is why each of the three is its own enum.
    """

    BOX = "box"
    PERIM = "perim"


class SamplingType(StrEnum):
    """Resampling strategy for :func:`skin` and related functions."""

    LENGTH = "length"
    SEGMENT = "segment"


class ResampleMethod(StrEnum):
    """Resampling method for :func:`rot_resample`."""

    LENGTH = "length"
    COUNT = "count"


class StaggerMode(StrEnum):
    """Stagger mode for :func:`grid_copies`."""

    NONE = "none"
    STANDARD = "standard"
    ALT = "alt"
