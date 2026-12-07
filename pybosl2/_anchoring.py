# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Anchoring, shared by both backends.

Anchoring is arithmetic over a shape's *bounds and anchor vector* -- where a named point of a box
sits, and what it takes to move that point to the origin. None of it touches CSG topology, so none
of it is CSG-specific: an SDF shape knows its own exact bounds (better ones, which is what PAR-5
was about), and that is all this needs.

Lifting it here is the first half of closing the method gap (TASKS T14 phase 5a). It is one
implementation rather than two on purpose -- `pybosl2/partitions.py` spent a release as a drifted
duplicate of the same operators in `shapes3d/base.py`, with a suite of tests that all passed
against code that was never executed (TASKS T12).

A backend mixes this in and gets `anchor_point`, `reanchor`, `reorient` and `orient`. All it must
already provide is `bounds()`, `translate()` and `multmatrix()` -- both backends do.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Self

import numpy as np

from pybosl2._edges_lang import Anchor
from pybosl2._helpers import AnchorType, anchor_vector, norm_atype
from pybosl2.exceptions import Bosl2ValueError

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pybosl2.paths import PathLike


class Anchorable:
    """Anchor-point arithmetic over a shape's bounding box.

    Mixed into both backends' solids so the same call means the same thing on either.
    """

    def _resolve_bounds(self, bbox: Sequence[Sequence[float]] | None = None) -> tuple[list[float], list[float]]:
        """Return ``(centre, size)`` for anchoring, from *bbox* if given or the shape's own box.

        *bbox* overrides the shape's own box -- useful when the real box is wrong for the purpose
        (a shape with an overhang, a mask positioned against a nominal box, or a cheap way to skip
        the meshing a native box needs). It is a min/max corner pair,
        ``[[min_x, min_y, min_z], [max_x, max_y, max_z]]``.

        Args:
            bbox: Optional box to anchor against instead of this shape's own.

        Returns:
            The centre and the size of the box anchoring should use.

        Raises:
            ValueError: If *bbox* is not a min/max corner pair with max >= min.

        """
        if bbox is None:
            return self._center_size()  # type: ignore[attr-defined,no-any-return]
        try:
            arr = np.asarray(bbox, dtype=float)
        except (TypeError, ValueError) as exc:
            # A ragged box used to surface numpy's "inhomogeneous shape" message, which says
            # nothing about what to pass (SPEC E-4).
            raise Bosl2ValueError("bbox must be [[min_x,min_y,min_z],[max_x,max_y,max_z]].") from exc
        if arr.shape != (2, 3):
            raise Bosl2ValueError("bbox must be [[min_x,min_y,min_z],[max_x,max_y,max_z]].")
        lo, hi = arr[0], arr[1]
        if not bool(np.all(hi >= lo - 1e-12)):
            raise Bosl2ValueError("bbox must be [[min...],[max...]] with max >= min.")
        return [(lo[i] + hi[i]) / 2 for i in range(3)], [hi[i] - lo[i] for i in range(3)]

    def anchor_point(
        self,
        anchor: Anchor | Sequence[float],
        bbox: Sequence[Sequence[float]] | None = None,
    ) -> list[float]:
        """Return the ``[x, y, z]`` point on this shape's box for *anchor*, in its current frame.

        That is ``centre + anchor * size / 2``, so it works on any shape that can report bounds.

        Args:
            anchor: An :class:`~pybosl2.Anchor`, or a three-vector.
            bbox: Optional box to anchor against instead of this shape's own.

        Returns:
            The anchor point.

        """
        centre, size = self._resolve_bounds(bbox)
        vector = anchor_vector(anchor)
        return [centre[i] + vector[i] * size[i] / 2 for i in range(3)]

    def reanchor(
        self,
        anchor: Anchor | Sequence[float],
        bbox: Sequence[Sequence[float]] | None = None,
    ) -> Self:
        """Return this shape translated so its box's *anchor* point sits at the origin.

        Re-anchors anything after the fact; the constructors only do it at build time.

        Args:
            anchor: The point of the box to bring to the origin.
            bbox: Optional box to anchor against instead of this shape's own.

        Returns:
            The translated shape.

        """
        point = self.anchor_point(anchor, bbox=bbox)
        moved = self.translate([-point[0], -point[1], -point[2]])  # type: ignore[attr-defined]
        if isinstance(anchor, Anchor):
            moved._record_anchor(anchor)
        return moved  # type: ignore[no-any-return]

    def reorient(
        self,
        anchor: Anchor | Sequence[float] = Anchor.CENTER,
        *,
        spin: float = 0,
        orient: Anchor | Sequence[float] = Anchor.TOP,
        bbox: Sequence[Sequence[float]] | None = None,
    ) -> Self:
        """Reorient this already-built shape by its own box.

        Moves the box's *anchor* point to the origin, spins *spin* degrees about Z, then rotates
        the shape's UP toward *orient*. The size comes from the box, so -- unlike BOSL2's function
        form -- it is never passed.

        Args:
            anchor: The point of the box to bring to the origin.
            spin: Degrees about Z, applied after the anchor move.
            orient: Direction to rotate the shape's UP towards, applied after the spin.
            bbox: Optional box to anchor against instead of this shape's own.

        Returns:
            The reoriented shape.

        """
        from pybosl2.transforms import reorient as _reorient_matrix

        centre, size = self._resolve_bounds(bbox)
        matrix = _reorient_matrix(
            anchor=list(anchor_vector(anchor)),
            spin=spin,
            orient=list(anchor_vector(orient)),
            size=size,
        )
        centred = self.translate([-centre[0], -centre[1], -centre[2]])  # type: ignore[attr-defined]
        return centred.multmatrix(np.asarray(matrix).tolist())  # type: ignore[no-any-return]

    def orient(
        self,
        direction: Anchor | Sequence[float] = Anchor.TOP,
        *,
        spin: float = 0,
        bbox: Sequence[Sequence[float]] | None = None,
    ) -> Self:
        """Rotate this shape so its top (UP) faces *direction*.

        Args:
            direction: Where the shape's UP should point.
            spin: Degrees about Z, applied first.
            bbox: Optional box to anchor against instead of this shape's own.

        Returns:
            The rotated shape.

        """
        return self.reorient(anchor=Anchor.CENTER, spin=spin, orient=direction, bbox=bbox)

    def _record_anchor(self, anchor: Anchor) -> None:
        """Note which anchor this shape now sits on, where the backend tracks that.

        A no-op by default: it is bookkeeping for the nominal anchor box (SPEC S-2a), and a shape
        that carries no such box has nothing to record.
        """


