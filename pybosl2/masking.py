# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/masking.py
#    Pure-Python port of BOSL2's edge/corner/face profile masking system.
#    Cuts rounded/chamfered profiles along selected edges, corners, or whole
#    faces of a cuboid.  Only cuboid parents are supported; edge and corner
#    positioning is derived from first principles using the same offset vectors
#    as cuboid()'s own rounding.
#
# FileSummary: Masking
# DocCategory: Foundational
# FileGroup: BOSL2

"""Cut rounded edge/corner/face profiles into a cuboid (BOSL2 masks2d/masks3d)."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np

from pybosl2._anchoring import path_anchor_2d
from pybosl2._edges_lang import CORNER_OFFSETS, Anchor, EdgeAtom, _is_plain_vector
from pybosl2._native import native
from pybosl2.points import Point

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pybosl2._backend import Solid
    from pybosl2.path2d import Path2D
    from pybosl2.shapes3d.base import Bosl2Solid
    from pybosl2.vnf import VNF

from pybosl2._backend import current_backend
from pybosl2._helpers import AnchorType, law_of_sines, quantup
from pybosl2._helpers import anchor_vector as _anchor_vector
from pybosl2._helpers import frag_count as _frag_count
from pybosl2._helpers import pick_radius as _pick_radius
from pybosl2._helpers import polar_to_xy as _polar_to_xy
from pybosl2._helpers import scale_pair as _scale_pair
from pybosl2._helpers import unit as _unit
from pybosl2.exceptions import Bosl2ValueError, UnsupportedByBackendError

from ._edges_lang import EDGE_OFFSETS
from ._edges_lang import edges as resolve_edges
from .constants import CENTER
from .shapes3d.base import _anchor_offset_box3

__all__ = [
    "Mask2D",
    "Mask3D",
    "chamfer_edge_mask",
    "corner_profile",
    "edge_mask",
    "edge_profile",
    "face_profile",
    "mask2d_chamfer",
    "mask2d_cove",
    "mask2d_groove",
    "mask2d_roundover",
    "mask2d_step",
    "mask2d_tear",
    "mask3d_chamfer",
    "mask3d_groove",
    "mask3d_roundover",
    "rounding_edge_mask",
]

_ocube = native("cube")
_opolygon = native("polygon")
_osphere = native("sphere")


# ---------------------------------------------------------------------------
# Section: placing a mask (SPEC C-10, B2-1, G-1)
# ---------------------------------------------------------------------------
#
# All twenty of BOSL2's mask constructors end in `attachable(anchor, spin, ...)` -- the twelve
# three-dimensional ones with `orient` too -- and until T165 not one of this port's nine took any
# of the three: a mask was positioned
# only by the transform methods afterwards, so BOSL2's own documented spelling --
# `rounding_edge_mask(l=100, r=25, anchor=BOTTOM)` -- had no translation here. The two helpers
# below are the two shapes that `attachable` call takes in `masks.scad`:
#
#   * the 2-D profiles pass `two_d=true, path=path`, which is extent anchoring on the outline, and
#     `path_anchor_2d(..., HULL)` is already exactly that arithmetic (SPEC PAR-5, T159);
#   * the 3-D edge masks pass a *size* plus an `override` table, because the box they declare
#     (`[1, 1, length]` for `rounding_edge_mask`) is a placeholder -- the real anchor points depend
#     on the two radii. `_rounding_edge_anchor` is that table.


def _mask_corner(
    mask_angle: float,
    joint: float,
    inset: tuple[float, float],
    second: float | None = None,
) -> list[list[float]]:
    """Return the corner ``[on the second face, the vertex, on the first face]`` a 2-D mask fills.

    BOSL2's 2-D masks are documented against one frame: the corner at the origin, the first face
    along +X, and the second *mask_angle* degrees counterclockwise from it. At 90 degrees that is
    the +X/+Y quadrant every mask in this port used to assume.

    *joint* is how far along the first face the treatment meets it, and *second* how far along the
    other -- the same for a rounding or a cove, and two different numbers for a chamfer, which is
    the one treatment of the three whose two legs are independent. `inset` moves the whole corner
    out of the material: upstream's `_inset_corner`, whose `vertex` term is what makes an inset
    mask still meet both faces when they are not perpendicular.

    Where that distance comes from is the treatment's own business, and it differs:

    * a **roundover** meets each face at ``radius / tan(mask_angle / 2)``, the tangent distance,
      because its arc is tangent to both;
    * a **cove** meets each at ``radius``, because its arc is centred on the vertex itself;
    * a **chamfer** meets them at its two leg lengths, which the caller gives.

    Args:
        mask_angle: the angle between the two faces, in degrees.
        joint: the distance from the vertex to where the treatment meets the first face.
        inset: how far the corner is moved out of the material, ``(x, y)``.
        second: the same for the other face; *joint* when not given.

    Returns:
        The three points, in the order `arc(corner=...)` wants them.

    """
    rad = math.radians(mask_angle)
    far = joint if second is None else second
    # `inset.y/tan(mask_angle)` is zero at a right angle, which is why a hardcoded 90-degree mask
    # could add the inset to each axis independently and still be right.
    vx = inset[0] / math.sin(rad) + (inset[1] / math.tan(rad) if mask_angle != 90 else 0.0)
    vy = inset[1]
    return [
        [vx + far * math.cos(rad), vy + far * math.sin(rad)],
        [vx, vy],
        [vx + joint, vy],
    ]


def _mask_skirt(
    corner: list[list[float]],
    mask_angle: float,
    inset: tuple[float, float],
    excess: float,
    flat_top: bool,
) -> list[list[float]]:
    """Return the two points that carry a 2-D mask's flat sides past the faces it cuts.

    The *excess* skirt: upstream's `_inset_corner` returns these as its `outside` list, and they
    are the reason a mask boolean comes out clean instead of leaving a film on the surface. The
    first runs under the first face, the second past the second face -- or straight back, if
    *flat_top*, which is what lets masks of different angles meet at the same height.

    Args:
        corner: the three points from :func:`_mask_corner`.
        mask_angle: the angle between the two faces, in degrees.
        inset: how far the corner is moved out of the material, ``(x, y)``.
        excess: how far past each face the flat sides run.
        flat_top: cut the far side off square rather than following the second face.

    Returns:
        The two points, in path order.

    """
    rad = math.radians(mask_angle)
    under = [-excess / math.tan(rad / 2), -excess]
    if flat_top:
        past = [corner[0][0] - (excess + inset[0]) / math.sin(rad), corner[0][1]]
    else:
        out = _polar_to_xy(inset[0] + excess, 90 + mask_angle)
        past = [corner[0][0] + out[0], corner[0][1] + out[1]]
    return [under, past]


def _check_mask_angle(mask_angle: float, who: str, param: str = "mask_angle") -> None:
    """Raise unless *mask_angle* is an angle two faces can actually meet at.

    *param* is passed because the same limit is reached through three different spellings --
    `mask_angle` on the 2-D profiles, `angle` on the 3-D cutter and on `fillet` -- and a message
    naming an argument the caller did not write is a message they cannot act on (SPEC E-2).

    Args:
        mask_angle: the angle to check, in degrees.
        who: the caller's name, for the message.
        param: what that caller spells this argument.

    Raises:
        Bosl2ValueError: if the angle is not strictly between 0 and 180 (SPEC E-4).

    """
    if not 0 < mask_angle < 180:
        raise Bosl2ValueError(
            f"{who}: {param} must be between 0 and 180 degrees, got {mask_angle}. It is the angle "
            f"between the two faces meeting at the edge, so 0 and 180 are not edges."
        )


def _chamfer_leg_from_edge(known: float, edge: float, mask_angle: float, who: str, named: str) -> float:
    """Return a chamfer's other leg, given one leg and the length of the slant between them.

    The law of cosines, ``edge^2 = known^2 + leg^2 - 2*known*leg*cos(mask_angle)``, is a quadratic
    in the unknown leg, and upstream takes its **larger** real root: the smaller one is the chamfer
    that doubles back on the same slant length, which is the shape the fit check refuses anyway.

    Args:
        known: the leg the caller gave, along its own face.
        edge: the length of the chamfer's slanted face.
        mask_angle: the angle between the two faces, in degrees.
        who: the caller's name, for the message.
        named: what the caller spelled *known*, so the message names an argument they wrote.

    Returns:
        The other leg, measured along the other face.

    Raises:
        Bosl2ValueError: if no triangle closes on those two lengths (SPEC E-4).

    """
    rad = math.radians(mask_angle)
    # The slant cannot be shorter than the perpendicular distance from the far face to the known
    # leg's tip, or the two never meet. At a right angle that floor is the leg itself.
    floor = abs(known * math.sin(rad))
    if edge < floor:
        raise Bosl2ValueError(
            f"{who}: an edge of {edge} is too short to reach across a chamfer with {named} "
            f"{known} on an edge of mask_angle {mask_angle} -- it must be at least "
            f"{floor:.4f}. Lengthen edge, or shorten {named}."
        )
    leg = known * math.cos(rad) + math.sqrt(edge * edge - floor * floor)
    if not leg > 0:
        raise Bosl2ValueError(
            f"{who}: an edge of {edge} with {named} {known} closes no chamfer on an edge of "
            f"mask_angle {mask_angle} -- the other leg comes out {leg:.4f}, which is not a "
            f"length. Lengthen edge, or shorten {named}."
        )
    return leg


def _check_chamfer_dimensions(
    width: float | None,
    height: float | None,
    x: float | None,
    y: float | None,
    edge: float | None,
    angle: float | None,
    mask_angle: float,
    who: str,
) -> None:
    """Raise unless the dimensions given describe one chamfer, and a possible one.

    Upstream's own three checks: every length positive, neither of the two pairs that fix the same
    leg given twice over, and the slant's lean inside what the edge can hold.

    Args:
        width: the slant's horizontal run, or None.
        height: the slant's vertical rise, or None.
        x: the set-back along the first face, or None.
        y: the set-back along the second face, or None.
        edge: the slant's length, or None.
        angle: the slant's lean away from vertical, or None.
        mask_angle: the angle between the two faces, in degrees.
        who: the caller's name, for the messages.

    Raises:
        Bosl2ValueError: on a non-positive length, a doubly-fixed leg, or an impossible lean
            (SPEC E-4).

    """
    for name, value in (("width", width), ("height", height), ("x", x), ("y", y), ("edge", edge)):
        if value is not None and not value > 0:
            raise Bosl2ValueError(f"{who}: {name} must be positive, got {value}.")
    if height is not None and y is not None:
        raise Bosl2ValueError(
            f"{who}: give height or y, not both -- height is the slant's vertical rise and y its "
            f"set-back along the second face, so one fixes the other."
        )
    if width is not None and x is not None:
        raise Bosl2ValueError(
            f"{who}: give width or x, not both -- width is the slant's horizontal run and x its "
            f"set-back along the first face, so one fixes the other."
        )
    # Zero at and below a right angle, so this only ever bites on an obtuse edge -- the same
    # shape of guard as the fit check, and invisible for the same reason.
    if angle is not None and not angle > mask_angle - 90:
        raise Bosl2ValueError(
            f"{who}: angle must be greater than {mask_angle - 90} on an edge of mask_angle "
            f"{mask_angle}, got {angle} -- below that the chamfer leans past the face it is "
            f"cutting. Increase angle, or open out mask_angle."
        )


def _chamfer_legs_from_run(
    width: float,
    y: float | None,
    edge: float | None,
    angle: float | None,
    lean: float,
    mask_angle: float,
    who: str,
) -> tuple[float, float]:
    """Return the two set-backs of a chamfer whose slant runs *width* horizontally.

    Note what upstream does *not* do here: it resolves the second leg as ``width/tan(lean)``
    rather than from the triangle, so the default lean leaves the two set-backs **unequal** off a
    right angle -- unlike the `edge`-only spelling, which is symmetric at every angle. Replicated,
    not tidied.

    Args:
        width: the slant's horizontal run.
        y: the set-back along the second face, if the caller fixed it.
        edge: the slant's length, which this spelling cannot take as well.
        angle: the lean the caller gave, used only to detect a conflict with *y*.
        lean: the lean to use, in radians, already defaulted to half the mask angle.
        mask_angle: the angle between the two faces, in degrees.
        who: the caller's name, for the messages.

    Returns:
        The two set-backs, ``(along the first face, along the second face)``.

    Raises:
        Bosl2ValueError: if *edge* is given too, or if *y* and *angle* both fix the second leg.

    """
    if edge is not None:
        raise Bosl2ValueError(
            f"{who}: give width or edge, not both -- width is the slant's horizontal run and edge "
            f"its whole length, so one fixes the other once the angle is known."
        )
    if y is not None and angle is not None:
        raise Bosl2ValueError(
            f"{who}: width, and then both y (or height) and angle, over-determine the chamfer. Drop one of y and angle."
        )
    far = y if y is not None else width / math.tan(lean)
    return width + far * math.cos(math.radians(mask_angle)), far


def _chamfer_legs(
    width: float | None,
    height: float | None,
    x: float | None,
    y: float | None,
    edge: float | None,
    angle: float | None,
    mask_angle: float,
    who: str,
) -> tuple[float, float]:
    """Return a chamfer's two set-backs from whichever of upstream's six spellings was given.

    The six are **four** quantities rather than two under two names apiece, an identity that holds
    only at a right angle: ``x``/``y`` are the set-backs along each face, ``width`` and ``height``
    the slanted face's run and rise (``x = width + y*cos(a)``, ``y = height/sin(a)``), ``edge`` its
    length and ``angle`` its lean from vertical, defaulting to ``mask_angle/2``.
    :meth:`Mask2D.chamfer` documents the table; this resolves it.

    Args:
        width: the slant's horizontal run, upstream's ``w``/``width``.
        height: the slant's vertical rise, upstream's ``h``/``height``.
        x: the set-back along the first face.
        y: the set-back along the second face.
        edge: the length of the slanted face.
        angle: the slant's lean away from vertical, in degrees.
        mask_angle: the angle between the two faces, in degrees.
        who: the caller's name, for the messages.

    Returns:
        The two set-backs, ``(along the first face, along the second face)``.

    Raises:
        Bosl2ValueError: if nothing was given, or if what was given over-determines the chamfer
            (SPEC E-4).

    """
    _check_chamfer_dimensions(width, height, x, y, edge, angle, mask_angle, who)
    lean = math.radians(angle if angle is not None else mask_angle / 2)
    degrees = math.degrees(lean)
    if height is not None:
        y = height / math.sin(math.radians(mask_angle))
    if width is not None:
        return _chamfer_legs_from_run(width, y, edge, angle, lean, mask_angle, who)
    if x is not None:
        if sum(value is not None for value in (y, edge, angle)) > 1:
            raise Bosl2ValueError(
                f"{who}: x fixes one leg, so give at most one of y (or height), edge and angle "
                f"to fix the other. Drop all but one."
            )
        if y is not None:
            return x, y
        if edge is not None:
            return x, _chamfer_leg_from_edge(x, edge, mask_angle, who, "x")
        return x, law_of_sines(x, 90 - mask_angle + degrees, 90 - degrees)
    if y is not None:
        if edge is not None and angle is not None:
            raise Bosl2ValueError(f"{who}: y fixes one leg, so give edge or angle to fix the other, not both.")
        if edge is not None:
            return _chamfer_leg_from_edge(y, edge, mask_angle, who, "y"), y
        return law_of_sines(y, 90 - degrees, 90 - mask_angle + degrees), y
    if edge is None:
        raise Bosl2ValueError(f"{who}: give one of width, height, x, y or edge to say how big the chamfer is.")
    return (
        law_of_sines(edge, mask_angle, 90 - mask_angle + degrees),
        law_of_sines(edge, mask_angle, 90 - degrees),
    )


def _check_teardrop_angle(angle: float, mask_angle: float, who: str) -> None:
    """Raise unless *angle* is an overhang a teardrop on this edge can actually have.

    Upstream's own two bounds, and they are exactly the condition that the point where the arc
    leans *angle* from vertical lies on the arc at all: at 90 the straight run would be horizontal
    and never reach the face, and at or below ``mask_angle - 90`` it leans past the face it is
    cutting. That lower bound is **negative on an acute edge**, so zero and negative angles are
    allowed there -- upstream documents both as examples -- and it only bites above 90 degrees.

    Args:
        angle: how far the cut may lean from vertical, in degrees.
        mask_angle: the angle between the two faces, in degrees.
        who: the caller's name, for the message.

    Raises:
        Bosl2ValueError: if *angle* is outside that range (SPEC E-4).

    """
    if not mask_angle - 90 < angle < 90:
        raise Bosl2ValueError(
            f"{who}: angle must be between {mask_angle - 90} and 90 degrees on an edge of "
            f"mask_angle {mask_angle}, got {angle}. It is how far the cut may lean from "
            f"vertical, so at 90 the straight run would be horizontal and never reach the face."
        )


def _teardrop_dimensions(
    radius: float | None,
    diameter: float | None,
    height: float | None,
    cut: float | None,
    joint: float | None,
    inset: tuple[float, float],
    mask_angle: float,
    flat_top: bool,
    who: str,
) -> tuple[float, float]:
    """Return a teardrop's ``(joint distance, arc radius)`` from whichever dimension was given.

    BOSL2 sizes this profile five ways, and they are all the *same* arc under different measures,
    so exactly one may be given (SPEC C-21):

    * ``radius``/``diameter`` -- the arc's own radius, as :meth:`Mask2D.roundover` takes it;
    * ``height`` -- how far up the second face the mask reaches;
    * ``joint`` -- how far along each face the arc meets it, the distance :func:`_mask_corner` wants;
    * ``cut`` -- how deep into the corner the arc bites, measured along the bisector.

    The two are related by ``radius = joint * tan(mask_angle / 2)``, the roundover's tangent
    relation, which is why `radius` and `joint` coincide only at a right angle.

    Args:
        radius: the arc's radius.
        diameter: twice that.
        height: how far up the second face the mask reaches.
        cut: how deep into the corner the arc bites, along the bisector.
        joint: how far along each face the arc meets it.
        inset: how far the corner is moved out of the material, ``(x, y)``.
        mask_angle: the angle between the two faces, in degrees.
        flat_top: whether the far side is cut off square, which moves what *height* measures.
        who: the caller's name, for the messages.

    Returns:
        The joint distance along each face, and the arc's radius.

    Raises:
        Bosl2ValueError: if none or more than one was given, or if it is not positive (SPEC E-4).

    """
    rad = _pick_radius(radius=radius, diameter=diameter)
    given = [(n, v) for n, v in (("radius", rad), ("height", height), ("cut", cut), ("joint", joint)) if v is not None]
    if not given:
        raise Bosl2ValueError(
            f"{who}: give one of radius, diameter, height, cut or joint to say how big the teardrop is."
        )
    if len(given) > 1:
        raise Bosl2ValueError(
            f"{who}: give one of radius, diameter, height, cut and joint, not "
            f"{' and '.join(n for n, _ in given)} -- each one fixes the same arc, so two of them "
            f"conflict. Drop all but one."
        )
    name, value = given[0]
    if not value > 0:
        raise Bosl2ValueError(f"{who}: {name} must be positive, got {value}.")
    rad_a = math.radians(mask_angle)
    half = math.tan(rad_a / 2)
    if height is not None:
        # `flat_top` squares the far side off, so the inset is taken out of the height before the
        # joint is measured -- upstream's own correction, and the only place the two differ.
        reach = height + inset[0] * math.cos(rad_a) if flat_top else height
        dist = reach / math.sin(rad_a)
        return dist, dist * half
    if rad is not None:
        return rad / half, rad
    if joint is not None:
        return joint, joint * half
    # The arc's nearest point to the vertex sits `radius/sin(mask_angle/2) - radius` from it, so
    # a cut of that depth comes from a radius of `cut / (1/sin(mask_angle/2) - 1)`.
    circle = value / (1.0 / math.sin(rad_a / 2) - 1.0)
    return circle / half, circle


def _check_clip_angle(clip_angle: float, mask_angle: float, quarter_round: bool, who: str) -> None:
    """Raise unless *clip_angle* is a lean the bottom of a rounding can actually be cut at.

    Upstream's own bound, and the teardrop's `angle` bound one profile over: the clip lands where
    the circle's own tangent leans *clip_angle* from vertical, and that point is on the arc only
    while the angle stays above ``mask_angle - 90``. 90 is the whole arc, unclipped, which is why
    this limit is closed at the top and the teardrop's is not -- a teardrop has to cut somewhere.

    `quarter_round` draws a quarter circle whatever the faces do, so its floor is 0 rather than
    ``mask_angle - 90``: the arc it clips always runs a full 90 degrees from vertical to
    horizontal, and the edge angle has stopped describing it.

    Args:
        clip_angle: how far the steepest remaining surface may lean from vertical, in degrees.
        mask_angle: the angle between the two faces, in degrees.
        quarter_round: whether the arc is a quarter circle independent of *mask_angle*.
        who: the caller's name, for the message.

    Raises:
        Bosl2ValueError: if *clip_angle* is outside that range (SPEC E-4).

    """
    floor = (90.0 if quarter_round else mask_angle) - 90.0
    if not floor < clip_angle <= 90.0:
        raise Bosl2ValueError(
            f"{who}: clip_angle must be above {floor} and at most 90 degrees, got {clip_angle}. "
            f"It is how far the rounding's steepest remaining surface leans from vertical, so 90 "
            f"leaves the whole arc and anything at or below {floor} would cut past the face."
        )


def _check_roundover_options(
    *,
    size: float | None,
    height: float | None,
    excess: float,
    mask_angle: float,
    quarter_round: bool,
    clip_angle: float | None,
    who: str,
) -> None:
    """Raise on the roundover options that are wrong before any geometry is worked out.

    Separated from :meth:`Mask2D.roundover` so the method stays one readable pass over the shape
    rather than half a page of guards (PLAN S-2). *size* is the radius or diameter if either was
    given, which is the only thing `quarter_round` cares about.

    `quarter_round` is the pair of refusals worth explaining. It draws a quarter circle of the
    given radius whatever the edge angle, so `cut` and `joint` -- which are measured from the
    corner along directions the quarter circle does not use -- cannot describe it, and `height`
    is already fixed at the radius. Upstream refuses the first of those and allows the second,
    where it then resolves the height through the *tangent* arc's relation: on a 135-degree edge
    that silently produces a mask 9.07 units tall when 2 was asked for, and on a 50-degree edge
    it fails inside `line_intersection` with an internal assertion. Neither is behaviour to
    replicate, so this refuses the combination and says which option to drop (SPEC E-4).

    Args:
        size: the radius, or the diameter, if either was given.
        height: how far up the second face the mask reaches, if it was given.
        excess: how far past each face the flat sides run.
        mask_angle: the angle between the two faces, in degrees.
        quarter_round: whether the arc is a quarter circle independent of *mask_angle*.
        clip_angle: how far the steepest remaining surface may lean from vertical, if given.
        who: the caller's name, for the messages.

    Raises:
        Bosl2ValueError: if *mask_angle*, *excess* or *clip_angle* is out of range, or if
            *quarter_round* was asked for without a radius or alongside a *height* (SPEC E-4).

    """
    _check_mask_angle(mask_angle, who)
    if excess < 0:
        raise Bosl2ValueError(f"{who}: excess must be non-negative, got {excess}.")
    if quarter_round and size is None:
        raise Bosl2ValueError(
            f"{who}: quarter_round needs radius or diameter -- it is a quarter circle of that "
            f"radius whatever the edge angle, so cut and joint do not describe it."
        )
    if quarter_round and height is not None:
        raise Bosl2ValueError(
            f"{who}: quarter_round already makes the mask one radius tall on every edge, so "
            f"height and quarter_round together over-determine it. Drop one -- height on its own "
            f"is the other way to match roundings across edges of different angle."
        )
    if clip_angle is not None:
        _check_clip_angle(clip_angle, mask_angle, quarter_round, who)


def _roundover_radius(
    radius: float | None, cut: float | None, joint: float | None, mask_angle: float, who: str
) -> float | None:
    """Return the arc radius a roundover's radius, cut or joint spelling asks for, or None.

    Three measures of one circle (SPEC C-21), so at most one may be given -- and none may be,
    because `height` is a fourth way to say it and `clip_angle` turns `height` and the radius into
    two sides of one relation rather than a conflict. Which is why this returns None instead of
    raising when nothing was given: whether that is an error is :func:`_roundover_dimensions`'s
    question, not this one's.

    Args:
        radius: the arc's radius, already resolved from the diameter spelling.
        cut: how deep into the corner the arc bites, along the bisector.
        joint: how far along each face the arc meets it.
        mask_angle: the angle between the two faces, in degrees.
        who: the caller's name, for the messages.

    Returns:
        The arc radius, or None when none of the three was given.

    Raises:
        Bosl2ValueError: if more than one was given, or if the one given is not positive (E-4).

    """
    given = [(n, v) for n, v in (("radius", radius), ("cut", cut), ("joint", joint)) if v is not None]
    if len(given) > 1:
        raise Bosl2ValueError(
            f"{who}: give one of radius, diameter, cut and joint, not "
            f"{' and '.join(n for n, _ in given)} -- each one fixes the same circle, so two of "
            f"them conflict. Drop all but one."
        )
    if not given:
        return None
    name, value = given[0]
    if not value > 0:
        raise Bosl2ValueError(f"{who}: {name} must be positive, got {value}.")
    half = math.radians(mask_angle) / 2.0
    if joint is not None:
        return joint * math.tan(half)
    if cut is not None:
        # The arc's nearest point to the vertex sits `radius/sin(mask_angle/2) - radius` from it.
        return cut / (1.0 / math.sin(half) - 1.0)
    return value


def _roundover_dimensions(
    radius: float | None, height: float | None, clip_angle: float | None, mask_angle: float, who: str
) -> tuple[float, float]:
    """Return a roundover's ``(arc radius, clip angle)`` from whichever measures were given.

    Upstream resolves this in four branches; they are all one relation, which is worth writing
    down because it is the whole of why `radius` and `height` may be given *together* here when no
    other mask allows two spellings of its size at once:

    ``height = radius * (cos(mask_angle) + sin(clip_angle))``

    An unclipped rounding has ``clip_angle = 90``, so its height is ``radius * (1 + cos(mask_angle))``
    -- the tangent point on the second face, which is where the whole family's
    ``radius / tan(mask_angle / 2)`` joint distance comes from. Clipping the bottom slides the arc
    down the second face, and the height falls by exactly the amount clipped.

    So any two of the three fix the third, and that is the API: `height` alone or the radius alone
    leaves ``clip_angle = 90``; the two together *derive* the clip angle; and `clip_angle` with
    either one derives the other. All three is over-determined and raises.

    Args:
        radius: the arc's radius, as :func:`_roundover_radius` resolved it.
        height: how far up the second face the mask reaches, after `flat_top`'s correction.
        clip_angle: how far the steepest remaining surface leans from vertical, if it was given.
        mask_angle: the angle between the two faces, in degrees.
        who: the caller's name, for the messages.

    Returns:
        The arc radius, and the clip angle -- 90 when nothing clips it.

    Raises:
        Bosl2ValueError: if nothing was given, if all three were, or if *height* is larger than
            the unclipped arc is tall (SPEC E-4).

    """
    if height is not None and not height > 0:
        raise Bosl2ValueError(f"{who}: height must be positive, got {height}.")
    cosine = math.cos(math.radians(mask_angle))
    if clip_angle is not None:
        if radius is not None and height is not None:
            raise Bosl2ValueError(
                f"{who}: with clip_angle, give exactly one of radius, diameter, height, cut and "
                f"joint -- clip_angle is the third side of a relation between the radius and the "
                f"height, so all three over-determine it. Drop one."
            )
        if radius is not None:
            return radius, clip_angle
        if height is None:
            raise Bosl2ValueError(
                f"{who}: with clip_angle, give exactly one of radius, diameter, height, cut and "
                f"joint -- clip_angle says where the arc is cut, not how big it is."
            )
        # Only a tangent rounding reaches here, because `quarter_round` is refused without a
        # radius, and its bound `clip_angle > mask_angle - 90` is exactly `sin(clip) > -cos(a)`,
        # so the divisor is positive.
        return height / (cosine + math.sin(math.radians(clip_angle))), clip_angle
    if radius is not None and height is not None:
        lean = height / radius - cosine
        # The full arc is `lean == 1`, and asking for exactly that height has to give exactly the
        # unclipped profile rather than a clip of 1e-16, which `asin` alone would not: it lands a
        # hair under 90 degrees whenever `cos(mask_angle)` does not come out exact.
        if math.isclose(lean, 1.0, rel_tol=0.0, abs_tol=1e-12):
            return radius, 90.0
        if lean > 1.0:
            raise Bosl2ValueError(
                f"{who}: height must be at most {radius * (1.0 + cosine)} on a radius {radius} "
                f"rounding of mask_angle {mask_angle}, got {height} -- that is the height of the "
                f"whole arc, and a smaller height is what clips the bottom off it."
            )
        return radius, math.degrees(math.asin(lean))
    if radius is not None:
        return radius, 90.0
    if height is not None:
        return height / (1.0 + cosine), 90.0
    raise Bosl2ValueError(f"{who}: give one of radius, diameter, height, cut or joint to say how big the rounding is.")


def _roundover_corner(
    radius: float, mask_angle: float, inset: tuple[float, float], quarter_round: bool, who: str
) -> tuple[list[list[float]], list[list[float]], float]:
    """Return a rounding's ``(corner the skirt follows, corner the arc fills, arc sweep)``.

    Ordinarily those two corners are the same one -- the edge's own, with the arc meeting each
    face ``radius / tan(mask_angle / 2)`` from the vertex -- and the arc sweeps whatever is left
    of a straight angle, ``180 - mask_angle``.

    `quarter_round` is the exception, and the reason this returns two corners. It is the one 2-D
    mask whose arc does not depend on *mask_angle*: always a quarter circle of the given radius,
    tangent to the first face and to a *vertical* line, so the mask stands the same height on
    every edge of a solid without the caller matching heights by hand. The arc therefore needs a
    right-angled corner of its own to fill, while the skirt still has to follow the real edge.

    The two differ by one more thing on an obtuse edge. Placed from the vertex, the quarter
    circle's own top point lands exactly *on* the second face, touching it from the inside, which
    leaves the mask a neck of zero width and the boolean nothing to cut. `radius / sin(mask_angle)
    - radius` is the push that puts the circle where the face is tangent to it from outside
    instead, and upstream adds another twentieth of the radius so even that is not exact: the
    face ends up clearing the circle by ``radius / 20 * sin(mask_angle)``. An acute edge needs
    none of this, because there the face cuts straight through the circle anyway.

    Args:
        radius: the arc's radius.
        mask_angle: the angle between the two faces, in degrees.
        inset: how far the corner is moved out of the material, ``(x, y)``.
        quarter_round: draw a quarter circle rather than an arc tangent to both faces.
        who: the caller's name, for the message.

    Returns:
        The corner for :func:`_mask_skirt`, the corner for the arc, and the arc's sweep in degrees.

    Raises:
        Bosl2ValueError: if the inset pushes the mask back past the corner it is cutting (E-4).

    """
    if not quarter_round:
        corner = _mask_corner(mask_angle, radius / math.tan(math.radians(mask_angle) / 2), inset)
        skirt, bent, sweep = corner, corner, 180.0 - mask_angle
    else:
        vertex = _mask_corner(mask_angle, 0.0, inset)[1]
        top = 0.0 if math.isclose(mask_angle, 90.0) else radius / math.tan(math.radians(mask_angle))
        nudge = radius / math.sin(math.radians(180.0 - mask_angle)) - radius + radius / 20.0
        shift = nudge if mask_angle > 90.0 else 0.0
        far = [vertex[0] + radius + top + shift, vertex[1]]
        skirt = [[vertex[0] + top, vertex[1] + radius], vertex, far]
        bent = [[vertex[0] + top + shift, vertex[1] + radius], [vertex[0] + top + shift, vertex[1]], far]
        sweep = 90.0
    if bent[2][0] < 0:
        raise Bosl2ValueError(
            f"{who}: inset {inset} is too large for a rounding of radius {radius} on an edge of "
            f"mask_angle {mask_angle} -- it pushes the mask back past the corner it cuts. Reduce "
            f"the inset, or give a larger size."
        )
    return skirt, bent, sweep


def _clip_rounding(
    bend: list[list[float]],
    base: float,
    radius: float,
    clip_angle: float,
    shift: tuple[float, float],
    who: str,
) -> list[list[float]]:
    """Return *bend* with its shallow bottom cut off and slid back down onto the face it cuts.

    The arc runs from the second face down to the first and gets shallower as it goes, so the
    overhang a printer sees under a bottom rounding is worst at the very end. Cutting the arc
    where its own tangent leans `clip_angle` from vertical caps that, and sliding what is left
    back down the second face by the height removed puts the cut edge on the face again -- which
    is what moves the rest of the profile, :func:`_mask_skirt`'s far point included.

    The cut point is solved on the circle, where upstream intersects the *chord* between the two
    vertices either side of it with the cut height. The chord runs inside the circle, so its
    crossing sits further from the centre than the circle's own point does and the last segment
    comes out steeper than was asked for: measured against upstream, 30 degrees requested on a
    right angle leaves 30.94 at ``fn=64`` and 30.06 at ``fn=1024``. That is second order in the
    fragment count rather than the teardrop's first order, but `clip_angle` is a limit, and a
    limit the default resolution exceeds is not one. Every chord between two kept vertices leans
    less than the tangent at the lower of them, so with the cut point on the circle the whole
    profile is inside the limit at every resolution (SPEC B2-1, a deliberate deviation).

    Args:
        bend: the arc, from the second face to the first.
        base: the height of the face the arc lands on, which is ``inset.y``.
        radius: the arc's radius; its centre stands that far above *bend*'s last point.
        clip_angle: how far the steepest remaining surface leans from vertical, in degrees.
        shift: how far the kept arc slides, ``(x, y)``.
        who: the caller's name, for the message.

    Returns:
        The kept vertices and the cut point, all moved by ``-shift``.

    Raises:
        Bosl2ValueError: if the cut falls off the end of the arc (SPEC E-4).

    """
    line = base + shift[1]
    below = next((i for i, point in enumerate(bend) if point[1] < line), None)
    if not below:
        raise Bosl2ValueError(
            f"{who}: clip_angle cuts above the whole rounding, so nothing of the arc is left. "
            f"Raise clip_angle, or give a larger radius."
        )
    # The arc lands on a horizontal face, so its centre is one radius straight above that point,
    # and the cut is `radius * cos(clip_angle)` back from the centre at the cut height.
    tip = [bend[-1][0] - radius * math.cos(math.radians(clip_angle)), line]
    return [[point[0] - shift[0], point[1] - shift[1]] for point in (*bend[:below], tip)]


def _cove_radius(
    size: float | None,
    height: float | None,
    inset: tuple[float, float],
    mask_angle: float,
    bulge: float | None,
    quarter_round: bool,
    flat_top: bool,
    who: str,
) -> float:
    """Return the radius of the circle a cove's scoop is cut from.

    A cove can be asked for by the radius of its scoop or by the *height* of the mask, which is
    what lets coves on edges of different angles agree -- a prismoid's top, where every edge meets
    at its own angle, is the case BOSL2 documents it for. The two are one relation, and which one
    depends on **where the mask's highest point is**:

    * the scoop meets the second face at the point ``radius`` out along it, whose height is
      ``radius * sin(mask_angle)``, so ``radius = height / sin(mask_angle)``;
    * except that a scoop centred on the vertex crests at ``radius`` above it wherever the faces
      are more than 90 degrees apart, because the arc then sweeps through the vertical -- and the
      flat-topped and quarter-round forms put that crest *at* the corner. Those take
      ``radius = height``.

    Either way the mask's highest point ends up at ``inset.y + height`` exactly, which is the
    whole purpose of the argument and is the same guarantee :meth:`Mask2D.roundover` gives.
    `bulge` is the exception: it moves the arc off the circle, so the scoop clears the corner it
    was measured at. With it, *height* is where the scoop meets the second face.

    The acute correction is :meth:`Mask2D.roundover`'s, with the same sign and the same condition:
    without a flat top the skirt leaves the corner perpendicular to the second face, which on an
    acute edge *rises*, so the arc has to start ``inset.x * cos(mask_angle)`` lower for the top of
    the finished mask to land where *height* says.

    Args:
        size: the radius, from whichever of radius/diameter was given, or None.
        height: the mask height, or None.
        inset: how far the corner is moved out of the material, ``(x, y)``.
        mask_angle: the angle between the two faces, in degrees.
        bulge: how far the scoop is pushed off the chord, or None for the circular one.
        quarter_round: whether the scoop is the angle-independent quarter circle.
        flat_top: whether the far side of the mask is cut off square.
        who: the caller's name, for the message.

    Returns:
        The radius of the circle the scoop is an arc of.

    Raises:
        Bosl2ValueError: if neither a radius nor a height is given, if both are, or if what is
            given is not positive -- including a height the inset leaves no room for (SPEC E-4).

    """
    if size is not None:
        if height is not None:
            raise Bosl2ValueError(
                f"{who}: give the scoop's radius or the mask's height, not both -- got "
                f"radius/diameter {size} and height {height}. They are two ways of measuring one "
                f"scoop, so either one fixes the other."
            )
        if not size > 0:
            raise Bosl2ValueError(f"{who}: radius must be positive, got {size}.")
        return size
    if height is None:
        raise Bosl2ValueError(f"{who}: give radius, diameter or height to say how big the scoop is.")
    rad = math.radians(mask_angle)
    lift = 0.0 if flat_top or mask_angle >= 90 else inset[0] * math.cos(rad)
    reach = height - lift
    if not reach > 0:
        if not lift:
            raise Bosl2ValueError(f"{who}: height must be positive, got {height}.")
        raise Bosl2ValueError(
            f"{who}: height {height} leaves nothing above the inset -- without flat_top an inset "
            f"of {inset[0]} on an edge of {mask_angle} degrees takes {lift} of it. Raise height, "
            f"lower inset, or set flat_top=True."
        )
    if bulge is None and (quarter_round or mask_angle > 90):
        return reach
    return reach / math.sin(rad)


def _cove_corner(
    radius: float,
    mask_angle: float,
    inset: tuple[float, float],
    bulge: float | None,
    quarter_round: bool,
    flat_top: bool,
    who: str,
) -> tuple[list[list[float]], list[list[float]], list[float], float]:
    """Return a cove's corner, the ends of its arc, the centre it turns about, and its sweep.

    Three constructions share one shape. The plain scoop is centred on the vertex, so it meets
    each face ``radius`` out and sweeps the mask angle itself. The other two are *flat-topped*:
    they meet the second face at the point whose **height** is ``radius`` -- ``radius / sin`` out
    along it -- and sweep exactly 90 degrees, which is what makes their height independent of the
    angle. They differ in where they meet the first face: the flat top keeps the plain scoop's
    ``radius``, and the quarter round adds ``radius / tan(mask_angle)``, carrying it out along the
    face by as much as the second contact leans.

    The arc's ends are not the corner's. On an obtuse edge both flat-topped forms would start
    where the circle cannot reach, so the arc slides until it can:

    * the **flat top** pulls its upper end back to ``radius`` directly above the vertex, which is
      the top of the vertex-centred circle; the corner itself stays where it is, and the straight
      run between them is the flat top the argument is named for.
    * the **quarter round** past 135 degrees slides *both* ends along +X until the lower one
      reaches the corner. Beyond 135 the second face leans back further than the radius, so the
      quarter circle's lower end would otherwise land behind the corner, outside the material.

    Args:
        radius: the radius of the circle the scoop is cut from.
        mask_angle: the angle between the two faces, in degrees.
        inset: how far the corner is moved out of the material, ``(x, y)``.
        bulge: how far the scoop is pushed off the chord, or None for the circular one.
        quarter_round: whether the scoop is the angle-independent quarter circle.
        flat_top: whether the far side of the mask is cut off square.
        who: the caller's name, for the message.

    Returns:
        ``(corner, ends, centre, sweep)``: the three corner points the skirt is built from, the
        arc's two ends in path order, the point the circular arc turns about, and how many degrees
        of that circle it spans -- the mask angle for the plain scoop, and 90 for either
        flat-topped form, which is what makes their height independent of the angle.

    Raises:
        Bosl2ValueError: if the inset leaves the scoop no room at this angle (SPEC E-4).

    """
    rad = math.radians(mask_angle)
    square = quarter_round or (flat_top and bulge is None and mask_angle > 90)
    # `radius / tan(mask_angle)` is how far the second contact leans back from the vertical, and
    # zero at a right angle -- where `tan` is 1.6e16 rather than infinite, so it is spelled out.
    lean = 0.0 if math.isclose(mask_angle, 90.0) else radius / math.tan(rad)
    along = radius / math.sin(rad) if square else radius
    corner = _mask_corner(mask_angle, radius + (lean if quarter_round else 0.0), inset, along)
    slide = lean + radius if quarter_round and mask_angle > 135.0 else 0.0
    flatten = lean if square and not quarter_round else 0.0
    ends = [
        [corner[0][0] - slide - flatten, corner[0][1]],
        [corner[2][0] - slide, corner[2][1]],
    ]
    if ends[1][0] < 0:
        raise Bosl2ValueError(
            f"{who}: inset {inset} is too large for a scoop of radius {radius} on an edge of "
            f"{mask_angle} degrees -- the mask would start at x={ends[1][0]}, behind the corner it "
            f"is cutting. Lower inset, or lower the radius."
        )
    centre = [ends[0][0], inset[1]] if quarter_round else corner[1]
    return corner, ends, centre, 90.0 if square else mask_angle


def _cove_scoop(
    ends: list[list[float]],
    centre: list[float],
    radius: float,
    sweep: float,
    bulge: float | None,
    fn: int | None,
    fa: float | None,
    fs: float | None,
) -> list[list[float]]:
    """Return the scooped arc of a cove, from the second face round to the first.

    Without *bulge* this is an arc of the circle the radius came from, centred on *centre*.
    With it, the scoop is the arc through three points instead: the same two ends, and the middle
    of the chord between them pushed *bulge* away from the corner. That is a different curve, not
    a different measure of the same one -- it meets the faces at whatever angle the circle through
    those three points happens to make, where the vertex-centred arc always meets them squarely,
    each face being one of its own radii.

    The one bulge that does meet them squarely is the plain cove's: push the chord out by the
    arc's own sagitta, ``radius * (1 - cos(mask_angle / 2))``, and the three points are back on
    the vertex-centred circle, so the scoop is the circular one to the last digit. Less than that
    is a shallower scoop, tending to the straight chamfer between the same two contacts as the
    bulge goes to zero; more is a deeper one.

    Args:
        ends: the arc's two ends, in path order.
        centre: the point the circular arc turns about.
        radius: the radius of the circle the scoop is cut from.
        sweep: how much of that circle the scoop spans, in degrees.
        bulge: how far the scoop is pushed off the chord, or None for the circular one.
        fn: arc smoothness override.
        fa: arc smoothness override.
        fs: arc smoothness override.

    Returns:
        The arc's points, from the second face to the first.

    """
    from pybosl2.path2d import Path2D, arc

    if bulge is None:
        steps = max(1, int(quantup(_frag_count(radius, fn, fa, fs), 4) * sweep / 360.0))
        return arc(center=centre, points=Path2D(ends), count=steps + 1).to_list
    chord = [ends[1][0] - ends[0][0], ends[1][1] - ends[0][1]]
    span = math.hypot(chord[0], chord[1])
    # The normal that points away from the corner, which is what makes `bulge` a depth rather
    # than a signed offset: upstream's `line_normal`, turned a quarter turn from the chord.
    crest = [
        (ends[0][0] + ends[1][0]) / 2.0 - bulge * chord[1] / span,
        (ends[0][1] + ends[1][1]) / 2.0 + bulge * chord[0] / span,
    ]
    return arc(points=Path2D([ends[0], crest, ends[1]]), fn=fn, fa=fa, fs=fs).to_list


def _place_mask2d(points: "Sequence[Sequence[float]]", anchor: "Anchor | Sequence[float]", spin: float) -> "Path2D":
    """Return *points* as a Path2D with its *anchor* at the origin, then spun *spin* degrees.

    The order is BOSL2's: `attachable` translates first and spins second, so a spun mask turns
    about the anchor it was just placed on rather than about the profile's own corner.

    Args:
        points: the profile, in order.
        anchor: the point of the outline to bring to the origin (SPEC C-10).
        spin: degrees about Z, applied after the anchor move.

    Returns:
        The placed profile.

    """
    from pybosl2.path2d import Path2D

    path = Path2D(points, closed=True)
    offset = path_anchor_2d(points, AnchorType.HULL).offset(anchor)
    if offset[0] or offset[1]:
        path = path.translate(offset)
    return path.rotate(spin) if spin else path


def _rounding_edge_anchor(
    anchor: "Anchor | Sequence[float]",
    radius1: float,
    radius2: float,
    length: float,
    mask_angle: float = 90,
) -> list[float]:
    """Return the point on a rounding edge mask that *anchor* names, in the mask's own frame.

    BOSL2 hands `attachable` a `size` of `[1, 1, length]` for this mask and then overrides every
    anchor but the Z ones, because the cutter is not a box: it is a quarter-round bar sitting in the
    +X/+Y quadrant with its sharp edge on the Z axis, so the X and Y anchors are functions of the
    two radii. Reading the anchor off the declared box instead would put `anchor=RIGHT` half a
    millimetre from the axis whatever the radius, which is why this table is transcribed rather
    than approximated.

    Each of upstream's 27 entries is a function of *mask_angle*: the treatment meets each face
    `r / tan(ang/2)` from the corner, the second face lies `ang` degrees counterclockwise from +X,
    and `cutfact`, the factor placing the diagonal corner anchors, is ``1/sin(ang/2) - 1``. T165
    transcribed the table at the right angle, which was the only one this port built; T166
    generalised it with the geometry.

    Args:
        anchor: the anchor to resolve (SPEC C-10).
        radius1: the radius at the -Z end.
        radius2: the radius at the +Z end.
        length: the length along Z.
        mask_angle: the angle between the two faces, in degrees.

    Returns:
        The ``[x, y, z]`` point, in the mask's own unmoved frame.

    """
    x, y, z = (0 if v == 0 else (1 if v > 0 else -1) for v in _anchor_vector(anchor))
    zoff = z * length / 2
    # The radius that governs this end: r1 at the bottom, r2 at the top, their mean across the
    # middle -- the same rule `anchor_offset_cyl` uses along a tapered cylinder.
    r_end = radius1 if z < 0 else (radius2 if z > 0 else (radius1 + radius2) / 2)
    half = math.radians(mask_angle / 2)
    # How far along each face the rounding reaches. At a right angle this is the radius itself,
    # which is why the first transcription of this table could use `r_end` directly.
    joint = r_end / math.tan(half)
    second = (math.cos(math.radians(mask_angle)), math.sin(math.radians(mask_angle)))
    if x > 0 and y > 0:
        # The diagonal: out along the bisector to where the arc cuts the corner off.
        reach = (1.0 / math.sin(half) - 1.0) * r_end
        return [reach * math.cos(half), reach * math.sin(half), zoff]
    if x > 0:
        # RIGHT and RIGHT+FWD: the far end of the first face, which is the +X axis.
        return [joint, 0.0, zoff]
    if y > 0:
        # BACK and BACK+LEFT: the far end of the second face, `mask_angle` round from it.
        return [joint * second[0], joint * second[1], zoff]
    if x < 0 and y < 0:
        # The sharp edge itself -- the corner this cutter is aimed at.
        return [0.0, 0.0, zoff]
    if x < 0:
        return [joint / 2 * second[0], joint / 2 * second[1], zoff]
    if y < 0:
        return [joint / 2, 0.0, zoff]
    return [0.0, 0.0, zoff]


def _place_mask3d(
    shape: "Solid",
    point: "Sequence[float]",
    spin: float,
    orient: "Anchor | Sequence[float]",
) -> "Solid":
    """Return *shape* with *point* moved to the origin, then spun and oriented.

    `R(UP -> orient) * Zrot(spin) * Translate(-point)`, which is the composition
    `attachable` applies and the one :func:`pybosl2.transforms.reorient` already builds. The
    translation is passed separately because a mask's anchor point is not a box point.

    Args:
        shape: the built mask.
        point: the point of the mask to bring to the origin.
        spin: degrees about Z, after the anchor move.
        orient: the direction the mask's +Z is rotated onto, after the spin.

    Returns:
        The placed mask.

    """
    from pybosl2.transforms import reorient as _reorient_matrix

    moved = shape.translate([-point[0], -point[1], -point[2]]) if any(point) else shape
    turn = _anchor_vector(orient)
    if not spin and turn[0] == 0 and turn[1] == 0 and turn[2] > 0:
        return moved
    return moved.multmatrix(_reorient_matrix(spin=spin, orient=turn))


def _edge_end_sizes(
    rounding: float | None,
    rounding1: float | None,
    rounding2: float | None,
    chamfer: float | None,
    chamfer1: float | None,
    chamfer2: float | None,
    who: str,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Resolve the six end-treatment arguments into ``(rounding, chamfer)`` for each end.

    The bottom end takes *rounding1*/*chamfer1* if given and *rounding*/*chamfer* otherwise, and
    the top end the same with the `2` spellings -- upstream's `first_defined` chain, which is how
    one argument sets both ends and a numbered one overrides a single end.

    **An end is rounded or chamfered, never both**, and upstream's three asserts miss two of the
    four ways to ask for both: they compare `rounding` against `chamfer`, `rounding1` against
    `chamfer1` and `rounding2` against `chamfer2`, so `rounding=2, chamfer1=1` passes every one
    of them and the bottom end then takes *both* -- `getarc` tests the chamfer first, so the
    rounding is silently dropped. This checks the two numbers an end actually ends up with, which
    catches the mixed spellings as well as the three pairs upstream names (SPEC B-3, E-4).

    Args:
        rounding: End rounding radius for both ends.
        rounding1: End rounding radius at the bottom end.
        rounding2: End rounding radius at the top end.
        chamfer: End chamfer size for both ends.
        chamfer1: End chamfer size at the bottom end.
        chamfer2: End chamfer size at the top end.
        who: The caller's name, for the message.

    Returns:
        ``((rounding, chamfer), (rounding, chamfer))`` -- the bottom end then the top.

    Raises:
        Bosl2ValueError: If an end is given both a rounding and a chamfer, or either is negative.

    """
    out: list[tuple[float, float]] = []
    for end, own_r, own_c in ((1, rounding1, chamfer1), (2, rounding2, chamfer2)):
        rad = own_r if own_r is not None else (rounding if rounding is not None else 0.0)
        cut = own_c if own_c is not None else (chamfer if chamfer is not None else 0.0)
        for name, value in (
            (f"rounding{end}" if own_r is not None else "rounding", rad),
            (f"chamfer{end}" if own_c is not None else "chamfer", cut),
        ):
            if value < 0:
                raise Bosl2ValueError(f"{who}: {name} must be zero or more, got {value}.")
        if rad > 0 and cut > 0:
            r_name = f"rounding{end}" if own_r is not None else "rounding"
            c_name = f"chamfer{end}" if own_c is not None else "chamfer"
            raise Bosl2ValueError(
                f"{who}: {r_name}={rad} and {c_name}={cut} both land on the "
                f"{'bottom' if end == 1 else 'top'} end -- an end is rounded or cut off flat, not "
                f"both. Drop one of the two."
            )
        out.append((float(rad), float(cut)))
    return out[0], out[1]


