# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/parts/sliders.py
#    Pure-Python port of BOSL2's sliders.scad: simple V-groove sliders and the matching rails.
#    :class:`Slider` builds a slider that rides in a :class:`Rail` V-groove; both print
#    without support. *slop* on the slider tunes the printed fit.
#
# FileSummary: V-groove sliders and rails.
# DocCategory: Parts library
# FileGroup: BOSL2

"""V-groove sliders and rails."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from pybosl2._edges_lang import Anchor
from pybosl2._helpers import union
from pybosl2.constants import BOTTOM, LEFT
from pybosl2.distributors import DistributableMatrix
from pybosl2.solid import cuboid, lofted_prism, prismoid

if TYPE_CHECKING:
    from pybosl2._backend import Solid
from pybosl2.parts._buildable import Buildable

__all__ = ["Slider", "Rail"]


_union = union


class Slider(Buildable):
    """V-groove slider (BOSL2 slider()).

    The slider rides in a matching V-groove rail. Both print without support.
    *slop* tunes the printed fit.

    Examples:
        A slider:

        .. pythonscad-example::

            from pybosl2.parts.sliders import Slider
            Slider(l=30, base=10, wall=4, slop=0.2).show()

    """

    def __init__(
        self,
        l: float = 30,  # noqa: E741
        w: float = 10,
        h: float = 10,
        base: float = 10,
        wall: float = 5,
        angle: float = 30,
        slop: float = 0.0,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
    ) -> None:
        """Create a V-groove slider.

        Args:
            l: Slider length in mm.
            w: V-groove opening width in mm.
            h: V-groove height in mm.
            base: Base plate height in mm.
            wall: Wall thickness on each side of the V-groove in mm.
            angle: V-groove half-angle in degrees.
            slop: Additional clearance for tuning the printed fit.
            fn: Number of facets for $fn-based resolution.
            fa: Minimum facet angle.
            fs: Minimum facet size.

        Returns:
            None.

        """
        self._length: float = l
        self._width: float = w
        self._height: float = h
        # Everything above is the resolved spec, and it is all a caller needs to *measure* a
        # slider. The geometry below costs ~18 ms and is deferred to `shape` (SPEC C-14, PLAN O-2).
        self._args = (l, w, h, base, wall, angle, slop, fn, fa, fs)
        self._solid: "Solid | None" = None

    def _build(self) -> "Solid":
        """Build the slider geometry. Called once, on the first access to `shape`."""
        l, w, h, base, wall, angle, slop, fn, fa, fs = self._args  # noqa: E741

        full_width = w + 2 * wall
        full_height = h + base
        parts = [
            cuboid(
                [full_width, l, base - slop],
                chamfer=2,
                edges=[Anchor.FRONT, Anchor.BACK],
                except_edges=[Anchor.BOTTOM],
                anchor=BOTTOM,
                fn=fn,
                fa=fa,
                fs=fs,
            )
        ]
        for m in DistributableMatrix.xflip_copy(offset=w / 2 + slop):
            wallcube = cuboid(
                [wall, l, full_height],
                chamfer=2,
                edges=[Anchor.RIGHT],
                except_edges=[Anchor.BOTTOM],
                anchor=[b + le for b, le in zip(BOTTOM, LEFT, strict=False)],
                fn=fn,
                fa=fa,
                fs=fs,
            )
            parts.append(wallcube.multmatrix(m.tolist()))
        bev_h = h / 2 * math.tan(math.radians(angle))
        for m in DistributableMatrix.xflip_copy(offset=w / 2 + slop + 0.02):
            # anchor + orient as two steps rather than construction arguments: `orient=` is a
            # CSG-only constructor argument, while reorient() is the same transform on either
            # backend (verified identical to the construction form). TASKS T14 phase 3.
            slid = prismoid(
                [h, l],
                [0, l - w],
                height=bev_h + 0.01,
                anchor=BOTTOM,
                fn=fn,
                fa=fa,
                fs=fs,
            ).reorient(anchor=BOTTOM, orient=LEFT)
            parts.append(slid.up(base + h / 2).multmatrix(m.tolist()))
        result = _union(parts).down(base + h / 2).rotate([0, 0, 90])
        size = list(result.bounds().size)
        return result.with_nominal_size(size)

    @property
    def length(self) -> float:
        """Slider length in mm."""
        return self._length

    @property
    def width(self) -> float:
        """Slider width in mm."""
        return self._width

    @property
    def height(self) -> float:
        """Slider height in mm."""
        return self._height

    @property
    def shape(self) -> "Solid":
        """Return the slider geometry, building it on first access (SPEC C-14)."""
        if self._solid is None:
            self._solid = self._build()
        return self._solid


class Rail(Buildable):
    """V-groove rail (BOSL2 rail()).

    A matching rail for the V-groove slider.

    Examples:
        A rail:

        .. pythonscad-example::

            from pybosl2.parts.sliders import Rail
            Rail(l=100, w=10, h=10).show()

    """

    def __init__(
        self,
        l: float = 30,  # noqa: E741
        w: float = 10,
        h: float = 10,
        chamfer: float = 1.0,
        angle: float = 30,
    ) -> None:
        """Create a V-groove rail.

        Args:
            l: Rail length in mm.
            w: V-groove opening width in mm.
            h: Rail height in mm.
            chamfer: Edge chamfer radius in mm.
            angle: V-groove half-angle in degrees.

        Returns:
            None.

        """
        self._length: float = l
        self._width: float = w
        self._height: float = h
        # The spec above is all a caller needs to *measure* this part; the geometry
        # below is deferred to `shape` (SPEC C-14, PLAN O-2).
        self._args = (
            l,
            w,
            h,
            chamfer,
            angle,
        )
        self._solid: "Solid | None" = None

    def _build(self) -> "Solid":
        """Build the geometry. Called once, on the first access to `shape`.

        **Four sections and a loft, not 28 vertices and 52 faces.** This was the last of T14's
        parts to be given by hand, and the reason it stayed that way is real: its side faces are
        **0.4423 out of plane** where the profile pinches, because the pinch moves outward toward
        the tapered ends, so the plane cuts that served `ThinningWall` cannot describe it; and the
        profile is **reflex** at that waist, so eroding the profile's own field rounds what a loft
        mitres. What it needed was a loft that interpolates its sections, which both backends now
        have (`lofted_prism`, T154).

        The profile is a dovetail: wide at the base, pinched at mid-height where a slider grips it,
        and wide again under the top chamfer.

        The body profile and the end profile are the same ring, the end one inset by the attack
        taper, with the two chamfer vertices **collapsed onto the top corners** -- which is what
        makes the vertex correspondence the interpolation needs. The loft runs along its own z, so
        the sections are built in (width, -height) and the result is turned a quarter turn to put
        the length along y, where this part has always had it.
        """
        (
            l,  # noqa: E741
            w,
            h,
            chamfer,
            angle,
        ) = self._args

        attack_ang, attack_len = 30, 2
        fudge = 1.177
        chamf = math.sqrt(2) * chamfer
        cosa = math.cos(math.radians(angle * fudge))
        sina = math.sin(math.radians(angle * fudge))
        saa = math.sin(math.radians(attack_ang))
        caa = math.cos(math.radians(attack_ang))

        z1 = h / 2
        z2 = z1 - chamf * cosa
        z3 = z1 - attack_len * saa
        z4 = 0.0
        x1 = w / 2
        x2 = x1 - chamf * sina
        x3 = x1 - chamf
        x4 = x1 - attack_len * saa
        x5 = x2 - attack_len * saa
        x6 = x1 - z1 * sina
        x7 = x4 - z1 * sina
        y1 = l / 2
        y2 = y1 - attack_len * caa

        base = -z1 - 0.05
        # THE POLYHEDRON'S OWN RING ORDER, which is not the order the points sort into: the waist
        # vertices join the *bottom corners*, so the profile is pinched at mid-height and wide at
        # both ends -- a dovetail the slider grips -- rather than a notch cut into the top. Both
        # readings use the same eight points, so every mesh vertex lies on both and only the volume
        # tells them apart: 6861.199 against 6192.609 for the notch (T154).
        #
        # Top-left, top-right, chamfer, waist, bottom-right, bottom-left, waist, chamfer. The end
        # ring repeats its top corner where the body ring has a chamfer vertex, because the attack
        # taper passes that vertex -- a vertex that disappears is given as a duplicate of the one
        # it merges into, which is what makes the correspondence the interpolation needs.
        body = [
            [-x3, -z1], [x3, -z1], [x2, -z2], [x6, -z4],
            [x1, -base], [-x1, -base], [-x6, -z4], [-x2, -z2],
        ]  # fmt: skip
        tapered = [
            [-x5, -z3], [x5, -z3], [x5, -z3], [x7, -z4],
            [x4, -base], [-x4, -base], [-x7, -z4], [-x5, -z3],
        ]  # fmt: skip
        loft = lofted_prism([tapered, body, body, tapered], [-y1, -y2, y2, y1])
        return loft.rotate([-90, 0, 0]).with_nominal_size([w, l, h])

    @property
    def length(self) -> float:
        """Rail length in mm."""
        return self._length

    @property
    def width(self) -> float:
        """Rail width in mm."""
        return self._width

    @property
    def height(self) -> float:
        """Rail height in mm."""
        return self._height

    @property
    def shape(self) -> "Solid":
        """Return the rail geometry."""
        if self._solid is None:
            self._solid = self._build()
        return self._solid