# ---------------------------------------------------------------------------
# Section: the 2-D anchor model (SPEC C-10, PAR-5, B2-1)
# ---------------------------------------------------------------------------


def dir2(anchor: "Anchor | Sequence[float]") -> list[float]:
    """Return *anchor* as a plane direction, folding a 3-vector's spare axis into Y.

    BOSL2's `_force_anchor_2d` does the same: a 2-D shape has no third axis, so `[x, y, 0]` and
    `[x, 0, z]` both name the same direction in the plane.

    Args:
        anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2- or 3-vector.

    Returns:
        The ``[x, y]`` direction.

    """
    a = anchor_vector(anchor) + [0.0, 0.0, 0.0]
    return [a[0], a[1] + a[2]]


class AnchorGeom2D(ABC):
    """What ``anchor=`` is measured against on a flat shape.

    BOSL2 does not anchor a 2-D shape to its bounding box. It attaches a *geometry* -- `r=` for a
    circle or an ellipse, `size=`/`size2=`/`shift=` for a rectangle or a trapezoid, `path=` with
    `extent=` for anything built as a polygon -- and `attachments.scad::_find_anchor` reads the
    anchor off that geometry. The three subclasses here are those three cases, and they are what
    makes the two backends agree on anchoring as SPEC PAR-5 requires: the CSG constructor and the
    field constructor hand the *same* geometry to the *same* arithmetic instead of each doing its
    own (T159).

    The invariant worth naming, because it is what the measurement checks: for any anchor but
    ``CENTER``, the point lands **on the shape's outline**. A bounding-box corner does not -- it is
    4.14 mm outside a circle of radius 10, and 11.18 mm outside a 5-pointed star of radius 20,
    which is what the field backend handed back for every 2-D shape until T159.
    """

    @abstractmethod
    def point(self, anchor: "Anchor | Sequence[float]") -> list[float]:
        """Return the point *anchor* names, in the shape's own (unmoved) coordinates.

        Args:
            anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2- or 3-vector.

        Returns:
            The ``[x, y]`` point.

        """

    def offset(self, anchor: "Anchor | Sequence[float]") -> list[float]:
        """Return the translation that brings :meth:`point` to the origin.

        Args:
            anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2- or 3-vector.

        Returns:
            The ``[dx, dy]`` translation.

        """
        at = self.point(anchor)
        return [-at[0], -at[1]]