def _fillet_arc3d(
    leg: np.ndarray, vertex: np.ndarray, other: np.ndarray, radius: float, count: int
) -> list[np.ndarray]:
    """Return *count* points of the radius-*radius* arc tangent to both legs of a 3-D corner.

    BOSL2's ``arc(r=, corner=[p1, p2, p3])`` in three dimensions, which this port's 2-D
    :func:`~pybosl2.path2d.arc` does not cover. The arc runs from the *leg* side round to the
    *other* side, tangent to both, which is the order the corner is given in.

    Args:
        leg: A point along the first leg from *vertex*.
        vertex: The corner itself.
        other: A point along the second leg from *vertex*.
        radius: The fillet radius.
        count: How many points to return.

    Returns:
        The arc's points, from the *leg* side to the *other* side.

    """
    first, second = _unit(leg - vertex), _unit(other - vertex)
    half = math.acos(min(1.0, max(-1.0, float(np.dot(first, second))))) / 2.0
    centre = vertex + _unit(first + second) * (radius / math.sin(half))
    along = _unit(vertex + first * (radius / math.tan(half)) - centre)
    end = vertex + second * (radius / math.tan(half)) - centre
    across = _unit(end - float(np.dot(end, along)) * along)
    sweep = math.pi - 2.0 * half
    return [
        centre + radius * (math.cos(t) * along + math.sin(t) * across)
        for t in (sweep * i / (count - 1) for i in range(count))
    ]


