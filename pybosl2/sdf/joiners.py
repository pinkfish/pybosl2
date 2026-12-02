# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/sdf/joiners.py
#    Joining hardware: knuckle_hinge() and rabbit_clip().
#

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np

from pybosl2.constants import UP
from pybosl2.enums import Gender
from pybosl2.exceptions import Bosl2ValueError
from pybosl2.path2d import Path2D
from pybosl2.sdf.paths import (
    bezpath_points,
    circle_circle_tangents,
    line_normal,
    offset_polyline,
    path_tangents,
    path_to_bezpath,
)
from pybosl2.sdf.shapes2d import PyShape2D, circle2d, polygon2d, rect2d, stroke2d

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pybosl2._edges_lang import Anchor
    from pybosl2.sdf.shapes3d import PyShape


def _attach(
    shape: PyShape,
    size: list[float],
    center_off: list[float],
    anchor: "Anchor | Sequence[float]",
    spin: float,
    orient: "Anchor | Sequence[float]",
) -> PyShape:
    """BOSL2 attachable() emulation for a shape whose declared bounding box has dimensions.

    `size` and geometric center `center_off`: translate the anchor point to the origin,
    spin around Z, then rotate UP toward `orient` -- the same order attachable() applies.
    """
    a = [int(v) for v in anchor]
    anchor_pt = [center_off[i] + a[i] * size[i] / 2 for i in range(3)]
    if any(anchor_pt):
        shape = shape.translate([-anchor_pt[0], -anchor_pt[1], -anchor_pt[2]])
    if spin:
        shape = shape.rotate([0, 0, spin])
    o = [float(v) for v in orient]
    olen = math.sqrt(sum(v * v for v in o))
    o = [v / olen for v in o]
    if o != UP.vector:
        if o == [0.0, 0.0, -1.0]:
            shape = shape.rotate(180, [1, 0, 0])
        else:
            axis = [
                UP[1] * o[2] - UP[2] * o[1],
                UP[2] * o[0] - UP[0] * o[2],
                UP[0] * o[1] - UP[1] * o[0],
            ]
            angle = math.degrees(math.acos(max(-1.0, min(1.0, o[2]))))
            shape = shape.rotate(angle, axis)
    return shape