@dataclass(frozen=True)
class EllipseAnchor2D(AnchorGeom2D):
    """BOSL2's ``r=`` geometry: the anchor lands on the **curve**, along the anchor's direction.

    This is the one case a bounding box gets wrong even for a face anchor's partner: the corner
    anchors of a circle are at ``r/sqrt(2)`` on each axis, not at ``(r, r)``. It is also closed
    form, so it does not depend on how finely the curve is tessellated -- the drift the CSG circle
    had, where `anchor=FRONT` moved a radius-10 circle 1.045 mm *sideways* because the anchor
    landed on whichever facet vertex of the `$fa=12` polygon was nearest the direction asked for.

    Attributes:
        semi_x: the semi-axis along X (a circle's radius).
        semi_y: the semi-axis along Y.

    """

    semi_x: float
    semi_y: float

    def point(self, anchor: "Anchor | Sequence[float]") -> list[float]:
        """Return where the ray from the centre in *anchor*'s direction meets the ellipse.

        Args:
            anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2- or 3-vector.

        Returns:
            The ``[x, y]`` point.

        """
        d = dir2(anchor)
        if d[0] == 0 and d[1] == 0:
            return [0.0, 0.0]
        if self.semi_x <= 0 or self.semi_y <= 0:
            length = math.hypot(d[0], d[1])
            return [d[0] / length * self.semi_x, d[1] / length * self.semi_y]
        if abs(d[0]) < 1e-12:
            return [0.0, math.copysign(self.semi_y, d[1])]
        slope = d[1] / d[0]
        px = math.copysign(
            math.sqrt(1.0 / (1.0 / self.semi_x**2 + slope * slope / self.semi_y**2)),
            d[0],
        )
        return [px, slope * px]


@dataclass(frozen=True)
class TrapezoidAnchor2D(AnchorGeom2D):
    """BOSL2's ``size=``/``size2=``/``shift=`` geometry: a rectangle, a square or a trapezoid.

    The Y anchor picks a height between the two parallel sides and the X anchor is **interpolated
    at that height**, so a trapezoid's ``RIGHT`` is the midpoint of its slanted side rather than
    the corner of its bounding box. With *width2* omitted the two sides are equal and this is the
    plain box, which is what `rect` and `square` anchor to.

    BOSL2's ``atype="perim"`` needs no case here: it overrides only the four *corner* anchors of a
    treated rectangle, onto the midpoint of each corner's arc or chamfer -- and that is what the
    hull of the treated outline gives once ties are broken at the midpoint, with the straight
    edges still answering at the box face. So PERIM is :class:`PathAnchor2D` over the treated path,
    and the two anchor types differ at the corners and nowhere else, exactly as BOSL2 has it.

    Attributes:
        width1: the width of the front (``-Y``) side.
        height: the distance between the two sides.
        width2: the width of the back (``+Y``) side, or None for a rectangle.
        shift: how far the back side's centre sits along ``+X``.

    """

    width1: float
    height: float
    width2: float | None = None
    shift: float = 0.0

    def point(self, anchor: "Anchor | Sequence[float]") -> list[float]:
        """Return the anchor point on the box, or on the slanted side, or the corner override.

        Args:
            anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2- or 3-vector.

        Returns:
            The ``[x, y]`` point.

        """
        d = dir2(anchor)
        back_width = self.width1 if self.width2 is None else self.width2
        front = [self.width1 / 2 * d[0], -self.height / 2]
        back = [back_width / 2 * d[0] + self.shift, self.height / 2]
        up = (d[1] + 1) / 2
        return [front[i] + (back[i] - front[i]) * up for i in (0, 1)]