def _edge_end_arc(
    angle: float,
    radius: float,
    end: tuple[float, float],
    pair: tuple[np.ndarray, np.ndarray],
    half: float,
    excess: float,
    count: int,
) -> list[np.ndarray]:
    """Return the points that replace one end of one ruling of a rounding-edge cutter.

    Upstream's `getarc`. *pair* is ``(far, near)``: the ruling's point at the other end of the
    cutter and the one at this end, both on the rounded face. Where the rounded face meets the
    cutter's end plane there is a sharp edge, and this rounds it off (or cuts it flat), so a
    tapered mask can be blended into the face it stops at instead of ending in a visible step.

    The arc is built in the vertical plane through *near* and the cutter's axis -- where it is a
    plain 2-D fillet between the face and the end -- and then sheared along that plane's normal
    onto the plane through both ruling points and the axis, which is the surface the cutter's
    rounded face actually has when the two radii differ. For a cutter of one radius the two
    planes are the same and the shear does nothing.

    A trailing point *excess* above the arc's inner end is what lengthens the cutter past its own
    end plane, so the treated end still cuts cleanly where the rounding has pulled the face back.

    Args:
        angle: The angle between the two faces meeting at the edge, in degrees.
        radius: The cutter's rounding radius at this end.
        end: This end's ``(rounding, chamfer)``; ``(0, 0)`` leaves the ruling alone.
        pair: The ruling's ``(far, near)`` points on the rounded face.
        half: Half the cutter's length -- the end plane's own height.
        excess: How far the treated end runs past its end plane.
        count: How many points the rounding arc gets; a chamfer always has two.

    Returns:
        The ruling's points at this end, from the rounded face inwards.

    """
    far, near = pair
    rad, cut = end
    if not rad and not cut:
        return [near]
    axis = np.array([radius / math.tan(math.radians(angle) / 2.0), radius, half])
    spoke = near - axis
    sideways = _unit([-spoke[1], spoke[0], 0.0])
    tilt = _unit(np.cross(far - near, axis - near))
    base = near + (far - near) * (max(rad, cut) / (2.0 * half))
    inplane = base + sideways * float(np.dot(near - base, sideways))
    if cut:
        bare = [near + cut * _unit(inplane - near), near + cut * _unit(axis - near)]
    else:
        bare = _fillet_arc3d(inplane, near, axis, rad, count)
    bare = [*bare, bare[-1] + np.array([0.0, 0.0, excess])]
    return [p + sideways * (float(np.dot(near - p, tilt)) / float(np.dot(sideways, tilt))) for p in bare]