def knuckle_hinge(
    length: float,
    segs: int,
    offset: float,
    inner: bool = False,
    arm_height: float = 0,
    arm_angle: float = 90,
    gap: float = 0.2,
    seg_ratio: float = 1,
    knuckle_diam: float = 4,
    pin_diam: float = 1.75,
    fill: bool = True,
    clear_top: bool = False,
    anchor: "Anchor | Sequence[float]" = (0, 0, -1),
    spin: float = 0,
    orient: "Anchor | Sequence[float]" = (0, 0, 1),
    res: int = 10,
) -> PyShape:
    """Return a knuckle hinge: alternating cylinder segments (with a pin hole) on an arm, mounted.

    along the +X axis -- BOSL2 hinges.scad's knuckle_hinge, ported for the parameter subset
    this toolkit uses: arm_angle=90, arm_height=0, no end rounding, plain numeric pin, and
    no print-in-place cones. `inner=True` gives the segment set that meshes into the
    `inner=False` one. anchor/spin/orient follow BOSL2 attachable() semantics against the
    same declared bounding box the original uses.

    Args:
        length: Overall length of the hinge along +X.
        segs: Number of knuckle segments along the hinge.
        offset: Distance from the arm's mounting face to the knuckle centre.
        inner: Build the interleaving leaf, whose segments fill the other leaf's gaps.
        arm_height: Height of the mounting arm. Only ``0`` is ported; another value raises.
        arm_angle: Angle of the mounting arm in degrees. Only ``90`` is ported; another value raises.
        gap: Clearance between adjacent knuckle segments.
        seg_ratio: Length ratio between the two interleaved sets of knuckles, so one leaf's can be longer.
        knuckle_diam: Diameter of the knuckle cylinders.
        pin_diam: Diameter of the pin hole through the knuckles.
        fill: Accepted for BOSL2 signature compatibility and ignored: this port always fills the arm.
        clear_top: Cut away everything above the arm's centre line, leaving a half-round knuckle.
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor.
        orient: Direction to rotate the top towards, after spin.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    _ = fill
    if not (arm_angle == 90):
        raise Bosl2ValueError("only the arm_angle=90/arm_height=0 variant is ported")
    if not (arm_height == 0):
        raise Bosl2ValueError("only the arm_angle=90/arm_height=0 variant is ported")
    if not isinstance(segs, int) or segs < 2:
        raise Bosl2ValueError(f"knuckle_hinge(): segs must be an integer of 2 or more, got {segs!r}")
    if not (offset >= knuckle_diam / 2):
        raise Bosl2ValueError("offset must be at least the knuckle radius")

    segs1 = math.ceil(segs / 2)
    segs2 = math.floor(segs / 2)
    seglen1 = gap + (length - (segs - 1) * gap) / (segs1 + segs2 * seg_ratio)
    seglen2 = gap + (length - (segs - 1) * gap) / (segs1 + segs2 * seg_ratio) * seg_ratio
    numsegs = segs2 if inner else segs1
    z_adjust = 0.0 if segs % 2 == 1 else (seglen1 / 2 if inner else seglen2 / 2)

    extra = 0.01
    kd = knuckle_diam
    # 2-D profile (see BOSL2 _knuckle_hinge_profile at arm_angle=90/arm_height=0): the
    # straight arm from x=-extra to the knuckle center at x=offset, plus the knuckle circle,
    # optionally cleared above y=0, minus the pin hole.
    arm = rect2d([offset + extra, kd], anchor=[-1, 0], res=res).translate([-extra, 0])
    profile: PyShape2D = arm | circle2d(diameter=kd, res=res).translate([offset, 0])
    if clear_top:
        profile = profile - rect2d([offset + kd + 1, kd + 1], anchor=[-1, -1], res=res).translate([-0.1, 0])
    if pin_diam and pin_diam > 0:
        profile = profile - circle2d(diameter=pin_diam, res=res).translate([offset, 0])

    seg_h = (seglen2 if inner else seglen1) - gap
    pitch = seglen1 + seglen2
    pieces = []
    for i in range(numsegs):
        z = (i - (numsegs - 1) / 2) * pitch
        pieces.append(profile.extrude(seg_h, center=True).translate([0, 0, z]))
    stack = pieces[0]
    for piece in pieces[1:]:
        stack = stack | piece

    # transform = down(offset) * yrot(-90) * zmove(z_adjust), rightmost applied first --
    # maps the extrusion axis onto X (the hinge line) and hangs the arm down to z=-offset.
    shape = stack.translate([0, 0, z_adjust]).rotate([0, -90, 0]).translate([0, 0, -offset])

    # attachable() declared box for arm_angle=90/arm_height=0.
    size = [length, kd, offset + kd / 2]
    center_off = [0.0, 0.0, -offset / 2 + kd / 4]
    return _attach(shape, size, center_off, anchor, spin, orient)


def rabbit_clip(
    type: str,  # noqa: A002
    length: float,
    width: float,
    snap: float,
    thickness: float,
    depth: float,
    compression: float = 0.1,
    clearance: float = 0.1,
    lock: bool = False,
    lock_clearance: float = 0,
    splinesteps: int = 8,
    anchor: "Anchor | Sequence[float] | None" = None,
    orient: "Anchor | Sequence[float] | None" = None,
    spin: float = 0,
    res: int = 10,
) -> PyShape:
    """Return a rabbit-ear snap clip ("pin") or its matching cavity ("socket") -- a port of BOSL2.

    joiners.scad's rabbit_clip (same path construction, bezier smoothing, and attachable
    anchoring; the "double" type isn't ported since nothing here uses it).

    Args:
        type: ``"pin"`` for the clip itself, or ``"socket"`` for the cavity it snaps into.
        length: Length of the clip from its base to the tip.
        width: Width across the clip's ears.
        snap: How far the ears stand proud, which is what makes the snap.
        thickness: Thickness of the clip in Z.
        depth: How deep the clip sits into the socket.
        compression: Extra width at the ears that squeezes on insertion; applied to the pin, never the socket.
        clearance: Clearance added to the socket so the pin fits.
        lock: Add the locking notch that resists pull-out.
        lock_clearance: Extra clearance around the locking notch.
        splinesteps: How many segments each bezier of the outline is flattened into.
        anchor: Anchor point.
        orient: Direction to rotate the top towards, after spin.
        spin: Z-axis rotation in degrees after anchor.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    if type not in ("pin", Gender.MALE, "socket", Gender.FEMALE):
        raise Bosl2ValueError(f"unsupported rabbit_clip type {type!r}")
    is_pin = type in ("pin", "male")
    extra = 0.02
    clearance = 0 if is_pin else clearance
    compression = compression if is_pin else 0
    orient = orient if orient is not None else (UP if is_pin else [0, 0, -1])
    anchor = anchor if anchor is not None else (0, 0, -1)

    earwidth = 2 * thickness + snap
    point_length = earwidth / 2.15
    scaled_len = length - 0.5 * (earwidth * snap + point_length * length) / math.sqrt(snap**2 + (length / 2) ** 2)
    bottom_pt = np.array([0.0, max(scaled_len * 0.15 + thickness, 2 * thickness)])
    ctr = np.array([width / 2, scaled_len]) + line_normal(
        [width / 2 - snap, scaled_len / 2], [width / 2, scaled_len]
    ) * (earwidth / 2)
    inside_pt = circle_circle_tangents(0, bottom_pt, earwidth / 2, ctr)[0][1]
    sidepath = np.array(
        [
            [width / 2, 0.0],
            [width / 2 - snap, scaled_len / 2],
            [width / 2 + (compression if is_pin else 0), scaled_len],
            ctr - line_normal([width / 2, scaled_len], inside_pt) * point_length,
            inside_pt,
        ]
    )
    fullpath = np.vstack([sidepath, [bottom_pt], sidepath[::-1] * [-1.0, 1.0]])
    if not (fullpath[4][1] < fullpath[3][1]):
        raise Bosl2ValueError("Pin is too wide for its length")

    fulltangent = path_tangents(Path2D(fullpath), closed=False, uniform=False)
    # Force vertical tangents at the outer edges of the clip to avoid overshoot.
    fulltangent[2] = [0.0, 1.0]
    fulltangent[8] = [0.0, -1.0]

    subset = list(range(11)) if is_pin else [0, 1, 2, 3, 7, 8, 9, 10]
    tangent = fulltangent[subset]
    path = fullpath[subset]

    pin_smooth = [0.075, 0.075, 0.15, 0.12, 0.06]
    if is_pin:
        smoothing = pin_smooth + list(reversed(pin_smooth))
    else:
        side_smooth = pin_smooth[:3]
        smoothing = side_smooth + [0.04] + list(reversed(side_smooth))
    bez = path_to_bezpath(Path2D(path), closed=False, relsize=smoothing, tangents=tangent)
    rounded = bezpath_points(bez, splinesteps=splinesteps)
    mins = rounded.min(axis=0)
    maxs = rounded.max(axis=0)
    bounds_dx, bounds_dy = float(maxs[0] - mins[0]), float(maxs[1] - mins[1])

    if is_pin:
        # offset_stroke(rounded, width=[thickness, 0]): a ribbon between the path and its
        # offset `thickness` to the LEFT of travel -- built as a stroke2d along the midline.
        midline = offset_polyline(Path2D(rounded), thickness / 2)
        profile: PyShape2D = stroke2d(Path2D(midline), width=thickness, res=res)
    else:
        withclearance = offset_polyline(Path2D(rounded), -clearance)
        # np.vstack, NOT `list + ndarray`: the latter silently BROADCASTS (adds the closure
        # point onto every row) instead of concatenating.
        finalpath = np.vstack(
            [
                [[withclearance[0][0], -extra]],
                withclearance,
                [[-withclearance[0][0], -extra]],
            ]
        )
        profile = polygon2d(Path2D(finalpath), res=res)

    if lock:
        lock_poly = np.array(
            [
                [sidepath[1][0] - thickness / 10, sidepath[1][1] + lock_clearance],
                [sidepath[2][0] - thickness * 0.75, sidepath[2][1]],
                [sidepath[2][0], sidepath[2][1]],
                [sidepath[2][0], sidepath[1][1] + lock_clearance],
            ]
        )
        lock_shape = polygon2d(Path2D(lock_poly + [clearance, 0.0]), res=res)
        # lock=True mirrors the lock tab to both sides (BOSL2 xflip_copy()).
        profile = profile | lock_shape | polygon2d(Path2D(lock_poly * [-1.0, 1.0] - [clearance, 0.0]), res=res)

    solid = profile.extrude(depth, center=True)
    # xrot(90) * translate([0, -dy/2, -depth/2]) on the pre-extruded profile centers the
    # declared box at the origin; extrude(center=True) already centers Z, so only the
    # profile's y needs centering before the flip.
    solid = solid.translate([0, -bounds_dy / 2, 0]).rotate([90, 0, 0])

    size = [bounds_dx, depth, bounds_dy]
    return _attach(solid, size, [0.0, 0.0, 0.0], anchor, spin, orient)