@dataclass(frozen=True)
class PathAnchor2D(AnchorGeom2D):
    """BOSL2's ``path=`` geometry: ``extent=true`` is the hull anchor, ``extent=false`` the ray.

    **Hull** (`atype="hull"`, BOSL2's `rgn_extent`) takes the outline's extreme point in the
    anchor's direction -- and where several points tie for extreme, the **midpoint** of them, so
    the flat top of a hexagon anchors at the middle of that top. Leaving the tie out is the defect
    T159 found: the 3-D twin of this function has had the rule since it was written, and its tests
    name it ("face is face centre", "edge is edge midpoint"), while the 2-D one took whichever tied
    vertex `max()` reached first. A hexagon of radius 10 at ``anchor=BACK`` therefore slid 5 mm
    sideways, and `rect(rounding=2, atype=PERIM, anchor=LEFT)` came back 2 mm off centre -- which
    was recorded as what ``PERIM`` *means* rather than as the tie.

    **Intersect** (`atype="intersect"`, BOSL2's `rgn_isect`) casts a ray from the centre and takes
    the farthest crossing of the outline. It is what BOSL2 anchors `regular_ngon` to.

    Attributes:
        points: the outline, in order.
        extent: True for the hull anchor, False for the ray.

    """

    points: "PathLike"
    extent: bool = True

    def point(self, anchor: "Anchor | Sequence[float]") -> list[float]:
        """Return the hull point or the ray crossing for *anchor*.

        Args:
            anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2- or 3-vector.

        Returns:
            The ``[x, y]`` point.

        Raises:
            Bosl2ValueError: if *extent* is False and the ray misses the outline.

        """
        d = dir2(anchor)
        if d[0] == 0 and d[1] == 0:
            return [0.0, 0.0]
        length = math.hypot(d[0], d[1])
        unit = (d[0] / length, d[1] / length)
        return self._hull_point(unit) if self.extent else self._ray_point(unit)

    def _hull_point(self, unit: tuple[float, float]) -> list[float]:
        """Return the extreme point along *unit*, the midpoint where several tie.

        Args:
            unit: the unit direction.

        Returns:
            The ``[x, y]`` point.

        """
        along = [p[0] * unit[0] + p[1] * unit[1] for p in self.points]
        reach = max(along)
        eps = 1e-9 * (1.0 + abs(reach))
        across = [
            -p[0] * unit[1] + p[1] * unit[0]
            for p, forward in zip(self.points, along, strict=True)
            if forward >= reach - eps
        ]
        middle = (min(across) + max(across)) / 2
        return [reach * unit[0] - middle * unit[1], reach * unit[1] + middle * unit[0]]

    def _ray_point(self, unit: tuple[float, float]) -> list[float]:
        """Return the farthest crossing of the outline by the ray from the origin along *unit*.

        Args:
            unit: the unit direction.

        Returns:
            The ``[x, y]`` point.

        Raises:
            Bosl2ValueError: if the ray crosses no segment of the outline.

        """
        reach: float | None = None
        count = len(self.points)
        for i in range(count):
            ax, ay = float(self.points[i][0]), float(self.points[i][1])
            bx, by = float(self.points[(i + 1) % count][0]), float(self.points[(i + 1) % count][1])
            denom = (bx - ax) * unit[1] - (by - ay) * unit[0]
            if abs(denom) < 1e-12:
                continue
            step = -(ax * unit[1] - ay * unit[0]) / denom
            if not -1e-12 <= step <= 1 + 1e-12:
                continue
            forward = (ax + step * (bx - ax)) * unit[0] + (ay + step * (by - ay)) * unit[1]
            if forward >= 0 and (reach is None or forward > reach):
                reach = forward
        if reach is None:
            raise Bosl2ValueError(
                f"the anchor direction {list(unit)} leaves this outline without crossing it, so "
                "there is no point on the shape to anchor to. Use atype=HULL, which is defined "
                "for every direction."
            )
        return [reach * unit[0], reach * unit[1]]


def path_anchor_2d(points: "PathLike", atype: "str | AnchorType") -> AnchorGeom2D:
    """Return the anchor geometry *atype* names for an outline.

    Args:
        points: the outline, in order.
        atype: ``HULL``, ``INTERSECT`` or ``BOX``, as the enum or its string spelling.

    Returns:
        The geometry to read the anchor off.

    Raises:
        Bosl2ValueError: If *atype* is none of the three.

    """
    kind = norm_atype(atype)
    if kind is AnchorType.BOX:
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        return TrapezoidAnchor2D(
            width1=max(xs) - min(xs),
            height=max(ys) - min(ys),
            shift=0.0,
        )
    return PathAnchor2D(points, extent=kind is AnchorType.HULL)


def anchor_offset_box(size: "Sequence[float]", anchor: "Anchor | Sequence[float]") -> list[float]:
    """Return the translation that brings a box anchor to the origin.

    The nominal-anchor-box case (SPEC S-2a), kept as a function because that is how the shape
    wrappers spell it: a shape that carries only a *size* has only a box to anchor to.

    Args:
        size: the box, ``[width, length]``.
        anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2- or 3-vector.

    Returns:
        The ``[dx, dy]`` translation.

    """
    return TrapezoidAnchor2D(width1=float(size[0]), height=float(size[1])).offset(anchor)