def _rounding_edge_section(radius: float, angle: float, count: int) -> list[list[float]]:
    """Return the cutter's rounded face in cross-section, *count* points at one end.

    The same arc :meth:`Mask2D.roundover` draws -- from the second face round to the first, in the
    corner frame with no inset -- but with the point count handed in rather than taken from this
    end's own radius, because a tapered cutter's two ends have to be sampled alike to be joined
    into a surface. Upstream takes the count from the larger of the two radii and so does the
    caller here, which is why a cutter of one radius comes out with the arc it always had.

    A radius of zero is a ruled point rather than an arc: upstream's `repeat([0,0], steps+1)`,
    which is what lets a cutter taper away to nothing at one end.

    Args:
        radius: The rounding radius at this end.
        angle: The angle between the two faces meeting at the edge, in degrees.
        count: How many points to return.

    Returns:
        The cross-section's points, from the second face to the first.

    """
    from pybosl2.path2d import Path2D, arc

    if not radius:
        return [[0.0, 0.0] for _ in range(count)]
    corner = _mask_corner(angle, radius / math.tan(math.radians(angle) / 2.0), (0.0, 0.0))
    return arc(corner=Path2D(corner), radius=radius, count=count).to_list


def _rounding_edge_skirt(section: list[list[float]], angle: float, excess: float) -> list[list[float]]:
    """Return the three points one end of a rounding-edge cutter runs out to, in ruling order.

    A 2-D mask carries all three in its own profile (:func:`_mask_skirt` draws two of them and
    :meth:`Mask2D.roundover` prepends the third); here each ruling collapses to whichever one
    belongs to it, because the cutter is swept along its rulings rather than extruded from a
    closed profile. The first ruling runs out past the second face, the last one under the first
    face, and every ruling between them to the corner the two excesses meet at.

    Args:
        section: This end's cross-section, from :func:`_rounding_edge_section`.
        angle: The angle between the two faces meeting at the edge, in degrees.
        excess: How far the flat sides run past the faces they cut.

    Returns:
        ``[past the second face, the corner, under the first face]``.

    """
    under, past = _mask_skirt([section[0], [0.0, 0.0], section[-1]], angle, (0.0, 0.0), excess, False)
    return [past, under, [section[-1][0], -excess]]


def _rounding_edge_rulings(
    radii: tuple[float, float],
    ends: tuple[tuple[float, float], tuple[float, float]],
    length: float,
    angle: float,
    excess: float,
    counts: tuple[int, int, int],
) -> list[list[list[float]]]:
    """Return the rulings of a rounding-edge cutter whose ends are rounded or chamfered.

    One ruling per cross-section point, each a closed loop in its own radial plane: out to the
    skirt at the bottom, up the rounded face through whatever treatment the bottom end has, on
    through the top end's, and back out to the skirt there. Swept round and capped at the two
    flat faces, that is the cutter -- upstream's `vnf_vertex_array(..., col_wrap=true, caps=true)`.

    Args:
        radii: The rounding radii at the bottom and the top.
        ends: Each end's ``(rounding, chamfer)``, bottom first.
        length: The cutter's length along its axis.
        angle: The angle between the two faces meeting at the edge, in degrees.
        excess: How far the flat sides run past the faces they cut.
        counts: ``(cross-section points, bottom end points, top end points)``.

    Returns:
        The rulings, each a list of 3-D points.

    """
    half = length / 2.0
    across, low_n, high_n = counts
    sections = [_rounding_edge_section(r, angle, across) for r in radii]
    skirts = [_rounding_edge_skirt(s, angle, excess) for s in sections]
    lift = [excess if any(e) else 0.0 for e in ends]
    bottom = [np.array([p[0], p[1], -half]) for p in sections[0]]
    top = [np.array([p[0], p[1], half]) for p in sections[1]]
    flip = np.array([1.0, 1.0, -1.0])
    rulings: list[list[list[float]]] = []
    for i in range(across):
        which = 0 if i == 0 else (2 if i == across - 1 else 1)
        low = _edge_end_arc(angle, radii[0], ends[0], (top[i] * flip, bottom[i] * flip), half, excess, low_n)
        high = _edge_end_arc(angle, radii[1], ends[1], (bottom[i], top[i]), half, excess, high_n)
        rulings.append(
            [
                [*skirts[0][which], -half - lift[0]],
                *([float(c) for c in p * flip] for p in reversed(low)),
                *([float(c) for c in p] for p in high),
                [*skirts[1][which], half + lift[1]],
            ]
        )
    return rulings


def _weld_coincident(vnf: "VNF") -> "VNF":
    """Return *vnf* with vertices that share a position merged into one.

    :meth:`VNF.vertex_array` welds twins *within a row*, which is the loft idiom it was given them
    for (T154), and it cannot weld across rows without breaking that: a loft's two sections may
    legitimately pass through the same point. A rounding-edge cutter needs the other kind. Every
    ruling but the first and the last runs out to the *same* corner point, so that point arrives
    once per ruling, and the faces that meet there each hold their own copy -- the surface closes
    geometrically and does not close topologically, which is 26 unpaired edges on a cutter whose
    volume is already right. Upstream leaves this to OpenSCAD, whose own mesh conversion merges
    coincident points; this port says what it means instead.

    Args:
        vnf: The mesh to weld.

    Returns:
        The same surface with one vertex per position, and any face that collapses to fewer than
        three distinct vertices dropped.

    """
    from pybosl2.vnf import VNF

    points = np.asarray(vnf.vertices, dtype=float)
    # Positions that are meant to coincide here are built from the same numbers, so they agree to
    # the last bit; rounding the key is for the arithmetic that reaches one of them two ways.
    seen: dict[tuple[float, ...], int] = {}
    where = np.empty(len(points), dtype=int)
    kept: list[list[float]] = []
    for i, key in enumerate(map(tuple, points.round(9))):
        if key not in seen:
            seen[key] = len(kept)
            kept.append(points[i].tolist())
        where[i] = seen[key]
    faces = []
    for face in vnf.faces:
        ring = [int(where[v]) for v in face]
        ring = [v for j, v in enumerate(ring) if v != ring[j - 1]]
        if len(ring) >= 3:
            faces.append(ring)
    return VNF(kept, faces)


def _rounding_edge_mesh(
    radii: tuple[float, float],
    ends: tuple[tuple[float, float], tuple[float, float]],
    length: float,
    angle: float,
    excess: float,
    res: tuple[int | None, float | None, float | None],
) -> "Solid":
    """Build a rounding-edge cutter whose ends are rounded or chamfered, as a mesh.

    The cross-section is sampled alike at both ends -- from the larger radius, so a cutter of one
    radius keeps the arc it has always had -- and each end's treatment gets its own point count
    from its own radius. Upstream takes a quarter of a full circle's fragments and rounds *up*,
    and so does this: the floor this port uses for a mask's own arc is there to keep output that
    already shipped, and an end treatment is new, so it is upstream's count exactly.

    Args:
        radii: The rounding radii at the bottom and the top.
        ends: Each end's ``(rounding, chamfer)``, bottom first.
        length: The cutter's length along its axis.
        angle: The angle between the two faces meeting at the edge, in degrees.
        excess: How far the flat sides run past the faces they cut.
        res: The ``(fn, fa, fs)`` the arcs are drawn at.

    Returns:
        The cutter, built by whichever backend is active.

    """
    from pybosl2.caps import CapType
    from pybosl2.path3d import Path3D
    from pybosl2.vnf import VNF

    fn, fa, fs = res
    across = max(1, int(quantup(_frag_count(max(radii), fn, fa, fs), 4) * (180.0 - angle) / 360.0)) + 1
    per_end = tuple(math.ceil(_frag_count(max(e), fn, fa, fs) / 4) + 1 for e in ends)
    rulings = _rounding_edge_rulings(radii, ends, length, angle, excess, (across, per_end[0], per_end[1]))
    vnf = _weld_coincident(VNF.vertex_array([Path3D(r) for r in rulings], caps=CapType.BUTT, col_wrap=True))
    return (vnf if vnf.volume() > 0 else vnf.reverse()).polyhedron()


def rounding_edge_mask(
    length: float | None = None,
    radius: float | None = None,
    radius1: float | None = None,
    radius2: float | None = None,
    diameter: float | None = None,
    diameter1: float | None = None,
    diameter2: float | None = None,
    height: float | None = None,
    excess: float = 0.1,
    *,
    angle: float = 90,
    rounding: float | None = None,
    rounding1: float | None = None,
    rounding2: float | None = None,
    chamfer: float | None = None,
    chamfer1: float | None = None,
    chamfer2: float | None = None,
    anchor: Anchor | Sequence[float] = Anchor.CENTER,
    spin: float = 0,
    orient: Anchor | Sequence[float] = Anchor.TOP,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> "Solid":
    """Return a standalone 3-D edge-rounding cutter of length *length*, on the active backend.

    The cutter lies along Z with the sharp edge it rounds on that axis, the first face along +X
    and the second *angle* degrees counterclockwise from it -- the frame BOSL2 documents its masks
    against.

    **Treating the ends costs the straight extrusion.** With square ends the cutter is one
    cross-section swept along its axis, which is a tapered extrusion and builds on either backend.
    An end rounding bends the rounded face *towards the cutter's own axis* over the last
    *rounding* of the length, so the cut runs out as it reaches the terminating face instead of
    stopping against it in a step. Around the arc that bend is a surface of revolution about the
    axis -- a quarter torus, not a prism -- so there is no single cross-section to extrude, and
    the cutter is built from its rulings as a mesh, exactly as upstream builds it. The mesh is
    concave, so that form is CSG-only. Asking for no end treatment keeps the extrusion, and with
    it every cutter this function shipped before.

    Args:
        length: Length of the cutter along its axis (default 1).
        height: Length of the cutter along its axis (default 1).
        radius: Rounding radius (both ends).
        radius1: Rounding radius at the first end, for a tapered cutter.
        radius2: Rounding radius at the second end, for a tapered cutter.
        diameter: Rounding diameter (both ends).
        diameter1: Rounding diameter at the first end.
        diameter2: Rounding diameter at the second end.
        excess: Amount the flat sides extend past the origin (default 0.1).
        rounding: Radius of the rounding where the cutter's rounded face meets **both** of its
            own ends, so the cut can be blended into the faces it stops at instead of ending in a
            step. Only the curved face is treated, and the result is a cut the terminating face
            has to be perpendicular to the edge for. Default 0, which is a square end.
        rounding1: The same at the bottom end only, overriding *rounding* there.
        rounding2: The same at the top end only, overriding *rounding* there.
        chamfer: Size of a flat cut across that same corner, instead of a rounding. An end takes
            one or the other, never both. Default 0.
        chamfer1: The same at the bottom end only, overriding *chamfer* there.
        chamfer2: The same at the top end only, overriding *chamfer* there.
        angle: Angle between the two faces meeting at the edge, in degrees (default 90). The
            rounding meets each face ``radius / tan(angle / 2)`` from the corner, so an acute edge
            needs a wider cutter for the same radius -- and the anchor box moves with it.
        anchor: Which point of the cutter to bring to the origin (default ``Anchor.CENTER``).
            The anchor box is BOSL2's own: the quadrant the cutter fills, so ``Anchor.RIGHT`` is
            the far edge of the flat face and ``Anchor.LEFT + Anchor.FRONT`` is the sharp edge
            itself -- not the ``[1, 1, length]`` placeholder upstream declares (SPEC C-10).
        spin: Degrees about Z, applied after the anchor move.
        orient: Direction the cutter's +Z is rotated onto, applied after the spin.
        fn: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back
            out to fa/fs.
        fa: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

    Returns:
        The cutter, built by whichever backend is active.

    Raises:
        Bosl2ValueError: If *angle* is not strictly between 0 and 180, if an end is given both a
            rounding and a chamfer, or if either is negative.
        UnsupportedByBackendError: If a taper (*radius1* differing from *radius2*) is asked for on
            a backend whose extruder has no `scale`, or if an end rounding or chamfer is asked for
            on a backend whose `polyhedron` takes only convex meshes.

    Examples:
        BOSL2's own documented use, and the one the anchor exists for: a box built from its own
        near-bottom corner runs 0 to 100, so the cutter has to run 0 to 100 as well.

        .. pythonscad-example::

            from pybosl2 import Anchor
            from pybosl2.masking import rounding_edge_mask
            from pybosl2.solid import cuboid

            corner = Anchor.LEFT + Anchor.FRONT + Anchor.BOTTOM
            block = cuboid([100, 100, 100], anchor=corner)
            (block - rounding_edge_mask(length=100, radius=25, anchor=Anchor.BOTTOM)).show()

        An edge that is not a right angle, which is BOSL2's own example for the argument: a
        70-degree wedge with its apex rounded. The cutter has to be told the same 70 degrees, or
        it rounds the wrong shape -- a 90-degree cutter here would slice past both faces.

        .. pythonscad-example::

            from pybosl2.masking import rounding_edge_mask
            from pybosl2.solid import pie_slice

            wedge = pie_slice(angle=70, height=40, diameter=80, center=True)
            (wedge - rounding_edge_mask(length=41, radius=12, angle=70)).show()

        BOSL2's own example for the end treatment: a rounding at the top, a chamfer at the bottom,
        and an excess large enough to see what the excess is doing.

        .. pythonscad-example::

            from pybosl2.masking import rounding_edge_mask

            rounding_edge_mask(radius=10, length=20, chamfer1=3, rounding2=3, excess=1).show()

        What the treatment is for, side by side. Both blocks have the same rounded edge; the right
        one blends it into the top face instead of stopping the cut dead against it, which is what
        lets the edge meet a rounding on the face it runs into.

        .. pythonscad-example::

            from pybosl2 import Anchor
            from pybosl2.masking import rounding_edge_mask
            from pybosl2.solid import cuboid

            corner = Anchor.LEFT + Anchor.FRONT + Anchor.BOTTOM
            block = cuboid([40, 40, 40], anchor=corner)
            stops = block - rounding_edge_mask(length=40, radius=10, anchor=Anchor.BOTTOM)
            runs_out = block - rounding_edge_mask(length=40, radius=10, anchor=Anchor.BOTTOM, rounding2=4)
            (stops | runs_out.right(50)).show()

    """
    length = length if length is not None else (height if height is not None else 1.0)
    _check_mask_angle(angle, "rounding_edge_mask()", "angle")
    rad1 = _pick_radius(
        radius1=radius1,
        diameter1=diameter1,
        radius=radius,
        diameter=diameter,
        dflt=1.0,
    )
    rad2 = _pick_radius(
        radius2=radius2,
        diameter2=diameter2,
        radius=radius,
        diameter=diameter,
        dflt=1.0,
    )
    # The cross-section is always the *larger* radius, scaled down to the smaller along the
    # extrusion, and the growing case is turned over afterwards. It used to be turned over with
    # `rotate(180, [1, 0, 0])`, which reverses Y as well as Z: a mask asked to grow from
    # `radius1` to `radius2` came out in the -Y quadrant while every other spelling of the same
    # cutter sits in +X/+Y, so it cut the wrong side of the edge it was aimed at. Invisible while
    # the taper itself was being dropped (T123) -- both ends were the larger radius, and a mask
    # that cuts *something* near an edge looks like a mask that works.
    ends = _edge_end_sizes(rounding, rounding1, rounding2, chamfer, chamfer1, chamfer2, "rounding_edge_mask()")
    if any(any(e) for e in ends):
        shape = _rounding_edge_mesh((rad1, rad2), ends, length, angle, excess, (fn, fa, fs))
    else:
        base, tip = (rad1, rad2) if rad1 >= rad2 else (rad2, rad1)
        cross = mask2d_roundover(base, excess=excess, mask_angle=angle, fn=fn, fa=fa, fs=fs)
        scale = tip / base if base else 1.0

        shape = _extrude_rim_cross_section(cross, length, scale)
        if rad1 < rad2:
            shape = shape.mirror([0, 0, 1])
    return _place_mask3d(shape, _rounding_edge_anchor(anchor, rad1, rad2, length, angle), spin, orient)


def chamfer_edge_mask(
    length: float = 1.0,
    chamfer: float = 1.0,
    excess: float = 0.1,
    *,
    anchor: Anchor | Sequence[float] = Anchor.CENTER,
    spin: float = 0,
    orient: Anchor | Sequence[float] = Anchor.TOP,
) -> "Solid":
    """Return a standalone 3-D edge-chamfer cutter of length *length*, on the active backend.

    A diamond bar centred on its own Z axis: a square prism of side ``chamfer * sqrt(2)``, turned
    45 degrees, so it reaches *chamfer* along each axis.

    It is built as a turned prism rather than an extruded diamond polygon so that it works on
    either backend -- ``polygon().linear_extrude()`` is a CSG-only construction, and this cutter is
    what `cubetruss` and `tripod_mounts` chamfer with, so it was the thing keeping them CSG-only
    (TASKS T14). The two forms were checked to give the same solid and the same cut.

    Args:
        length: Length of the cutter along its axis (default 1).
        chamfer: Chamfer size (the diamond's half-diagonal along each axis, default 1).
        excess: Extra length past *length* so the cut clears the surface (default 0.1).
        anchor: Which point of the cutter to bring to the origin (default ``Anchor.CENTER``). The
            box is BOSL2's own ``[2 * chamfer, 2 * chamfer, length]`` -- the diamond's reach along
            each axis, and *length* rather than ``length + excess``, so the anchor does not move
            when the excess changes (SPEC C-10).
        spin: Degrees about Z, applied after the anchor move.
        orient: Direction the cutter's +Z is rotated onto, applied after the spin.

    Returns:
        The cutter, built by whichever backend is active.

    """
    from pybosl2.solid import cuboid

    side = chamfer * math.sqrt(2)
    bar = cuboid([side, side, length + excess]).rotate(45, [0, 0, 1])
    box = (2 * chamfer, 2 * chamfer, length)
    point = [v * box[i] / 2 for i, v in enumerate(_anchor_vector(anchor))]
    return _place_mask3d(bar, point, spin, orient)


def _pick_axes(vec: Point) -> tuple[int, int, int, float, float]:
    """For an edge vector (one axis 0, two axes ±1), return ``(run_axis, a1, a2, s1, s2)``."""
    run_axis = next(i for i in range(3) if vec[i] == 0)
    nz = [i for i in range(3) if vec[i] != 0]
    a1, a2 = nz
    return run_axis, a1, a2, float(vec[a1]), float(vec[a2])


def _orient_mask_along_edge(
    shape: "Solid",
    size: tuple[float, float, float],
    vec: Point,
) -> "Solid":
    """Reorient an already-built edge cutter onto the cuboid edge given by *vec*."""
    run_axis, a1, a2, s1, s2 = _pick_axes(vec)
    lx = [0.0, 0.0, 0.0]
    lx[a1] = -s1
    ly = [0.0, 0.0, 0.0]
    ly[a2] = -s2
    lz = [0.0, 0.0, 0.0]
    lz[run_axis] = 1.0
    m = [
        [lx[0], ly[0], lz[0], 0.0],
        [lx[1], ly[1], lz[1], 0.0],
        [lx[2], ly[2], lz[2], 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    center = [0.0, 0.0, 0.0]
    center[a1] = s1 * size[a1] / 2
    center[a2] = s2 * size[a2] / 2
    return shape.multmatrix(m).translate(center)


def _extrude_rim_cross_section(cross: "Path2D", length: float, scale: float) -> "Solid":
    """Extrude a cutter's 2-D cross-section to *length*, tapering to *scale* at the far end.

    Built through the façade, so the cutter belongs to the active backend (SPEC A-10). Until T133
    `rounding_edge_mask` did this as `_opolygon(cross).linear_extrude(...)` wrapped in a
    `Bosl2Solid` by hand, which returned a `CsgSolid` from inside `use_backend("sdf")` -- in the
    module whose own layering row says a mask cutter is built by whichever backend is active, and
    three lines above `chamfer_edge_mask`, whose docstring records this exact lesson:
    `polygon().linear_extrude()` is a CSG-only construction, and that is what used to keep
    `cubetruss` and `tripod_mounts` CSG-only (SPEC A-6, PAR-1).

    Args:
        cross: The cutter's cross-section.
        length: Length along the extrusion axis, centred on the origin.
        scale: Scale at the far end; 1 for a straight cutter.

    Raises:
        UnsupportedByBackendError: If a taper is asked for on a backend whose extruder has no
            `scale`. A field's extrusion is a prism and scaling one end is a different surface,
            not a render hint that can be ignored the way `convexity` is (B-9) -- so it refuses
            under its own name rather than reaching the extruder and raising a bare `TypeError`
            about a keyword.

    """
    from pybosl2.flat import polygon as _flat_polygon
    from pybosl2.path2d import Path2D as _Path2D

    flat = _flat_polygon(cross if isinstance(cross, _Path2D) else _Path2D(cross))
    if abs(scale - 1.0) <= 1e-12:
        return flat.linear_extrude(height=length, center=True)
    if current_backend() != "csg":
        raise UnsupportedByBackendError(
            "rounding_edge_mask(radius1=, radius2=)",
            current_backend(),
            hint="a tapered cutter needs linear_extrude(scale=), which the SDF extruder does not "
            "have. Give one radius for a straight cutter, or build the tapered one inside "
            '`with use_backend("csg")`.',
        )
    return flat.linear_extrude(height=length, center=True, scale=_scale_pair(scale))


def _extrude_mask_along_edge(
    mask_path: "Path2D",
    length: float,
    size: tuple[float, float, float],
    vec: Point,
) -> "Solid":
    from pybosl2.shapes3d import Bosl2Solid

    # Wrapped, not the bare native handle the native polygon()/linear_extrude() pair hands back:
    # edge_profile()'s cutter is combined with corner_profile()'s (a real Bosl2Solid) in
    # face_profile(), and the native ``|`` rejects a wrapper on its right-hand side.
    shape = Bosl2Solid(_opolygon(mask_path).linear_extrude(height=length, center=True))
    return _orient_mask_along_edge(shape, size, vec)


def edge_mask(
    body: "Solid",
    edges: EdgeAtom | list[EdgeAtom] = Anchor.ALL,
    except_edges: list[EdgeAtom] | None = None,
    mask: "Solid | None" = None,
    size: tuple[float, float, float] | None = None,
    *,
    anchor: Anchor | Point = CENTER,
    center: Point | None = None,
    return_cutter: bool = False,
) -> "Solid | None":
    """Cut a 3-D edge cutter along each selected edge of the box-shaped *body*.

    *body* was annotated `Bosl2Solid` -- the CSG wrapper -- until T142, and it was the last
    CSG-only annotation in this pipeline: the body is only ever subtracted from and handed back,
    which is the shared contract and nothing more. The declaration was what kept
    `ManfrottoRC2Plate` off the field backend as far as the checker was concerned, after the part
    itself had been converted. Widened on the signature rather than cast at the call site, because
    a cast there would have asserted something untrue about every other caller too.

    Args:
        body: The box solid to cut.
        edges: Edges to mask — an :class:`EdgePlane`, a string, a vector, or a list thereof (default ``"ALL"``).
        except_edges: Edges to explicitly not mask.
        mask: The 3-D edge cutter to apply.
        size: The box's ``(x, y, z)`` size.
        anchor: The anchor *body* was built with (default ``CENTER``).
        center: The box center in body's current frame.
        return_cutter: If True, returns the generated cutter shape instead of cutting it.

    """
    if not (size is not None):
        raise Bosl2ValueError("size= (the box's size) must be given")
    if not (mask is not None):
        raise Bosl2ValueError("mask= (the edge cutter) must be given")
    edge_set = resolve_edges(edges, except_edges or [])
    cutter: "Solid | None" = None
    for axis in range(3):
        for i in range(4):
            if edge_set[axis][i] > 0:
                piece = _orient_mask_along_edge(mask, size, Point(EDGE_OFFSETS[axis][i]))
                cutter = piece if cutter is None else (cutter | piece)
    if cutter is None:
        return None if return_cutter else body
    cutter = cutter.translate(list(center) if center is not None else _anchor_offset_box3(size, anchor))
    if return_cutter:
        return cutter
    return body - cutter


def edge_profile(
    body: "Bosl2Solid",
    edges: EdgeAtom | list[EdgeAtom] = Anchor.ALL,
    except_edges: list[EdgeAtom] | None = None,
    mask: "Path2D | None" = None,
    size: tuple[float, float, float] | None = None,
    *,
    convexity: int = 10,
    anchor: Anchor | Point = CENTER,
    center: Point | None = None,
    return_cutter: bool = False,
) -> "Solid | None":
    """Cut a 2-D mask profile extruded along each selected edge of the box-shaped *body*.

    Args:
        body: The box solid to cut.
        edges: Edges to mask (default ``"ALL"``).
        except_edges: Edges to explicitly not mask.
        mask: The 2-D mask cross-section, as a :class:`~pybosl2.path2d.Path2D`.
        size: The box's ``(x, y, z)`` size.
        convexity: Accepted for signature compatibility; unused.
        anchor: The anchor *body* was built with (default ``CENTER``).
        center: The box center in body's current frame.
        return_cutter: If True, returns the generated cutter shape instead of cutting it.

    """
    _ = convexity
    if not (size is not None):
        raise Bosl2ValueError("size= (the box's size) must be given")
    if not (mask is not None):
        raise Bosl2ValueError("mask= (the 2-D mask path) must be given")
    edge_set = resolve_edges(edges, except_edges or [])
    cutter: "Solid | None" = None
    for axis in range(3):
        for i in range(4):
            if edge_set[axis][i] > 0:
                vec = EDGE_OFFSETS[axis][i]
                length = size[axis] + 0.1
                piece = _extrude_mask_along_edge(mask, length, size, Point(vec))
                cutter = piece if cutter is None else (cutter | piece)
    if cutter is None:
        return None if return_cutter else body
    cutter = cutter.translate(list(center) if center is not None else _anchor_offset_box3(size, anchor))
    if return_cutter:
        return cutter
    return body - cutter


def _corner_set(v: list[int] | Anchor | Point) -> list[int]:
    """Resolve one corner selector to an 8-long 0/1 corner array.

    A corner is selected when, on EVERY axis, the selector is either 0 (don't care) or matches
    that corner's sign -- BOSL2's ``all([for (i=[0:2]) !v[i] || (v[i]==v2[i])])``. Note this is
    an AND over per-axis ORs: written as a flat ``a or b and c or d`` chain Python's precedence
    turns it into an OR of the axes instead, which selects every corner that agrees on any one
    axis (e.g. ``[-1,-1,-1]`` would also pick up ``[1,1,-1]``).
    """
    if isinstance(v, Anchor):
        return v.to_corner_set()
    if isinstance(v, str):  # pragma: no cover
        # defensive: _corners(), the only caller, rejects the string form for both its arguments
        # before it gets here.
        raise Bosl2ValueError(f"Legacy string corner selection is not allowed: {v!r}")
    arr = np.asarray(v, dtype=int)
    return [1 if all(arr[i] == 0 or arr[i] == c[i] for i in range(3)) else 0 for c in CORNER_OFFSETS]


def _corners(
    v: Anchor | list[int] | list[list[int]] | list[Anchor],
    except_: list | None = None,  # type: ignore[type-arg]
) -> list[int]:
    if except_ is None:
        except_ = []
    if isinstance(v, str):
        raise Bosl2ValueError(f"Legacy string corner selection is not allowed: {v!r}")
    if isinstance(except_, str):
        raise Bosl2ValueError(f"Legacy string corner selection is not allowed: {except_!r}")
    # Wrap a SINGLE selector; leave a list of selectors alone. This has to use the same test
    # the edge language uses, not "is v[0] a list": `Anchor.BOTTOM + Anchor.FRONT + Anchor.LEFT`
    # is a Point, so `[that]` looked like a bare selector here and got wrapped a second time,
    # and the bare Point looked like a list of three scalar selectors.
    if isinstance(v, Anchor) or _is_plain_vector(v):
        v = [v]  # type: ignore[assignment]
    if isinstance(except_, Anchor) or _is_plain_vector(except_):
        except_ = [except_]
    summed = [0] * 8
    for x in v:
        cs = _corner_set(x)  # type: ignore[arg-type]
        summed = [summed[i] + cs[i] for i in range(8)]
    normed = [1 if s > 0 else 0 for s in summed]
    if not except_:
        return normed
    exc = [0] * 8
    for x in except_:
        cs = _corner_set(x)
        exc = [exc[i] + cs[i] for i in range(8)]
    return [1 if (normed[i] - (1 if exc[i] > 0 else 0)) > 0 else 0 for i in range(8)]


def _corner_cutter(
    size: tuple[float, float, float],
    corner_vec: list[float],
    radius: float,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
) -> "Bosl2Solid":
    if radius <= 0:
        raise Bosl2ValueError(f"corner_profile(): radius/diameter must be positive, got {radius}.")
    # The cutter is the material a fillet leaves behind: the radius-sided block filling the very
    # corner, minus the sphere the rounded surface follows. The sphere sits at the *inner* point,
    # one radius in from the corner along each axis.
    #
    # This used to build a 2*radius block and put the sphere on the body's corner instead, which
    # inverted the cut: subtracting it scooped out the inside of the solid and left the corner
    # standing. Nothing caught it because the only tests asserted `result is not None`.
    from pybosl2.shapes3d import cuboid, sphere

    corner_pt = [size[i] / 2 * corner_vec[i] for i in range(3)]
    inner_pt = [corner_pt[i] - corner_vec[i] * radius for i in range(3)]

    block = cuboid([radius, radius, radius]).translate(Point([(corner_pt[i] + inner_pt[i]) / 2 for i in range(3)]))
    sph = sphere(radius=radius, fn=fn, fa=fa, fs=fs).translate(Point(inner_pt))
    return block - sph


def _corner_chamfer_cutter(
    size: tuple[float, float, float],
    corner_vec: list[float],
    chamfer: float,
) -> "Bosl2Solid":
    """Return the material a corner chamfer of size *chamfer* removes from a *size* box.

    The kept surface is the one ``cuboid(size, chamfer=chamfer)`` produces: each of the three
    edges meeting at this corner is cut by its own 45 degree plane, and the three planes meet at
    a point. So the cutter is the corner block intersected with the union of the three edge
    chamfer bars -- everything inside the block that at least one of the three planes shaves off.
    """
    if chamfer <= 0:
        raise Bosl2ValueError(f"Mask3D.chamfer(): chamfer must be positive, got {chamfer}.")
    from pybosl2.shapes3d import cuboid

    corner_pt = [size[i] / 2 * corner_vec[i] for i in range(3)]
    inner_pt = [corner_pt[i] - corner_vec[i] * chamfer for i in range(3)]
    block = cuboid([chamfer, chamfer, chamfer]).translate(Point([(corner_pt[i] + inner_pt[i]) / 2 for i in range(3)]))

    wedges: "Solid | None" = None
    for run_axis in range(3):
        edge_vec = list(corner_vec)
        edge_vec[run_axis] = 0.0
        bar = chamfer_edge_mask(length=size[run_axis], chamfer=chamfer)
        bar = _orient_mask_along_edge(bar, size, Point(edge_vec))
        wedges = bar if wedges is None else (wedges | bar)
    assert wedges is not None, "three edges meet at every corner"
    return block & wedges


def corner_profile(
    body: "Bosl2Solid",
    corners: Anchor = Anchor.ALL,
    except_corners: list[Anchor] | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    size: tuple[float, float, float] | None = None,
    mask: "Path2D | None" = None,
    *,
    convexity: int = 10,
    anchor: Anchor | Point = CENTER,
    center: Point | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    return_cutter: bool = False,
) -> "Solid | None":
    """Round each selected corner of the box-shaped *body* to radius *radius*.

    Args:
        body: The box solid to cut.
        corners: Corners to mask — ``"ALL"``/``"NONE"``, a face vector, or a corner vector.
        except_corners: Corners to explicitly not mask.
        radius: Rounding radius.
        diameter: Rounding diameter (alternative to *radius*).
        size: The box's ``(x, y, z)`` size.
        mask: Accepted for call-site compatibility; unused -- corner_profile always rounds.
        convexity: Accepted for signature compatibility; unused.
        anchor: The anchor *body* was built with (default ``CENTER``).
        center: The box center in body's current frame.
        fn: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back
            out to fa/fs.
        fa: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fs=...)`` value applies.
        return_cutter: If True, returns the generated cutter shape instead of cutting it.

    """
    _ = (mask, convexity)
    if radius is None:
        if not (diameter is not None):
            raise Bosl2ValueError("corner_profile(): must give radius or diameter")
        radius = diameter / 2
    rad = float(radius)
    if not (size is not None):
        raise Bosl2ValueError("size= (the box's size) must be given")
    corner_set = _corners(corners, except_corners or [])
    cutter: "Solid | None" = None
    for idx, sel in enumerate(corner_set):
        if sel:
            piece = _corner_cutter(size, CORNER_OFFSETS[idx], rad, fn, fa, fs)
            cutter = piece if cutter is None else (cutter | piece)
    if cutter is None:
        return None if return_cutter else body
    cutter = cutter.translate(list(center) if center is not None else _anchor_offset_box3(size, anchor))
    if return_cutter:
        return cutter
    return body - cutter


def face_profile(
    body: "Bosl2Solid",
    faces: Anchor | list[Anchor] = Anchor.ALL,
    radius: float | None = None,
    diameter: float | None = None,
    size: tuple[float, float, float] | None = None,
    mask: "Path2D | None" = None,
    *,
    convexity: int = 10,
    anchor: Anchor | Point = CENTER,
    center: Point | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    return_cutter: bool = False,
) -> "Solid | None":
    """Round all edges and corners bounding the given face(s) of the box-shaped *body*.

    Args:
        body: The box solid to cut.
        faces: Face(s) to round, e.g. ``TOP``, or ``"ALL"`` (default).
        radius: Rounding radius.
        diameter: Rounding diameter (alternative to *radius*).
        size: The box's ``(x, y, z)`` size.
        mask: The 2-D mask cross-section, as a :class:`~pybosl2.path2d.Path2D`;
            defaults to ``Mask2D.roundover(radius)``.
        convexity: Accepted for signature compatibility; unused.
        anchor: The anchor *body* was built with (default ``CENTER``).
        center: The box center in body's current frame.
        fn: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back
            out to fa/fs.
        fa: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fs=...)`` value applies.
        return_cutter: If True, returns the generated cutter shape instead of cutting it.

    """
    if radius is None:
        if not (diameter is not None):
            raise Bosl2ValueError("face_profile(): must give radius or diameter")
        radius = diameter / 2
    rad = float(radius)
    profile = mask if mask is not None else Mask2D.roundover(rad, fn=fn, fa=fa, fs=fs)
    if return_cutter:
        edge_c = edge_profile(
            body,
            faces,
            mask=profile,
            size=size,
            convexity=convexity,
            anchor=anchor,
            center=center,
            return_cutter=True,
        )
        corner_c = corner_profile(
            body,
            faces,  # type: ignore[arg-type]
            radius=rad,
            size=size,
            convexity=convexity,
            anchor=anchor,
            center=center,
            fn=fn,
            fa=fa,
            fs=fs,
            return_cutter=True,
        )
        if edge_c is None:
            return corner_c
        if corner_c is None:
            return edge_c
        return edge_c | corner_c

    body = edge_profile(body, faces, mask=profile, size=size, convexity=convexity, anchor=anchor, center=center)  # type: ignore[assignment]
    return corner_profile(
        body,
        faces,  # type: ignore[arg-type]
        radius=rad,
        size=size,
        convexity=convexity,
        anchor=anchor,
        center=center,
        fn=fn,
        fa=fa,
        fs=fs,
    )


#: Steepest lean from vertical a teardrop profile may reach, in degrees. 45 is what an FDM
#: printer bridges without support, and is `os_teardrop`'s `max_angle` default.
_MAX_LEAN = 45.0


class Mask2D:
    """The 2-D cutter cross-sections (BOSL2's ``mask2d_*`` family), as factories returning a Path2D.

    Each returns the profile you sweep along an edge to cut it -- pass one as the *mask* of
    :meth:`~pybosl2.shapes3d.base.Bosl2Solid.edge_profile` /
    :meth:`~pybosl2.shapes3d.base.Bosl2Solid.corner_profile`, or extrude it yourself. The BOSL2 spellings
    (``mask2d_roundover`` and friends) remain as aliases of these.

    Examples:
        .. pythonscad-example::

            from pybosl2 import Anchor, Mask2D, cuboid

            cuboid([30, 30, 20]).edge_profile(edges=[Anchor.TOP], mask=Mask2D.roundover(4)).show()

    """

    @staticmethod
    def roundover(
        radius: float | None = None,
        inset: float | tuple[float, float] = 0.0,
        excess: float = 0.01,
        diameter: float | None = None,
        *,
        mask_angle: float = 90,
        flat_top: bool | None = None,
        height: float | None = None,
        cut: float | None = None,
        joint: float | None = None,
        quarter_round: bool = False,
        clip_angle: float | None = None,
        anchor: Anchor | Sequence[float] = Anchor.CENTER,
        spin: float = 0,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
    ) -> "Path2D":
        """Return the 2-D cutter cross-section that rounds an edge off with a circular arc.

        The corner sits at the origin with the first face along +X and the second *mask_angle*
        degrees counterclockwise from it, which is the frame BOSL2 documents every 2-D mask
        against. At the default right angle that is the +X/+Y quadrant.

        **Four spellings of one size, and two of them may be combined.** ``radius``/``diameter``,
        ``cut`` and ``joint`` are three measures of the same circle, so exactly one of those may
        be given (SPEC C-21). ``height`` is a fourth, and it is the one that makes roundings on
        edges of *different* angle meet at the same level -- the base of a prismoid, where
        matching the radius or the joint would not, because those are measured in directions the
        edges do not share. Unusually for this library, ``height`` may be given *together* with
        the radius: the two then fix *clip_angle*, through the one relation the whole resolution
        rests on,

        ``height = radius * (cos(mask_angle) + sin(clip_angle))``

        so any two of radius, height and ``clip_angle`` determine the third, and all three
        together over-determine it and raise.

        Args:
            radius: Rounding radius.
            inset: Scalar or ``(x, y)`` inset of the rounding from the corner, which turns the
                rounding into a bead (default 0).
            excess: Amount the flat sides extend past the origin, for a clean boolean cut (default 0.01).
            diameter: Rounding diameter (alternative to *radius*).
            mask_angle: Angle between the two faces meeting at the edge, in degrees (default 90).
                Below 90 is an acute edge and above it an obtuse one -- the rounding meets each
                face ``radius / tan(mask_angle / 2)`` from the corner, so an acute edge needs a
                wider mask for the same radius (SPEC B2-1).
            flat_top: Cut the far side of the mask off square -- keeping it at the corner's own
                height -- instead of carrying it perpendicular to the second face. A no-op at
                ``mask_angle=90``, where the two are the same point, and the default follows
                *quarter_round*: on by default with it, off without it, as upstream does.
            height: How far up the second face the mask reaches, excluding the inset and the
                excess; an alternative to *radius* for matching roundings across edges of
                different angle, and the one spelling that may also be combined with the radius.
            cut: How deep into the corner the arc bites, measured along the bisector
                (alternative to *radius*).
            joint: How far along each face the arc meets it (alternative to *radius*). Equal to
                the radius only at a right angle.
            quarter_round: Draw a quarter circle of *radius* whatever the edge angle, rather than
                an arc tangent to both faces (default False). This gives every edge of a solid
                the same mask height without a *height* calculation, and needs *radius* or
                *diameter* -- a quarter circle has no joint or cut to be measured by. Paired with
                an *inset* it wants *flat_top*, which is why that is its default.
            clip_angle: Cut the shallow bottom of the arc off where the circle's own tangent leans
                this many degrees from vertical, and slide what is left back down onto the face
                (default: no clipping). This caps the overhang a printer sees under a bottom
                rounding. Must be above ``mask_angle - 90`` -- above 0 for *quarter_round* -- and
                at most 90, which is the whole arc.
            anchor: Which point of the profile to bring to the origin (default
                ``Anchor.CENTER``). Measured against the outline itself, as BOSL2's
                ``attachable(path=...)`` does, so the anchor lands *on* the profile (SPEC C-10).
            spin: Degrees about Z, applied after the anchor move.
            fn: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fn=...)`` value applies; ``fn=0`` opts
                back out to fa/fs.
            fa: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
            fs: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

        Returns:
            A :class:`~pybosl2.path2d.Path2D` of the 2-D cutter cross-section.

        Raises:
            Bosl2ValueError: If no size is given, if two spellings of the one circle conflict, if
                all three of radius, *height* and *clip_angle* are given, if *height* is taller
                than the whole arc, if *quarter_round* is asked for without a radius, or if
                *mask_angle*, *clip_angle* or *excess* is out of range.

        Examples:
            The same radius on an acute edge and an obtuse one, extruded so the two
            cross-sections can be compared -- the acute one is far the wider of the two, because
            the rounding has further to go along each face before it meets them:

            .. pythonscad-example::

                from pybosl2 import Mask2D
                from pybosl2.flat import polygon

                sharp = polygon(Mask2D.roundover(4, mask_angle=60)).linear_extrude(height=10)
                blunt = polygon(Mask2D.roundover(4, mask_angle=120)).linear_extrude(height=10)
                (sharp | blunt.right(20)).show()

            One height on three different edges, which is what ``height`` is for -- the three
            masks reach the same way up their second face, so roundings cut with them line up
            where the edges meet:

            .. pythonscad-example::

                from pybosl2 import Mask2D
                from pybosl2.flat import polygon

                row = [
                    polygon(Mask2D.roundover(height=5, mask_angle=angle)).linear_extrude(height=4).right(14 * i)
                    for i, angle in enumerate((60, 90, 135))
                ]
                (row[0] | row[1] | row[2]).show()

            A bottom rounding clipped at 45 degrees from vertical, beside the unclipped arc of the
            same radius -- the clipped one stops before the overhang gets shallower than a printer
            can bridge, and the rest of the profile slides down to meet the face:

            .. pythonscad-example::

                from pybosl2 import Mask2D
                from pybosl2.flat import polygon

                whole = polygon(Mask2D.roundover(6)).linear_extrude(height=4)
                capped = polygon(Mask2D.roundover(6, clip_angle=45)).linear_extrude(height=4)
                (whole | capped.right(12)).show()

        """
        from pybosl2.path2d import Path2D, arc

        who = "Mask2D.roundover()"
        _check_roundover_options(
            size=radius if radius is not None else diameter,
            height=height,
            excess=excess,
            mask_angle=mask_angle,
            quarter_round=quarter_round,
            clip_angle=clip_angle,
            who=who,
        )
        square = quarter_round if flat_top is None else flat_top
        ins = inset if isinstance(inset, tuple) else (float(inset), float(inset))
        rad_a = math.radians(mask_angle)
        circle = _roundover_radius(_pick_radius(radius=radius, diameter=diameter), cut, joint, mask_angle, who)
        # `height` is measured to the top of the mask, and which point that is depends on the
        # other two options. `flat_top` carries the far side back horizontally, and an obtuse
        # edge throws the perpendicular offset downwards, so in both of those the arc's own top
        # is the highest point. On an acute edge without `flat_top` the offset goes *up* instead,
        # by `inset.x * cos(mask_angle)`, and the arc has to start that much lower for the corner
        # it lifts to land where the caller asked. The teardrop's correction has the opposite
        # sign and the opposite condition, because it measures to a different point.
        reach = height if height is None or square or mask_angle >= 90 else height - ins[0] * math.cos(rad_a)
        rad, clip = _roundover_dimensions(circle, reach, clip_angle, mask_angle, who)
        skirt, bent, sweep = _roundover_corner(rad, mask_angle, ins, quarter_round, who)
        under, past = _mask_skirt(skirt, mask_angle, ins, excess, square)
        # The arc gets its share of a full circle's fragments: `180 - mask_angle` of 360, or a
        # flat 90 for a quarter round, which is what makes that one's height angle-independent.
        # Rounding the full count up to a multiple of four first is what the right-angled version
        # did, and keeping it means the 90-degree mask is unchanged to the last digit -- the arc
        # is the same five segments it has always been.
        full = quantup(_frag_count(rad, fn, fa, fs), 4)
        steps = max(1, int(full * sweep / 360.0))
        bend = arc(corner=Path2D(bent), radius=rad, count=steps + 1).to_list
        if clip < 90.0:
            lean = 1.0 - math.sin(math.radians(clip))
            slide = (0.0 if mask_angle == 90 else rad * lean / math.tan(rad_a), rad * lean)
            bend = _clip_rounding(bend, ins[1], rad, clip, slide, who)
            past = [past[0] - slide[0], past[1] - slide[1]]
        return _place_mask2d([[bend[-1][0], -excess], under, past, *bend], anchor, spin)

    @staticmethod
    def chamfer(
        width: float | None = None,
        height: float | None = None,
        excess: float = 0.01,
        *,
        x: float | None = None,
        y: float | None = None,
        edge: float | None = None,
        angle: float | None = None,
        inset: float | tuple[float, float] = 0.0,
        mask_angle: float = 90,
        flat_top: bool = False,
        anchor: Anchor | Sequence[float] = Anchor.CENTER,
        spin: float = 0,
    ) -> "Path2D":
        """Return the 2-D cutter cross-section for chamfering an edge, stated any of six ways.

        The corner sits at the origin with the first face along +X and the second *mask_angle*
        degrees counterclockwise from it, which is the frame BOSL2 documents every 2-D mask
        against. At the default right angle that is the +X/+Y quadrant.

        **These are four quantities, not two under two names.** ``width`` and ``height`` measure
        the slanted face -- its horizontal run and its vertical rise -- while ``x`` and ``y``
        measure the set-backs *along the two faces*, which is what the corner is built from:

        * ``x = width + y * cos(mask_angle)``
        * ``y = height / sin(mask_angle)``

        At ``mask_angle=90`` the cosine vanishes and the sine is one, so the two pairs coincide --
        which is why this profile could name its legs ``width``/``height`` for as long as a right
        angle was the only edge it could build (SPEC S-26c).

        Args:
            width: Horizontal run of the slanted face. Upstream's ``w``/``width``.
            height: Vertical rise of the slanted face. Upstream's ``h``/``height``.
            excess: Amount the flat sides extend past the origin, for a clean cut (default 0.01).
            x: Set-back along the first face.
            y: Set-back along the second face.
            edge: Length of the slanted face itself.
            angle: The slant's lean away from vertical, in degrees. Defaults to
                ``mask_angle / 2``, which is the symmetric chamfer.
            inset: Scalar or ``(x, y)`` inset of the chamfer from the corner (default 0).
            mask_angle: Angle between the two faces meeting at the edge, in degrees (default 90).
            flat_top: Cut the far side of the mask off square, keeping it at the corner's own
                height, instead of carrying it perpendicular to the second face. A no-op at
                ``mask_angle=90``.
            anchor: Which point of the profile to bring to the origin (default
                ``Anchor.CENTER``). Measured against the outline itself, as BOSL2's
                ``attachable(path=...)`` does, so the anchor lands *on* the profile (SPEC C-10).
            spin: Degrees about Z, applied after the anchor move.

        Returns:
            A :class:`~pybosl2.path2d.Path2D` of the 2-D cutter cross-section.

        Raises:
            Bosl2ValueError: If nothing says how big the chamfer is, if what is given
                over-determines it, if a dimension is not positive, if *mask_angle* is not
                strictly between 0 and 180, or if the chamfer cannot fit on an edge of that angle.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Anchor, Mask2D, cuboid

                cuboid([30, 30, 20]).edge_profile(edges=[Anchor.TOP], mask=Mask2D.chamfer(4)).show()

            The same slant length laid on an acute edge and an obtuse one. Stating the chamfer by
            its ``edge`` is the spelling that keeps the slanted face itself the same size as the
            angle changes:

            .. pythonscad-example::

                from pybosl2 import Mask2D
                from pybosl2.flat import polygon

                sharp = polygon(Mask2D.chamfer(edge=6, mask_angle=60)).linear_extrude(height=10)
                blunt = polygon(Mask2D.chamfer(edge=6, mask_angle=120)).linear_extrude(height=10)
                (sharp | blunt.right(16)).show()

        """
        _check_mask_angle(mask_angle, "Mask2D.chamfer()")
        x_val, y_val = _chamfer_legs(width, height, x, y, edge, angle, mask_angle, "Mask2D.chamfer()")
        ins = inset if isinstance(inset, tuple) else (float(inset), float(inset))
        # The two legs are independent here, which is what separates a chamfer from the other two
        # treatments: a roundover and a cove each meet both faces at one distance derived from the
        # radius, and a chamfer is told each leg. So the corner takes both.
        # Upstream's two fit checks, which only ever fired at an angle this port could not build.
        # The first is the chamfer itself: measured along the faces, the first leg has to reach
        # further in x than the second leg's x-component, or the slanted face doubles back across
        # the corner and the "chamfer" is a sliver on the wrong side of it. It is automatic at a
        # right angle, where that component is zero, and at any obtuse angle, where it is
        # negative -- which is why a port that built only right angles never needed it.
        if not x_val > y_val * math.cos(math.radians(mask_angle)):
            raise Bosl2ValueError(
                f"Mask2D.chamfer(): a chamfer setting back {x_val:.4f} along the first face and "
                f"{y_val:.4f} along the second does not fit on an edge of mask_angle "
                f"{mask_angle} -- the slanted face doubles back across the corner. The first "
                f"set-back must exceed {y_val * math.cos(math.radians(mask_angle)):.4f} here; "
                f"lengthen it, or shorten the second."
            )
        corner = _mask_corner(mask_angle, x_val, ins, second=y_val)
        # The second is the inset: a large enough y inset carries the corner back past the origin
        # on an obtuse edge, where `inset.y / tan(mask_angle)` is negative.
        if not corner[2][0] > 0:
            raise Bosl2ValueError(
                f"Mask2D.chamfer(): inset {ins} carries the corner back past the origin on an "
                f"edge of mask_angle {mask_angle}, so there is no chamfer left to cut. Reduce the "
                f"y inset or add x inset to make space."
            )
        under, past = _mask_skirt(corner, mask_angle, ins, excess, flat_top)
        return _place_mask2d([[corner[2][0], -excess], under, past, corner[0], corner[2]], anchor, spin)

    @staticmethod
    def cove(
        radius: float | None = None,
        excess: float = 0.01,
        diameter: float | None = None,
        *,
        inset: float | tuple[float, float] = 0.0,
        mask_angle: float = 90,
        flat_top: bool | None = None,
        height: float | None = None,
        bulge: float | None = None,
        quarter_round: bool = False,
        anchor: Anchor | Sequence[float] = Anchor.CENTER,
        spin: float = 0,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
    ) -> "Path2D":
        """Return the 2-D cutter cross-section for a concave corner fillet (cove).

        The corner sits at the origin with the first face along +X and the second *mask_angle*
        degrees counterclockwise from it, which is the frame BOSL2 documents every 2-D mask
        against. At the default right angle that is the +X/+Y quadrant.

        A cove's arc is centred on the vertex, so it meets each face *radius* from the corner
        whatever the angle between them -- unlike :meth:`Mask2D.roundover`, which is tangent to
        both and so meets them further out as the edge sharpens. What the angle changes is how
        much of the disc the sector spans.

        **Three of the arguments exist for one problem.** Coves cut along the edges of one face
        only mate if they are all the same height, and a plain scoop's height is
        ``radius * sin(mask_angle)``, which every differing edge angle gets wrong. *height* fixes
        the mask's top where you ask for it; on an obtuse edge, though, a vertex-centred arc
        crests in the *middle* of the scoop rather than at its end, so a plain cove of the right
        height still will not meet its neighbour. *flat_top* and *quarter_round* are the two ways
        out, and they differ in the shape, not the height: a flat top keeps the scoop and runs a
        straight segment from it out to the corner, while a quarter round replaces the scoop with
        a quarter circle whose height is the radius at every angle. *bulge* is a third way, and
        the one that keeps a single curve: it lifts the arc off the circle so the deepest point
        moves back to the corner.

        Args:
            radius: Cove radius.
            excess: Amount the flat sides extend past the origin, for a clean cut (default 0.01).
            diameter: Cove diameter (alternative to *radius*; giving both is an error). `roundover`
                has taken both spellings for releases and this took only the radius, which SPEC
                D-5 asks of every dimension with two conventional names.
            inset: Scalar or ``(x, y)`` inset of the scoop from the corner (default 0).
            mask_angle: Angle between the two faces meeting at the edge, in degrees (default 90).
                The scoop's arc is centred on the corner itself, so -- unlike a roundover -- it
                meets each face at exactly *radius* whatever the angle; what the angle changes is
                how much of the disc the sector spans (SPEC B2-1).
            flat_top: Cut the far side of the mask off square, keeping it at the corner's own
                height, instead of carrying it perpendicular to the second face. Defaults to
                *quarter_round*, which is BOSL2's default and the only one a quarter round works
                with. On an **obtuse** edge this does more than turn the skirt: the scoop becomes
                the 90-degree arc from the top of the circle, and a straight run carries the
                profile from there to the corner, so the mask is at its full height at the end
                rather than in the middle. A no-op at ``mask_angle=90``.
            height: The height of the mask, excluding *inset* and *excess* -- an alternative to
                the radius, for coves that have to agree across edges of different angles. The
                finished mask's highest point is ``inset.y + height`` exactly, whatever
                *mask_angle*, *flat_top* and *quarter_round* do; with *bulge*, which moves the arc
                off the circle it was measured on, it is where the scoop meets the second face.
            bulge: Draw the scoop as the arc through a point this far off the straight chord
                between its two ends, rather than as an arc of the circle. The scoop then meets
                the faces at some angle other than square, which is what lets it keep its
                greatest depth at the corner on an obtuse edge. ``radius * (1 -
                cos(mask_angle / 2))`` -- the sagitta -- is the one bulge that gives the circular
                cove back.
            quarter_round: Cut a quarter circle of the given radius instead of the sector, making
                the mask's height the radius at every edge angle (default False). Sets *flat_top*
                unless you say otherwise. Past 135 degrees the quarter circle's lower end would
                fall behind the corner, so the whole arc slides along the first face until that
                end reaches it.
            anchor: Which point of the profile to bring to the origin (default
                ``Anchor.CENTER``). Measured against the outline itself, as BOSL2's
                ``attachable(path=...)`` does, so the anchor lands *on* the profile (SPEC C-10).
            spin: Degrees about Z, applied after the anchor move.
            fn: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fn=...)`` value applies; ``fn=0`` opts
                back out to fa/fs.
            fa: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
            fs: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

        Returns:
            A :class:`~pybosl2.path2d.Path2D` of the 2-D cutter cross-section.

        Raises:
            Bosl2ValueError: If no size is given, if two measures of it are, if *bulge* is not
                positive, if *mask_angle* is not strictly between 0 and 180, or if the inset
                leaves the scoop no room at that angle.

        Examples:
            The same radius scooped out of an acute edge and an obtuse one, extruded so the two
            can be compared -- here it is the *sector* that changes, not where the scoop meets
            the faces:

            .. pythonscad-example::

                from pybosl2 import Mask2D
                from pybosl2.flat import polygon

                sharp = polygon(Mask2D.cove(4, mask_angle=60)).linear_extrude(height=10)
                blunt = polygon(Mask2D.cove(4, mask_angle=120)).linear_extrude(height=10)
                (sharp | blunt.right(16)).show()

            The three answers to one obtuse edge, all 5 tall: the plain scoop, which reaches that
            height in the middle of the arc and so cannot meet a neighbour; the flat top, which
            carries it to the corner straight; and the quarter round, which keeps a single curve:

            .. pythonscad-example::

                from pybosl2 import Mask2D
                from pybosl2.flat import polygon

                plain = Mask2D.cove(height=5, mask_angle=135)
                flat = Mask2D.cove(height=5, mask_angle=135, flat_top=True)
                round4 = Mask2D.cove(radius=5, mask_angle=135, quarter_round=True)
                bars = [polygon(p).linear_extrude(height=6) for p in (plain, flat, round4)]
                (bars[0] | bars[1].right(24) | bars[2].right(48)).show()

            *bulge* at the sagitta is the circular cove; below it the scoop flattens towards the
            chamfer between the same two contacts, and above it deepens:

            .. pythonscad-example::

                import math

                from pybosl2 import Mask2D
                from pybosl2.flat import polygon

                sagitta = 6 * (1 - math.cos(math.radians(45)))
                shapes = [
                    polygon(Mask2D.cove(6, bulge=b)).linear_extrude(height=8)
                    for b in (sagitta / 3, sagitta, sagitta * 1.6)
                ]
                (shapes[0] | shapes[1].right(14) | shapes[2].right(28)).show()

        """
        who = "Mask2D.cove()"
        _check_mask_angle(mask_angle, who)
        if bulge is not None and not bulge > 0:
            raise Bosl2ValueError(
                f"{who}: bulge must be positive, got {bulge}. It is how far the scoop is pushed "
                f"off the straight chord between its ends, so zero is that chord -- a chamfer."
            )
        square = quarter_round if flat_top is None else flat_top
        ins = inset if isinstance(inset, tuple) else (float(inset), float(inset))
        # The arc is centred on the corner, so it bulges *away* from it and the mask scoops the
        # corner out -- which is what a cove is. Centred at `(radius, radius)` and swept 180..270,
        # as this was until T89, it is `Mask2D.roundover`'s arc exactly: the two came out the same
        # polygon, cove differing only by two duplicated vertices, so `cove_edges` rounded rather
        # than coved. The areas say which is which -- a roundover takes `r^2 - pi*r^2/4` off the
        # corner and a cove takes the quarter-disc `pi*r^2/4` itself.
        size = _pick_radius(radius=radius, diameter=diameter)
        rad = _cove_radius(size, height, ins, mask_angle, bulge, quarter_round, square, who)
        corner, ends, centre, sweep = _cove_corner(rad, mask_angle, ins, bulge, quarter_round, square, who)
        under, past = _mask_skirt(corner, mask_angle, ins, excess, square)
        scoop = _cove_scoop(ends, centre, rad, sweep, bulge, fn, fa, fs)
        return _place_mask2d([[ends[1][0], -excess], under, past, *scoop], anchor, spin)

    @staticmethod
    def tear(
        radius: float | None = None,
        angle: float = 45,
        excess: float = 0.01,
        *,
        diameter: float | None = None,
        height: float | None = None,
        cut: float | None = None,
        joint: float | None = None,
        inset: float | tuple[float, float] = 0.0,
        mask_angle: float = 90,
        flat_top: bool = False,
        anchor: Anchor | Sequence[float] = Anchor.CENTER,
        spin: float = 0,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
    ) -> "Path2D":
        """Return the 2-D cutter cross-section that rounds an edge without a steep overhang.

        A teardrop is :meth:`Mask2D.roundover` with its shallow end cut off: the arc is kept only
        while it leans less than *angle* from **vertical**, and from there a straight run at
        exactly that lean carries it to the face. That is what makes the edge printable, since
        nothing on the cut ever leans further from vertical than *angle*.

        **The default hides which way *angle* is measured.** From vertical, 45 degrees is also 45
        from horizontal, so only another value tells the two readings apart: ``angle=20`` ends on
        a run 20 degrees from vertical, which is 70 from horizontal, not 20.

        The corner sits at the origin with the first face along +X and the second *mask_angle*
        degrees counterclockwise, the frame every 2-D mask in this port is documented against.

        **Five names, one arc.** ``radius``/``diameter``, ``height``, ``cut`` and ``joint`` are
        four measures of the same profile, so exactly one may be given (SPEC C-21);
        :func:`_teardrop_dimensions` sets out how each is measured.

        Args:
            radius: Radius of the teardrop's arc. One of this, *diameter*, *height*, *cut* or
                *joint* must be given.
            angle: The furthest the cut may lean from **vertical**, in degrees (default 45).
                Must be under 90, and over ``mask_angle - 90`` -- which is negative on an acute
                edge, where upstream allows zero and negative angles too.
            excess: How far past each face the flat sides run, so the boolean comes out clean.
            diameter: Twice *radius*.
            height: How far up the second face the mask reaches.
            cut: How deep into the corner the arc bites, measured along the bisector.
            joint: How far along each face the arc meets it.
            inset: Move the corner this far out of the material, ``(x, y)`` or one value for both.
            mask_angle: Angle between the two faces meeting at the edge (default 90).
            flat_top: Cut the far side off square rather than following the second face, so masks
                of different angles meet at the same height.
            anchor: Which point of the profile to bring to the origin (default ``Anchor.CENTER``).
                Measured against the outline itself, as BOSL2's ``attachable(path=...)`` does, so
                the anchor lands *on* the profile (SPEC C-10).
            spin: Degrees about Z, applied after the anchor move.
            fn: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fn=...)`` value applies; ``fn=0`` opts
                back out to fa/fs.
            fa: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
            fs: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

        Returns:
            A :class:`~pybosl2.path2d.Path2D` of the 2-D cutter cross-section.

        Raises:
            Bosl2ValueError: If no dimension or more than one is given, if *angle* is outside what
                the edge can hold, or if *mask_angle* is not a possible edge (SPEC E-4).

        Example:
            The same radius on a right-angled edge and an acute one, extruded so the
            straight run each profile ends on is visible.

            .. code-block:: python

                from pybosl2 import Mask2D
                from pybosl2.flat import polygon

                square = polygon(Mask2D.tear(4)).linear_extrude(height=10)
                sharp = polygon(Mask2D.tear(4, mask_angle=60)).linear_extrude(height=10)
                (square | sharp.right(14)).show()

        """
        from pybosl2.path2d import arc

        _check_mask_angle(mask_angle, "Mask2D.tear()")
        if not -excess <= 0:
            raise Bosl2ValueError(f"Mask2D.tear(): excess must be non-negative, got {excess}.")
        ins = inset if isinstance(inset, tuple) else (float(inset), float(inset))
        _check_teardrop_angle(angle, mask_angle, "Mask2D.tear()")
        dist, rad = _teardrop_dimensions(
            radius, diameter, height, cut, joint, ins, mask_angle, flat_top, "Mask2D.tear()"
        )
        corner = _mask_corner(mask_angle, dist, ins)
        under, past = _mask_skirt(corner, mask_angle, ins, excess, flat_top)
        # The arc is tangent to the first face at `corner[2]`, so its centre is `rad` above that
        # point, and the angle round the centre runs from `mask_angle - 270` (where it touches the
        # second face) to -90 (where it touches the first).
        center = [corner[2][0], corner[2][1] + rad]
        start = mask_angle - 270.0
        # Travelling along the arc, the tangent leads by 90 degrees, so the point where the arc
        # leans exactly *angle* from horizontal is the one at `angle - 180` round the centre.
        # Upstream finds it by dropping sampled points whose chord is already shallower, which
        # lands on a vertex near this one; taking it exactly is what keeps the steepest overhang
        # equal to *angle* at every resolution rather than merely close to it.
        stop = angle - 180.0
        # The arc's share of a full circle's fragments is its share of a full turn. Rounding the
        # full count up to a multiple of eight first is what keeps the default 45-degree sweep on
        # the same vertices it has had since T90.
        full = quantup(_frag_count(rad, fn, fa, fs), 8)
        steps = max(1, int(full * (stop - start) / 360.0))
        bend = arc(center=center, radius=rad, start=start, angle=stop - start, count=steps + 1).to_list
        # From the arc's end, straight at `angle - 90` until it meets the first face.
        lean = math.radians(angle - 90.0)
        run = (ins[1] - bend[-1][1]) / math.sin(lean)
        tip = [bend[-1][0] + run * math.cos(lean), ins[1]]
        return _place_mask2d([[tip[0], -excess], under, past, *bend, tip], anchor, spin)

    @staticmethod
    def step(
        width: float,
        height: float | None = None,
        excess: float = 0.01,
        *,
        anchor: Anchor | Sequence[float] = Anchor.CENTER,
        spin: float = 0,
    ) -> "Path2D":
        """Return the 2-D cutter cross-section for cutting a step profile in a corner.

        A square step needs one number; give *height* only for a rectangular one. It used to
        require both, which SPEC D-2 allows only with a written justification and there is none:
        a step as deep as it is wide is the ordinary case.

        Args:
            width: Step width. The one thing no default can invent.
            height: Step height (default: *width*, a square step).
            excess: Amount the flat sides extend past the origin, for a clean cut (default 0.01).
            anchor: Which point of the profile to bring to the origin (default
                ``Anchor.CENTER``). Measured against the outline itself, as BOSL2's
                ``attachable(path=...)`` does, so the anchor lands *on* the profile (SPEC C-10).
            spin: Degrees about Z, applied after the anchor move.

        Returns:
            A :class:`~pybosl2.path2d.Path2D` of the 2-D cutter cross-section.

        Raises:
            Bosl2ValueError: If *width* or a given *height* is not positive.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Anchor, Mask2D, cuboid

                cuboid([30, 30, 20]).edge_profile(edges=[Anchor.TOP], mask=Mask2D.step(4)).show()

        """
        if not (width > 0):
            raise Bosl2ValueError(f"Mask2D.step(): width must be positive, got {width}.")
        height = width if height is None else float(height)
        if not (height > 0):
            raise Bosl2ValueError(f"Mask2D.step(): height must be positive, got {height}.")
        # The rectangular notch this cuts out of the corner, extended by `excess` on the two outer
        # sides so the boolean is clean.
        #
        # This traced (width, -excess) -> (-excess, -excess) -> (-excess, height) -> (0, height)
        # -> (0, 0) -> (width, 0), which returns along the notch's *own* edges and so encloses only
        # an L-shaped sliver `excess` thick: a 4 x 4 step enclosed 0.08 mm^2 instead of 16, and cut
        # nothing at all. Nothing caught it because the test asserted the point count and not the
        # area (PLAN X-8).
        pts = [
            [-excess, -excess],
            [width, -excess],
            [width, height],
            [-excess, height],
        ]
        return _place_mask2d(pts, anchor, spin)

    @staticmethod
    def groove(
        width: float,
        depth: float | None = None,
        chamfer: float = 0.0,
        round_radius: float = 0.0,
        excess: float = 0.01,
        *,
        anchor: Anchor | Sequence[float] = Anchor.CENTER,
        spin: float = 0,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
    ) -> "Path2D":
        """Return the 2-D cutter cross-section for cutting a slot or groove.

        Only *width* is required (SPEC D-2, P-3): half the width is the depth that reads as a
        groove rather than a slot, so that is what it derives when you do not say.

        Args:
            width: Groove width. The one thing no default can invent.
            depth: Groove depth (default: half the width).
            chamfer: Groove chamfer offset (unused, kept for compatibility).
            round_radius: Groove corner rounding radius (unused, kept for compatibility).
            excess: Amount the flat sides extend past the origin, for a clean cut (default 0.01).
            anchor: Which point of the profile to bring to the origin (default
                ``Anchor.CENTER``). Measured against the outline itself, as BOSL2's
                ``attachable(path=...)`` does, so the anchor lands *on* the profile (SPEC C-10).
            spin: Degrees about Z, applied after the anchor move.
            fn: Arc smoothness override -- fixed fragment count. Omitted, the ambient ``use_defaults(fn=...)`` value
                applies; ``fn=0`` opts back out to fa/fs.
            fa: Arc smoothness override -- minimum fragment angle. Omitted, the ambient ``use_defaults(fa=...)`` value
                applies.
            fs: Arc smoothness override -- minimum fragment size. Omitted, the ambient ``use_defaults(fs=...)`` value
                applies.

        Returns:
            A :class:`~pybosl2.path2d.Path2D` of the 2-D cutter cross-section.

        Raises:
            Bosl2ValueError: If *width* or a given *depth* is not positive.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Anchor, Mask2D, cuboid

                cuboid([30, 30, 20]).edge_profile(edges=[Anchor.TOP], mask=Mask2D.groove(4)).show()

        """
        if not (width > 0):
            raise Bosl2ValueError(f"Mask2D.groove(): width must be positive, got {width}.")
        depth = width / 2 if depth is None else float(depth)
        if not (depth > 0):
            raise Bosl2ValueError(f"Mask2D.groove(): depth must be positive, got {depth}.")
        _ = (chamfer, round_radius, fn, fa, fs)
        half_w = width / 2.0
        # The channel itself, filled. Until T89 this traced the channel's *outline* -- up one wall,
        # along the floor, down the other, and back around an outer rectangle one `excess` bigger --
        # which closes into a hairline frame of thickness `excess` enclosing almost nothing, so the
        # cutter scratched rather than grooved: 2.4mm^3 off a 30x30x20 box where a roundover of the
        # same size took 396. The floor sits at y=0 so that `depth` is measured from the face, and
        # only the mouth carries the excess, because only the mouth leaves the solid.
        pts = [
            [-half_w, 0.0],
            [half_w, 0.0],
            [half_w, depth + excess],
            [-half_w, depth + excess],
        ]
        return _place_mask2d(pts, anchor, spin)


class Mask3D:
    """The ready-made 3-D cutter solids (BOSL2's ``mask3d_*`` family), as factories.

    Unlike :class:`Mask2D`, these are whole solids: subtract one from your shape to cut every
    selected edge or corner at once. The BOSL2 spellings remain as aliases of these.

    Examples:
        .. pythonscad-example::

            from pybosl2 import Mask3D, cuboid

            (cuboid([30, 30, 30]) - Mask3D.roundover(4, size=(30, 30, 30))).show()

    """

    @staticmethod
    def roundover(
        radius: float | None = None,
        *,
        size: tuple[float, float, float],
        diameter: float | None = None,
        corners: Anchor = Anchor.ALL,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
    ) -> "Solid":
        """Return the 3-D cutter that rounds the corners and edges of a box of the given size.

        `size` is the box being cut, so it is only ever needed when you build the cutter yourself.
        Reaching for :meth:`~pybosl2.shapes3d.base.CsgSolid.round_edges` instead is both shorter
        and safer -- the solid already knows its own box and fills this in (SPEC S-26a, S-26b)::

            solid.round_edges(Anchor.TOP, radius=3)

        Args:
            radius: Rounding radius.
            size: Size of the box being cut, ``(x, y, z)``. Keyword-only, because it describes the
                *parent*, not the treatment.
            diameter: Rounding diameter (alternative to *radius*; giving both is an error).
            corners: Corners to select.
            fn: Arc smoothness override -- fixed fragment count. Omitted, the ambient ``use_defaults(fn=...)`` value
                applies; ``fn=0`` opts back out to fa/fs.
            fa: Arc smoothness override -- minimum fragment angle. Omitted, the ambient ``use_defaults(fa=...)`` value
                applies.
            fs: Arc smoothness override -- minimum fragment size. Omitted, the ambient ``use_defaults(fs=...)`` value
                applies.

        Returns:
            The cutter solid; subtract it from the box to round it.

        Raises:
            Bosl2ValueError: If neither radius nor diameter is given, if both are, or if *corners*
                selects nothing.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Mask3D, cuboid

                (cuboid([30, 30, 30]) - Mask3D.roundover(4, size=(30, 30, 30))).show()

        """
        from pybosl2.shapes3d import cuboid

        r = _pick_radius(radius=radius, diameter=diameter)
        if r is None:
            raise Bosl2ValueError("Mask3D.roundover(): give radius= or diameter=.")
        body = cuboid(size)
        cutter = corner_profile(
            body,
            corners=corners,
            radius=r,
            size=size,
            fn=fn,
            fa=fa,
            fs=fs,
            return_cutter=True,
        )
        if cutter is None:
            raise Bosl2ValueError(
                "Mask3D.roundover(): corners= selected no corners, so there is nothing to round; "
                "pass an Anchor naming at least one corner."
            )
        return cutter

    @staticmethod
    def chamfer(
        chamfer: float,
        *,
        size: tuple[float, float, float],
        corners: Anchor = Anchor.ALL,
    ) -> "Solid":
        """Return the 3-D cutter that chamfers the corners and edges of a box of the given size.

        As with :meth:`roundover`, `size` describes the box being cut;
        :meth:`~pybosl2.shapes3d.base.CsgSolid.chamfer_edges` fills it in for you (SPEC S-26a).

        Args:
            chamfer: Chamfer distance.
            size: Size of the box being cut, ``(x, y, z)``. Keyword-only -- it describes the
                *parent*, not the treatment.
            corners: Corners to select.

        Returns:
            The cutter solid; subtract it from the box to chamfer it.

        Raises:
            Bosl2ValueError: If *corners* selects nothing.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Mask3D, cuboid

                (cuboid([30, 30, 30]) - Mask3D.chamfer(4, size=(30, 30, 30))).show()

        """
        # NOT corner_profile(mask=Mask2D.chamfer(...)): corner_profile ignores mask= and
        # always rounds, which used to make this factory return the roundover cutter verbatim.
        cutter: "Solid | None" = None
        for idx, sel in enumerate(_corners(corners, [])):
            if sel:
                piece = _corner_chamfer_cutter(size, CORNER_OFFSETS[idx], chamfer)
                cutter = piece if cutter is None else (cutter | piece)
        if cutter is None:
            raise Bosl2ValueError(
                "Mask3D.chamfer(): corners= selected no corners, so there is nothing to chamfer; "
                "pass an Anchor naming at least one corner."
            )
        return cutter

    @staticmethod
    def groove(
        width: float,
        *,
        depth: float | None = None,
        length: float | None = None,
        chamfer: float = 0.0,
        size: tuple[float, float, float] | None = None,
    ) -> "Solid":
        """Return the 3-D cutter for a slot or groove of the given width.

        Only *width* is required (SPEC D-2): a groove's depth follows from its width unless you
        say otherwise -- half the width is the proportion that reads as a groove rather than a
        slot -- and its length is however long the thing being grooved is, which *size* supplies
        when you pass it and :func:`~pybosl2.masking.mask3d_groove` supplies for you
        (SPEC P-3, S-26a). This took three required positionals, which SPEC D-2 says is never
        acceptable.

        Args:
            width: Groove width. The one thing no default can invent.
            depth: Groove depth (default: half the width).
            length: Groove length (default: the longest side of *size*, or ten times the width if
                no size is given either).
            chamfer: Groove chamfer offset.
            size: Size of the thing being grooved, ``(x, y, z)``, used to derive *length*.

        Returns:
            The cutter solid, extruded along Z and centred.

        Raises:
            Bosl2ValueError: If *width* is not positive, or a given *depth* is not positive.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Mask3D, cuboid

                (cuboid([40, 40, 12]) - Mask3D.groove(6, length=60)).show()

        """
        if not (width > 0):
            raise Bosl2ValueError(f"Mask3D.groove(): width must be positive, got {width}.")
        cut_depth = width / 2 if depth is None else float(depth)
        if not (cut_depth > 0):
            raise Bosl2ValueError(f"Mask3D.groove(): depth must be positive, got {depth}.")
        if length is not None:
            cut_length = float(length)
        elif size is not None:
            cut_length = max(float(v) for v in size)
        else:
            cut_length = width * 10
        g2d = Mask2D.groove(width, cut_depth, chamfer=chamfer)
        return g2d.linear_extrude(height=cut_length, center=True)


# The BOSL2 spellings, kept as aliases of the factories above (SPEC P-6). New code should use the
# classes -- these stay for one release.
mask2d_roundover = Mask2D.roundover
mask2d_chamfer = Mask2D.chamfer
mask2d_cove = Mask2D.cove
mask2d_tear = Mask2D.tear
mask2d_step = Mask2D.step
mask2d_groove = Mask2D.groove
mask3d_roundover = Mask3D.roundover
mask3d_chamfer = Mask3D.chamfer
mask3d_groove = Mask3D.groove
