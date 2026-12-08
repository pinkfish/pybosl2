# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/sdf/shapes2d.py
#    The 2-D layer: PyShape2D (the lazy symbolic 2-D SDF, extruded to a specific height to
#    become a PyShape) and its constructors -- circle2d/rect2d/polygon2d/stroke2d/
#    hull2d_discs/supershape2d.
#

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, Callable, NoReturn, cast

import numpy as np

if TYPE_CHECKING:
    from collections.abc import Sequence


from pybosl2._anchoring import AnchorGeom2D, EllipseAnchor2D, PathAnchor2D, TrapezoidAnchor2D
from pybosl2._anchoring import path_anchor_2d as _path_anchor_2d
from pybosl2._backend import check_operand_backend as _check_operand_backend
from pybosl2._backend import require_same_backend as _require_same_backend
from pybosl2._backend import unsupported_feature as _unsupported_feature
from pybosl2._edges_lang import Anchor
from pybosl2._helpers import AnchorType
from pybosl2._helpers import pick_radius as _pick_radius
from pybosl2._helpers import rect_path as _rect_path
from pybosl2._helpers import regular_ngon_path as _regular_ngon_path
from pybosl2._helpers import text_size as _text_size
from pybosl2.bounds import Bounds2D
from pybosl2.color import Colorable
from pybosl2.distributors import Distributable
from pybosl2.enums import EdgeMode, HAlign, RectAnchorType, VAlign
from pybosl2.exceptions import BackendRuntimeMissingError, Bosl2ValueError, UnsupportedByBackendError
from pybosl2.path2d import Path2D
from pybosl2.paths import require_path
from pybosl2.sdf._constants import CENTER
from pybosl2.sdf._libfive import lv
from pybosl2.sdf._resolution import refuse_bad_res
from pybosl2.sdf.paths import (
    _PENALTY,
    _collinear,
    _corner_circle_centres,
    _corner_cut_points,
    _dilated_polygon_sdf,
    _halfplane_max_sdf,
    _hull2d_points,
    _lv_hypot,
    _polygon_dist2_xy,
    _polygon_sdf_xy,
    _radius,
    _rect2d,
    as_path_list,
    as_points,
)
from pybosl2.sdf.paths import (
    disc_hull_features as _disc_hull_features,
)
from pybosl2.sdf.paths import (
    disc_hull_sdf_xy as _disc_hull_sdf_xy,
)
from pybosl2.sdf.paths import (
    drop_contained_discs as _drop_contained_discs,
)
from pybosl2.sdf.paths import (
    supershape_path as _supershape_path,
)
from pybosl2.sdf.shapes3d import PyShape

# ---------------------------------------------------------------------------
# Section: 2-D shapes (PyShape2D) -- symbolic 2-D SDFs that extrude into PyShapes
# ---------------------------------------------------------------------------


#: A 2-D shape's rotational symmetry: the point it turns about without its bounding box changing,
#: and the smallest turn that leaves it identical -- ``0`` for a shape with no smallest one, which
#: is to say a circle. It exists for the reason the 3-D `Symmetry` does (SPEC S-2b, PAR-5): a bound
#: is a *claim*, and the one `rotate` computes is the axis-aligned box of the rotated **corner
#: box**. That is exact at multiples of 90 degrees and for a rectangle at any angle, and wrong by
#: 2.07 for a circle of radius 5 turned 45 degrees, which cannot have moved at all.
#:
#: A 2-D rotation is always about the origin, so unlike the 3-D record this needs no direction --
#: only whether the symmetry point *is* the origin, and whether the angle is a whole number of
#: steps. `translate` carries the point along; everything else drops it, because a shape that has
#: been cut, unioned or scaled is no longer the shape whose symmetry was recorded.
Symmetry2D = tuple[tuple[float, float], float]


#: A containment tighter than the box: `(points, radius)` claims the shape lies inside the convex
#: hull of *points* grown by a disc of *radius*. The 2-D twin of `pybosl2.sdf.shapes3d.Hull`, and
#: only `rotate` reads it, for the same reason: at an angle that is not a symmetry step the rotated
#: corner box was the only answer available, and it is exact only for a shape that fills its box.
#:
#: The one thing a constructor must get right is that the hull really does contain the shape. Claim
#: too little and `rotate` reports a box the shape does not fit in, which clips it at mesh time --
#: silently, and in the shape rather than in a number. Claiming too much is merely useless: the
#: rotated corner box is always computed as well and the tighter of the two is kept per axis, so a
#: loose claim never reaches the answer.
#:
#: A polygon's own points are the exact extreme set, because the maximum of a linear function over
#: a polygon is attained at a vertex -- which holds for a concave outline and a star as much as for
#: a convex one. The radius is for the shapes that have no finite extreme set: a circle is its
#: centre and its radius, and a rounded rectangle is the four corners of the box it insets to, grown
#: by the rounding.
Hull2D = tuple[list[list[float]], float]


def _turns_onto_itself(symmetry: "Symmetry2D | None", turn: float) -> bool:
    """Report whether this rotation leaves the shape, and so its bounding box, exactly as it is.

    Args:
        symmetry: the shape's recorded symmetry, or None.
        turn: the rotation in degrees, about the origin.

    Returns:
        True if the box may be kept unchanged.

    """
    if symmetry is None:
        return False
    (px, py), step = symmetry
    if abs(px) > 1e-9 or abs(py) > 1e-9:
        return False  # a shape turned about a point that is not its own centre does move
    if step <= 0:
        return True  # circular: any angle will do
    multiple = turn / step
    return abs(multiple - round(multiple)) < 1e-9


class SdfShape2D(Colorable, Distributable):
    """A lazy 2-D shape: a symbolic signed-distance function of (x, y) plus bounds -- the flat.

    sibling of PyShape, for building lid-pattern shapes (shapes.py/tesselations.py) entirely in
    SDF-land. Compose with translate/rotate/scale/mirror, the boolean operators, and the two
    ops SDFs do BETTER than polygon math: offset() (a single subtraction -- exact, rounded,
    no self-intersection cleanup) and outline() (|d| - w/2, the centered outline strip).

    A 2-D SDF can't be meshed directly (frep() is 3-D only), so a PyShape2D turns into real
    geometry by extruding: extrude(height) / linear_extrude(height=...) return a PyShape (with
    the same optional rim roundover/flare treatments as polygon_prism()). Anything else a
    PyShape2D doesn't define **refuses** under its own name: the fallback used to mesh a thin
    (0.01) extrusion and forward the attribute to that, which the docstring called "almost never
    what you want" and left in place anyway (T137).
    """

    backend = "sdf"

    #: This shape is two-dimensional; see CsgSolid.dimensions (SPEC E-7).
    dimensions = 2

    def __init__(self, sdf_fn: Callable, mn: Sequence[float], mx: Sequence[float], res: int = 10):  # type: ignore[type-arg]
        refuse_bad_res(res)
        self._sdf_fn = sdf_fn
        self.mn = [float(mn[0]), float(mn[1])]
        self.mx = [float(mx[0]), float(mx[1])]
        self.res = res
        #: Colour and preview modifier ride along with the field as metadata and are applied when
        #: the shape becomes geometry, which for a 2-D SDF means when it is extruded. Same scheme
        #: as SdfSolid: recording them costs nothing and keeps the chain in SDF-land (SPEC C-19).
        self._colour: tuple[Any, float | None] | None = None
        self._modifier: str | None = None
        #: The nominal anchor box (SPEC S-2a), if one was attached.
        self._size: list[float] | None = None
        #: The rotational symmetry, when the constructor knows one. See `Symmetry2D`.
        self._symmetry: "Symmetry2D | None" = None
        #: A containment tighter than the box, when the constructor knows one. See `Hull2D`.
        self._hull: "Hull2D | None" = None
        #: The shape's extreme set as discs, ``[(x, y, radius), ...]``, when one radius will not
        #: do. `Hull2D` carries a *single* radius, which is all a constructor needs -- a circle is
        #: a point and a radius, a rounded rectangle four points and a rounding -- but the hull of
        #: unequal discs is extreme in several radii at once, so it records them here and stays
        #: hullable itself (T140). `hull` prefers this when set and derives it from `_hull`
        #: otherwise; `bounds` does not read it, because `_hull` already answers that question.
        self._hull_discs: "list[tuple[float, float, float]] | None" = None
        #: What `anchor=` is measured against, and where that geometry's centre now sits. A 2-D
        #: field shape used to answer every anchor off its bounding box, which put the anchor
        #: *off the shape* for six of the nine flat constructors -- 11.18mm outside a 5-pointed
        #: star, 4.14mm outside a circle at a corner anchor -- and disagreed with the CSG backend
        #: by up to 21mm, where SPEC PAR-5 requires the two to agree on anchoring. The constructor
        #: records the same geometry BOSL2 attaches to the shape and `anchor_point` reads the
        #: anchor off that instead (T159). `translate` carries the centre along; everything else
        #: drops the claim, for the reason `Symmetry2D` gives -- a shape that has been cut,
        #: unioned, turned or scaled is no longer the shape whose geometry was recorded, and the
        #: box is the honest answer again.
        self._anchor_geom: "AnchorGeom2D | None" = None
        self._anchor_origin: list[float] = [0.0, 0.0]
        #: Whether `_hull` is the shape's *extreme set* and not merely something containing it.
        #: `bounds` only needs containment, and is happy with a loose claim; `hull` needs
        #: tightness, because an over-claiming hull adds material the caller can see. Exactly one
        #: producer is loose -- `_rect_hull`'s fallback for a rectangle rounded by *unequal* radii,
        #: which returns the plain corners because no finite point set is that shape's extreme set
        #: (T139). The two requirements were conflated until `hull` started reading the claim.
        self._hull_tight: bool = True
        # Flattened boolean operands so chained `a | b | c`, `a & b & c`, and `a - b - c`
        # always fold into balanced O(log N) libfive trees (SPEC B-11).
        self._union_terms: tuple[Callable[..., Any], ...] | None = None
        self._intersect_terms: tuple[Callable[..., Any], ...] | None = None
        self._diff_terms: tuple[Callable[..., Any], tuple[Callable[..., Any], ...]] | None = None

    @property
    def size(self) -> "list[float] | None":
        """Return the nominal anchor box, or None if this shape never had one (SPEC S-2a)."""
        return None if self._size is None else list(self._size)

    def _wrap(self, sdf_fn: Callable, mn: Sequence[float], mx: Sequence[float]) -> PyShape2D:  # type: ignore[type-arg]
        out = PyShape2D(sdf_fn, mn, mx, self.res)
        out._colour = self._colour
        out._modifier = self._modifier
        out._size = None if self._size is None else list(self._size)
        return out

    # ------------------------------------------------------------------
    # Colour, as metadata on the field (SPEC C-19, S-37)
    # ------------------------------------------------------------------

    def _recoloured(self, colour: "tuple[Any, float | None] | None", modifier: str | None) -> PyShape2D:
        out = self._wrap(self._sdf_fn, self.mn, self.mx)
        out._colour = colour
        out._modifier = modifier
        return out

    def _color_native(self, c: Any = None, alpha: float | None = None) -> PyShape2D:
        """Record the colour; it is applied when the shape is extruded into geometry."""
        return self._recoloured((c, alpha), self._modifier)

    def _highlight_native(self) -> PyShape2D:
        """Record the highlight (``#``) modifier."""
        return self._recoloured(self._colour, "highlight")

    def _ghost_native(self) -> PyShape2D:
        """Record the ghost (``%``) modifier."""
        return self._recoloured(self._colour, "ghost")

    def _apply_appearance(self, built: Any) -> Any:
        """Apply any recorded colour/modifier to *built* and return it."""
        if self._colour is not None:
            colour, alpha = self._colour
            built = built.color(colour, alpha) if alpha is not None else built.color(colour)
        if self._modifier == "highlight":
            built = built.highlight()
        elif self._modifier == "ghost":
            built = built.ghost()
        return built

    # ------------------------------------------------------------------
    # Transforms the shared contract expects of any shape (SPEC C-15, C-22)
    # ------------------------------------------------------------------

    def multmatrix(self, matrix: "Sequence[Sequence[float]] | np.ndarray") -> PyShape2D:
        """Apply an affine matrix to the field, exact and free.

        Accepts the 4x4 the rest of the library speaks -- the distributors build 4x4 matrices for
        both dimensions -- and uses its 2-D part. A matrix with a Z component that would move the
        shape out of its plane is refused rather than silently flattened.

        Args:
            matrix: a 3x3 or 4x4 affine matrix.

        Returns:
            The transformed shape.

        Raises:
            Bosl2ValueError: If the matrix is not 3x3 or 4x4, is singular, or would move a 2-D
                shape out of the Z=0 plane.

        Examples:
            .. pythonscad-example::

                from pybosl2 import square, use_backend

                with use_backend("sdf"):
                    shape = square([20, 10]).multmatrix(
                        [[1, 0, 0, 5], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
                    )
                shape.linear_extrude(height=4).show()

        """
        m = np.asarray(matrix, dtype=float)
        if m.shape == (4, 4):
            if not (np.allclose(m[2, :3], [0.0, 0.0, 1.0]) and abs(float(m[2, 3])) < 1e-12):
                raise Bosl2ValueError(
                    "multmatrix(): this matrix moves the shape out of the Z=0 plane, which a 2-D "
                    "shape cannot represent. Extrude it first with `.linear_extrude(height=...)`."
                )
            m = np.array([[m[0, 0], m[0, 1], m[0, 3]], [m[1, 0], m[1, 1], m[1, 3]], [0.0, 0.0, 1.0]])
        elif m.shape != (3, 3):
            raise Bosl2ValueError(f"multmatrix() requires a 3x3 or 4x4 matrix, got {m.shape}.")
        try:
            mt = np.linalg.inv(m)
        except np.linalg.LinAlgError:
            raise Bosl2ValueError("multmatrix() requires an invertible matrix.") from None

        fn = self._sdf_fn

        def new_fn(x, y):  # type: ignore[no-untyped-def]
            return fn(mt[0, 0] * x + mt[0, 1] * y + mt[0, 2], mt[1, 0] * x + mt[1, 1] * y + mt[1, 2])

        corners = [
            [self.mn[0], self.mn[1]],
            [self.mx[0], self.mn[1]],
            [self.mn[0], self.mx[1]],
            [self.mx[0], self.mx[1]],
        ]
        moved = [
            [m[0, 0] * c[0] + m[0, 1] * c[1] + m[0, 2], m[1, 0] * c[0] + m[1, 1] * c[1] + m[1, 2]] for c in corners
        ]
        return self._wrap(
            new_fn,
            [min(c[i] for c in moved) for i in range(2)],
            [max(c[i] for c in moved) for i in range(2)],
        )

    # ------------------------------------------------------------------
    # Anchoring (SPEC C-10, S-2a) -- box arithmetic, which an SDF shape knows exactly
    # ------------------------------------------------------------------

    def _resolve_bounds(self, bbox: "Sequence[Sequence[float]] | None" = None) -> tuple[list[float], list[float]]:
        """Return ``(centre, size)`` for anchoring, from *bbox* if given or this shape's own box."""
        if bbox is None:
            return self._center_size()
        arr = np.asarray(bbox, dtype=float)
        if arr.shape != (2, 2):
            raise Bosl2ValueError("bbox must be [[min_x, min_y], [max_x, max_y]].")
        lo, hi = arr[0], arr[1]
        if not bool(np.all(hi >= lo - 1e-12)):
            raise Bosl2ValueError("bbox must have max >= min on both axes.")
        return [float((lo[i] + hi[i]) / 2) for i in range(2)], [float(hi[i] - lo[i]) for i in range(2)]

    def anchor_point(
        self, anchor: "Anchor | Sequence[float]", bbox: "Sequence[Sequence[float]] | None" = None
    ) -> list[float]:
        """Return the 2-D point for the given anchor.

        The same anchor vocabulary *and the same arithmetic* the CSG 2-D shape uses (SPEC C-10,
        PAR-5): the constructor records the geometry BOSL2 attaches to this shape -- `r=` for a
        circle, `size=`/`size2=` for a rectangle or trapezoid, the outline with `extent=` for a
        polygon -- and the anchor is read off that, by the one implementation in
        :mod:`pybosl2._anchoring`.

        It used to be read off the bounding box, which is a different answer for every shape whose
        outline does not touch all four sides of its box: a pentagon of radius 5 at ``anchor=LEFT``
        came back at the box's left-edge midpoint while CSG brought the vertex 2.939 in y away, and
        a corner anchor on a circle of radius 10 came back 4.142 **outside** the circle (T159). A
        shape with no recorded geometry -- `text2d`, anything built by a boolean or a transform
        other than `translate` -- still answers off the box, which is all it knows.

        Args:
            anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2-vector.
            bbox: override box, ``[[min_x, min_y], [max_x, max_y]]``.

        Returns:
            The ``[x, y]`` point.
        """
        if bbox is None and self._anchor_geom is not None:
            at = self._anchor_geom.point(anchor)
            return [self._anchor_origin[i] + at[i] for i in range(2)]
        centre, size = self._resolve_bounds(bbox)
        vec = list(anchor.vector_2d) if isinstance(anchor, Anchor) else list(anchor)
        return [centre[i] + vec[i] * size[i] / 2 for i in range(2)]

    def reanchor(
        self, anchor: "Anchor | Sequence[float]", bbox: "Sequence[Sequence[float]] | None" = None
    ) -> PyShape2D:
        """Move this shape so that *anchor* lands on the origin.

        Args:
            anchor: an :class:`~pybosl2._edges_lang.Anchor` or a 2-vector.
            bbox: override box, ``[[min_x, min_y], [max_x, max_y]]``.

        Returns:
            The moved shape.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Anchor, square, use_backend

                with use_backend("sdf"):
                    shape = square([20, 10]).reanchor(Anchor.LEFT)
                shape.linear_extrude(height=4).show()

        """
        point = self.anchor_point(anchor, bbox=bbox)
        return self.translate([-point[0], -point[1]])

    def with_nominal_size(self, size: "Sequence[float]", *, anchor: Any = None) -> PyShape2D:
        """Return this shape carrying *size* as its nominal anchor box (SPEC S-2a).

        Args:
            size: the nominal box, ``[width, length]``.
            anchor: accepted for signature parity; the 2-D shape tracks only the box.

        Returns:
            A copy carrying the nominal size.
        """
        _ = anchor
        out = self._wrap(self._sdf_fn, self.mn, self.mx)
        out._size = [float(v) for v in size]
        return out

    # ------------------------------------------------------------------
    # The CSG-only surface, refused explicitly (SPEC C-13, PAR-3)
    # ------------------------------------------------------------------

    def _refuse_csg_only(self, feature: str) -> "NoReturn":
        """Raise the standard refusal for a CSG-only feature (SPEC B-4, E-2)."""
        raise UnsupportedByBackendError(
            feature,
            "sdf",
            hint=(
                "attachment and tagging need a shape's edge structure, which a distance field "
                "does not retain. Build it on the default (csg) backend, or extrude this field "
                "and bring it across with `.to_csg()`."
            ),
        )

    # These take `*_args` deliberately. A refusal must fire however it is called, and copying
    # the CSG signature verbatim made `sdf_shape.attach()` raise TypeError about missing
    # arguments instead of the error that teaches (SPEC E-2). The loose form costs the contract
    # nothing: `(*args: Any, **kwargs: Any)` satisfies any protocol signature, so `Shape`
    # declares the real one and callers are checked against that (SPEC C-23).
    def attach(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: attachment is a CSG-backend feature (SPEC C-13)."""
        self._refuse_csg_only("attach")

    def position(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: attachment is a CSG-backend feature (SPEC C-13)."""
        self._refuse_csg_only("position")

    def align(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: attachment is a CSG-backend feature (SPEC C-13)."""
        self._refuse_csg_only("align")

    def tag(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: tagging serves attachment, which is CSG-only (SPEC C-13)."""
        self._refuse_csg_only("tag")

    def tag_this(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: tagging serves attachment, which is CSG-only (SPEC C-13)."""
        self._refuse_csg_only("tag_this")

    def diff(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: tag-driven boolean resolution is CSG-only (SPEC C-13). Use `-` instead."""
        self._refuse_csg_only("diff")

    def intersect(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: tag-driven boolean resolution is CSG-only (SPEC C-13). Use `&` instead."""
        self._refuse_csg_only("intersect")

    def realize(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: there are no attachments to resolve; attachment is CSG-only (SPEC C-13)."""
        self._refuse_csg_only("realize")

    def minkowski(self, *_args: Any, **_kwargs: Any) -> "NoReturn":
        """Refuse: a Minkowski sum of two fields has no closed form (SPEC B-4).

        `offset()` is the SDF answer for the common case -- growing a shape by a radius is a
        single subtraction on the field, exact and free.
        """
        raise UnsupportedByBackendError(
            "minkowski",
            "sdf",
            hint="a Minkowski sum has no closed-form distance field; use `.offset(r)` to grow a "
            "shape by a radius, which an SDF does exactly.",
        )

    def _distribute(self, mats: list[Any]) -> list:  # type: ignore[type-arg]
        """Return one transformed copy per matrix -- the hook `Distributable` builds on."""
        return [self.multmatrix(m) for m in mats]

    def left(self, x: float) -> PyShape2D:
        """Move this shape *x* in -X.

        Args:
            x: The X coordinate.
        """
        return self.translate([-x, 0.0])

    def right(self, x: float) -> PyShape2D:
        """Move this shape *x* in +X.

        Args:
            x: The X coordinate.
        """
        return self.translate([x, 0.0])

    def forward(self, y: float) -> PyShape2D:
        """Move this shape *y* in -Y.

        Args:
            y: The Y coordinate.
        """
        return self.translate([0.0, -y])

    def back(self, y: float) -> PyShape2D:
        """Move this shape *y* in +Y.

        Args:
            y: The Y coordinate.
        """
        return self.translate([0.0, y])

    def show(self) -> PyShape2D:
        """Refuse to render a 2-D field, naming the extrusion that would make it renderable.

        Returns:
            Never returns.

        Raises:
            UnsupportedByBackendError: Always -- a 2-D distance field has no rendering of its own.
        """
        from pybosl2.exceptions import UnsupportedByBackendError

        raise UnsupportedByBackendError(
            "show",
            "sdf",
            hint="a 2-D distance field has no rendering of its own -- extrude it first, e.g. "
            "shape.linear_extrude(height=5).show().",
        )

    # ---- transforms ----

    def translate(self, v: Sequence[float]) -> PyShape2D:
        tx, ty = float(v[0]), float(v[1])
        fn = self._sdf_fn
        new_fn = lambda x, y: fn(x - tx, y - ty)  # noqa: E731
        out = self._wrap(
            new_fn,
            [self.mn[0] + tx, self.mn[1] + ty],
            [self.mx[0] + tx, self.mx[1] + ty],
        )
        if self._symmetry is not None:
            (px, py), step = self._symmetry
            out._symmetry = ((px + tx, py + ty), step)
        if self._hull is not None:
            points, radius = self._hull
            out._hull = ([[p[0] + tx, p[1] + ty] for p in points], radius)
            out._hull_tight = self._hull_tight
        if self._hull_discs is not None:
            out._hull_discs = [(c[0] + tx, c[1] + ty, c[2]) for c in self._hull_discs]
        if self._anchor_geom is not None:
            out._anchor_geom = self._anchor_geom
            out._anchor_origin = [self._anchor_origin[0] + tx, self._anchor_origin[1] + ty]
        return out

    def rotate(self, a: float | Sequence[float]) -> PyShape2D:
        """Rotate by `a` degrees around the origin -- a plain scalar, or the native.

        [0, 0, a] vector spelling (only z-rotation makes sense for a 2-D shape; the x/y
        components must be 0), so migrated call sites keep working unchanged.

        Args:
            a: The shape or value to combine.

        """
        if not isinstance(a, (int, float)):
            if not (len(a) == 3):
                raise Bosl2ValueError(f"2-D rotate only supports [0, 0, angle], got {a}")
            if a[0]:
                raise Bosl2ValueError(f"2-D rotate only supports [0, 0, angle], got {a}")
            if a[1]:
                raise Bosl2ValueError(f"2-D rotate only supports [0, 0, angle], got {a}")
            turn = float(a[2])
        else:
            turn = float(a)
        angle = math.radians(turn)
        c, s = math.cos(angle), math.sin(angle)
        fn = self._sdf_fn
        new_fn = lambda x, y: fn(c * x + s * y, -s * x + c * y)  # noqa: E731
        if _turns_onto_itself(self._symmetry, turn):
            out = self._wrap(new_fn, self.mn, self.mx)
            out._symmetry = self._symmetry
            out._hull = self._hull
            return out
        corners = [
            [self.mn[0], self.mn[1]],
            [self.mx[0], self.mn[1]],
            [self.mn[0], self.mx[1]],
            [self.mx[0], self.mx[1]],
        ]
        rot = [[c * p[0] - s * p[1], s * p[0] + c * p[1]] for p in corners]
        new_mn = [min(p[0] for p in rot), min(p[1] for p in rot)]
        new_mx = [max(p[0] for p in rot), max(p[1] for p in rot)]
        # At an angle that is not a symmetry step the rotated corner box was the only answer
        # available, and it is exact only for a shape that fills its box. A shape that knows a
        # tighter containment records it in `_hull`, and this is the only place that reads one:
        # both boxes contain the shape, so the tighter of the two on each axis does too (T136).
        turned = None
        if self._hull is not None:
            points, radius = self._hull
            moved = [[c * p[0] - s * p[1], s * p[0] + c * p[1]] for p in points]
            for axis in (0, 1):
                new_mn[axis] = max(new_mn[axis], min(p[axis] for p in moved) - radius)
                new_mx[axis] = min(new_mx[axis], max(p[axis] for p in moved) + radius)
            turned = (moved, radius)
        out = self._wrap(new_fn, new_mn, new_mx)
        out._hull = turned
        out._hull_tight = self._hull_tight
        if self._hull_discs is not None:
            out._hull_discs = [(c * d[0] - s * d[1], s * d[0] + c * d[1], d[2]) for d in self._hull_discs]
        return out

    def scale(self, v: float | Sequence[float]) -> PyShape2D:
        s = [float(v), float(v)] if isinstance(v, (int, float)) else [float(a) for a in v]
        if not (all((a > 0 for a in s))):
            raise Bosl2ValueError(f"scale() factors must be positive, got {s}")
        fn = self._sdf_fn
        smin = min(s)
        new_fn = lambda x, y: smin * fn(x / s[0], y / s[1])  # noqa: E731
        out = self._wrap(
            new_fn,
            [self.mn[0] * s[0], self.mn[1] * s[1]],
            [self.mx[0] * s[0], self.mx[1] * s[1]],
        )
        # As in 3-D: scaling a point set is still a point set, while an unevenly scaled disc is an
        # ellipse and no longer a `Hull2D`.
        if self._hull is not None:
            points, radius = self._hull
            if radius == 0.0 or s[0] == s[1]:
                out._hull = ([[p[0] * s[0], p[1] * s[1]] for p in points], radius * s[0])
                out._hull_tight = self._hull_tight
                if self._hull_discs is not None:
                    out._hull_discs = [(c[0] * s[0], c[1] * s[1], c[2] * s[0]) for c in self._hull_discs]
        return out

    def mirror(self, v: Sequence[float]) -> PyShape2D:
        """Mirror across the line through the origin whose NORMAL is `v` (native convention).

        Args:
            v: The vector.
        """
        nx, ny = float(v[0]), float(v[1])
        nlen = math.hypot(nx, ny)
        nx, ny = nx / nlen, ny / nlen
        fn = self._sdf_fn
        # reflect: p - 2*(p.n)n
        new_fn = lambda x, y: fn(x - 2 * (x * nx + y * ny) * nx, y - 2 * (x * nx + y * ny) * ny)  # noqa: E731
        corners = [
            [self.mn[0], self.mn[1]],
            [self.mx[0], self.mn[1]],
            [self.mn[0], self.mx[1]],
            [self.mx[0], self.mx[1]],
        ]
        ref = [
            [
                p[0] - 2 * (p[0] * nx + p[1] * ny) * nx,
                p[1] - 2 * (p[0] * nx + p[1] * ny) * ny,
            ]
            for p in corners
        ]
        out = self._wrap(
            new_fn,
            [min(p[0] for p in ref), min(p[1] for p in ref)],
            [max(p[0] for p in ref), max(p[1] for p in ref)],
        )
        # A reflection is an isometry, so it carries the extreme-point claim exactly: reflect the
        # points and the radius is unchanged. Worth propagating because `hull` reads this claim and
        # refuses without one (T139), and `xflip`/`yflip` are spelled through here.
        if self._hull is not None:
            points, radius = self._hull
            out._hull = (
                [[p[0] - 2 * (p[0] * nx + p[1] * ny) * nx, p[1] - 2 * (p[0] * nx + p[1] * ny) * ny] for p in points],
                radius,
            )
            out._hull_tight = self._hull_tight
        if self._hull_discs is not None:
            out._hull_discs = [
                (
                    c[0] - 2 * (c[0] * nx + c[1] * ny) * nx,
                    c[1] - 2 * (c[0] * nx + c[1] * ny) * ny,
                    c[2],
                )
                for c in self._hull_discs
            ]
        return out

    # ---- booleans ----

    @staticmethod
    def _balanced2d(op: Callable[[Any, Any], Any], items: list[Any]) -> Any:
        while len(items) > 1:
            items = [op(items[i], items[i + 1]) if i + 1 < len(items) else items[i] for i in range(0, len(items), 2)]
        return items[0]

    @classmethod
    def _union_pair(cls, a: PyShape2D, b: PyShape2D) -> PyShape2D:
        fns: list[Callable[..., Any]] = []
        for s in (a, b):
            if s._union_terms is not None:
                fns.extend(s._union_terms)
            else:
                fns.append(s._sdf_fn)

        def new_fn(x, y):  # type: ignore[no-untyped-def]
            return cls._balanced2d(lv.min, [f(x, y) for f in fns])

        out = a._wrap(
            new_fn,
            [min(a.mn[i], b.mn[i]) for i in range(2)],
            [max(a.mx[i], b.mx[i]) for i in range(2)],
        )
        out._union_terms = tuple(fns)
        return out

    @classmethod
    def _intersect_pair(cls, a: PyShape2D, b: PyShape2D) -> PyShape2D:
        fns: list[Callable[..., Any]] = []
        for s in (a, b):
            if s._intersect_terms is not None:
                fns.extend(s._intersect_terms)
            else:
                fns.append(s._sdf_fn)

        def new_fn(x, y):  # type: ignore[no-untyped-def]
            return cls._balanced2d(lv.max, [f(x, y) for f in fns])

        out = a._wrap(
            new_fn,
            [max(a.mn[i], b.mn[i]) for i in range(2)],
            [min(a.mx[i], b.mx[i]) for i in range(2)],
        )
        out._intersect_terms = tuple(fns)
        return out

    @classmethod
    def _diff_pair(cls, a: PyShape2D, b: PyShape2D) -> PyShape2D:
        # Prune strictly disjoint cutters so libfive never evaluates dead subtrees (SPEC B-11).
        if b.mx[0] < a.mn[0] - 1e-9 or b.mn[0] > a.mx[0] + 1e-9 or b.mx[1] < a.mn[1] - 1e-9 or b.mn[1] > a.mx[1] + 1e-9:
            return a

        if a._diff_terms is not None:
            fa, prior_tools = a._diff_terms
            fns: list[Callable[..., Any]] = list(prior_tools)
        else:
            fa = a._sdf_fn
            fns = []
        if b._union_terms is not None:
            fns.extend(b._union_terms)
        else:
            fns.append(b._sdf_fn)

        def new_fn(x, y):  # type: ignore[no-untyped-def]
            return lv.max(fa(x, y), -cls._balanced2d(lv.min, [f(x, y) for f in fns]))

        out = a._wrap(new_fn, list(a.mn), list(a.mx))
        out._diff_terms = (fa, tuple(fns))
        return out

    def __or__(self, other: PyShape2D) -> PyShape2D:
        _check_operand_backend("sdf", other, 2)
        return self._union_pair(self, other)

    def __and__(self, other: PyShape2D) -> PyShape2D:
        _check_operand_backend("sdf", other, 2)
        return self._intersect_pair(self, other)

    def __sub__(self, other: PyShape2D) -> PyShape2D:
        _check_operand_backend("sdf", other, 2)
        return self._diff_pair(self, other)

    def __ror__(self, other: PyShape2D) -> PyShape2D:
        _check_operand_backend("sdf", other, 2)
        return self._union_pair(other, self)

    def __rand__(self, other: PyShape2D) -> PyShape2D:
        _check_operand_backend("sdf", other, 2)
        return self._intersect_pair(other, self)

    def __rsub__(self, other: PyShape2D) -> PyShape2D:
        _check_operand_backend("sdf", other, 2)
        return self._diff_pair(other, self)

    def __add__(self, other: Any) -> PyShape2D:
        try:
            len(other)
            return self.translate(other)
        except (TypeError, ValueError):
            return NotImplemented

    def __radd__(self, other: Any) -> PyShape2D:
        try:
            len(other)
            return self.translate(other)
        except (TypeError, ValueError):
            return NotImplemented

    def __mul__(self, other: Any) -> PyShape2D:
        return self.scale(other)

    def __rmul__(self, other: Any) -> PyShape2D:
        return self.scale(other)

    @staticmethod
    def union(shapes: list[PyShape2D]) -> PyShape2D:
        """Union of many shapes as a balanced pairwise tree. A linear `a | b | c | ...` chain.

        nests one lambda per piece, so composing hundreds of pieces (a dense tiling, say)
        overflows Python's recursion limit when the SDF is finally evaluated -- the tree keeps
        the evaluation depth at log2(n) instead.

        Args:
            shapes: The shapes to combine.

        """
        shapes = list(shapes)
        if not (shapes):
            raise Bosl2ValueError("union() needs at least one shape")
        # A `staticmethod`, so there is no receiver to read the backend from -- but this one lives
        # on `SdfShape2D` and is typed `list[PyShape2D]`, so the backend is the class's own and
        # not "whichever the first shape happens to be". That distinction is the whole defect:
        # with one element the pairwise fold below has nothing to fold and returns its argument,
        # so `sdf_2d.union([csg_2d])` handed back the *CSG* shape -- a result on a backend the
        # receiver did not own, from a call that raised nothing (T138, SPEC A-6, E-3).
        _require_same_backend("union", "sdf", *shapes)
        while len(shapes) > 1:
            shapes = [shapes[i] | shapes[i + 1] if i + 1 < len(shapes) else shapes[i] for i in range(0, len(shapes), 2)]
        return shapes[0]

    union2d = union

    # ---- the ops SDFs are uniquely good at ----

    def offset(self, delta: float = 0, radius: float | None = None) -> PyShape2D:
        """Grow (positive) or shrink (negative) by a distance -- one subtraction on the SDF, no.

        polygon offsetting/self-intersection cleanup. Growth is round-style (matching native
        offset(radius=...)); accepts either the delta= or radius= spelling since they coincide here.

        Args:
            delta: Offset distance; negative shrinks the outline.
            radius: The radius.

        """
        amount = float(radius if radius is not None else delta)
        fn = self._sdf_fn
        new_fn = lambda x, y: fn(x, y) - amount  # noqa: E731
        g = max(amount, 0.0)
        out = self._wrap(new_fn, [self.mn[0] - g, self.mn[1] - g], [self.mx[0] + g, self.mx[1] + g])
        # Growing by `amount` grows the claim's radius by exactly as much: `f - amount` is the set
        # of points within `amount` of the shape, and `conv(P) + ball(r) + ball(a)` is
        # `conv(P) + ball(r + a)`. Only for growth -- shrinking can pull the boundary inside the
        # claim's own points, and then they are no longer a containment (T139).
        if self._hull is not None and amount >= 0:
            points, radius_claim = self._hull
            out._hull = ([list(p) for p in points], radius_claim + amount)
            out._hull_tight = self._hull_tight
        if self._hull_discs is not None and amount >= 0:
            out._hull_discs = [(c[0], c[1], c[2] + amount) for c in self._hull_discs]
        return out

    def outline(self, width: float) -> PyShape2D:
        """Return the centered outline strip of this shape's boundary: |d| - width/2.

        Args:
            width: Width of the drawn line.
        """
        fn = self._sdf_fn
        new_fn = lambda x, y: lv.abs(fn(x, y)) - width / 2  # noqa: E731
        g = width / 2
        return self._wrap(new_fn, [self.mn[0] - g, self.mn[1] - g], [self.mx[0] + g, self.mx[1] + g])

    def fill(self) -> "NoReturn":
        """Refuse: filling an outline is a CSG-backend notion (SPEC PAR-3, B-5).

        This used to work, by extruding the field to a thin solid, meshing it, crossing to CSG,
        projecting to drop the holes, and rebuilding an SDF polygon from the outline. That is the
        silent lossy backend conversion B-5 forbids, and it made `fill` the third case PLAN B-P4
        names: a feature listed in ``CSG_ONLY_FEATURES`` that works anyway, so the refusal never
        fires. `projection` behaved the same way until T4.

        The round trip is still available, said out loud: ``shape.to_csg()`` crosses the boundary
        explicitly, and `fill` there does the same work without pretending to be a field operation.

        Raises:
            UnsupportedByBackendError: always, naming the conversion that does the job.

        """
        raise UnsupportedByBackendError(
            "fill",
            "sdf",
            hint=(
                "filling an outline needs the outline, and a distance field does not retain one. "
                "Cross the boundary explicitly with `.to_csg()` and fill there, which is the same "
                "work this used to do silently."
            ),
        )

    def xflip(self, x: float = 0.0) -> PyShape2D:
        """Mirror this shape across the vertical line x = *x*, keeping the copy left of it.

        When *x* is 0 (the default) the result is the x≤0 half mirrored to the other side:
        ``shape & mirror(VEC_X)`` where ``VEC_X = [1,0,0]``.

        Args:
            x: X-coordinate of the mirror line.

        Returns:
            A new :class:`PyShape2D` with the flipped half.
        """
        translated = self.translate([-float(x), 0.0])
        mirrored = translated.mirror([1.0, 0.0])
        return translated & mirrored

    def yflip(self, y: float = 0.0) -> PyShape2D:
        """Mirror this shape across the horizontal line y = *y*, keeping the copy below it.

        When *y* is 0 (the default) the result is the y≤0 half mirrored to the other side:
        ``shape & mirror(VEC_Y)`` where ``VEC_Y = [0,1,0]``.

        Args:
            y: Y-coordinate of the mirror line.

        Returns:
            A new :class:`PyShape2D` with the flipped half.
        """
        translated = self.translate([0.0, -float(y)])
        mirrored = translated.mirror([0.0, 1.0])
        return translated & mirrored

    def hull(self, *others: PyShape2D) -> PyShape2D:
        """Return the convex hull of this shape and *others* in 2-D.

        Each 2-D shape that a constructor built carries an extreme-point claim (`Hull2D`): the
        points whose convex hull, grown by a radius, contains it. That claim is exactly what a
        hull needs, so this is computed in the field with no meshing and no conversion.

        **Until T139 this never returned a hull.** It extruded each shape to a 0.01mm slab, hulled
        the slabs in 3-D, meshed that, crossed to CSG and projected back, then read `.paths` off
        the projection -- an attribute a `CsgShape2D` does not have, so the point list stayed empty
        and the method fell out of its third `return self`, handing back **the receiver** with every
        other operand silently discarded. At 0.01 it never got that far: a slab that thin meshes to
        nothing at `res=10`, so the 3-D hull raised from inside instead (T138 measured that one).

        Args:
            *others: Additional shapes to hull with.

        Returns:
            A new :class:`PyShape2D` representing the 2-D convex hull.

        Raises:
            UnsupportedByBackendError: If an operand carries no extreme-point claim -- a boolean
                or an `outline` -- because a libfive tree cannot be evaluated from Python, so
                there is no way to ask such a field for its own boundary points.
        """
        if not others:
            return self
        # `s.extrude(...)` is called on every operand, and a `CsgShape2D` has no `extrude`, so a
        # foreign 2-D shape raised `AttributeError: 'openscad.PyOpenSCAD' object has no attribute
        # 'extrude'` from inside the old comprehension (T138, SPEC E-3).
        _require_same_backend("hull", "sdf", *others)
        operands = [self, *others]
        # A *loose* claim is no more usable here than none at all: `bounds` only needs something
        # containing the shape, and a hull built from that adds material at the boundary the claim
        # does not touch (T139).
        claims = [_claim_discs(s) for s in operands]
        usable: list[list[tuple[float, float, float]]] = [c for c in claims if c is not None]
        if len(usable) != len(claims):
            missing = [type(s).__name__ for s, c in zip(operands, claims, strict=True) if c is None]
            raise UnsupportedByBackendError(
                "hull",
                "sdf",
                hint=f"one of the shapes ({', '.join(missing)}) carries no extreme-point claim, and a "
                f"2-D field cannot be asked for its own boundary points -- a libfive tree is not "
                f"evaluable from Python, so there is nothing to take a hull of. A constructor "
                f"(`circle2d`, `rect2d`, `polygon2d`) and anything moved, turned, scaled, mirrored "
                f"or grown from one does carry a claim; a boolean or an `outline` does not. Convert "
                f"explicitly and hull there -- `.to_csg()` then `pybosl2.shapes2d.hull(...)` -- which "
                f"is a one-way trip out of the field, and why it is not taken for you (SPEC B-5).",
            )
        return _hull_from_claims([d for discs in usable for d in discs], res=self.res)

    def bounds(self) -> Bounds2D:
        """Return this shape's axis-aligned bounding box (SPEC S-2b).

        Exact and cheap: every SDF constructor records its tight ``mn``/``mx``, so nothing is
        sampled to answer this.

        Returns:
            The :class:`~pybosl2.bounds.Bounds2D` box, carrying ``min``/``max``, ``center``,
            ``size``, ``width`` and ``length``.

        Examples:
            .. pythonscad-example::

                from pybosl2 import square, use_backend

                with use_backend("sdf"):
                    shape = square([20, 10])
                print(shape.bounds().width)
                shape.linear_extrude(height=4).show()

        """
        return Bounds2D.from_min_max(self.mn, self.mx)

    def _center_size(self) -> tuple[list[float], list[float]]:
        """Return the bounding box as the raw ``(center, size)`` pair the native layer reports."""
        box = self.bounds()
        return list(box.center), list(box.size)

    # ---- to 3-D ----

    def linear_extrude(
        self,
        height: float,
        rounding_top: float = 0,
        rounding_bottom: float = 0,
        center: bool = False,
        convexity: int | None = None,  # noqa: ARG002 - a render hint; the field has no facets
        res: int | None = None,
        scale: "float | Sequence[float] | None" = None,
        twist: float | None = None,
        slices: int | None = None,
    ) -> PyShape:
        """Extrude this 2-D shape to *height* along Z -- the `Flat` contract's spelling.

        The same operation as :meth:`extrude`, under the name the shared contract uses (SPEC C-17)
        and the CSG 2-D shape already used. Having only `extrude` here made a caller's code
        backend-specific for no reason and put a naming divergence in the API rather than in the
        one translation table PLAN B-P2 allows.

        Args:
            height: Extrusion height along Z.
            rounding_top: Rim roundover at the top face.
            rounding_bottom: Rim roundover at the bottom face.
            center: Centre the result on z=0 rather than basing it there.
            convexity: Accepted and ignored -- it is a *renderer* hint about how many times a ray
                crosses the surface, which a distance field has no use for. Its sibling
                :meth:`rotate_extrude` already took it that way, and this one did not: passing it
                raised a bare ``TypeError`` from inside the backend rather than being ignored or
                refused, which is how `Path2D.path_extrude2d` failed under `use_backend("sdf")`
                (SPEC B-9's tessellation carve-out, C-21).
            res: Sampling resolution; the ambient default applies when omitted. Omitted, the ambient
                ``use_defaults(res=...)`` value applies.
                Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
            scale: Refused under its own name. Unlike *convexity* this is not a renderer hint: a
                scaled extrusion is a different surface, and a distance field's extrusion is a
                prism. Declared so the refusal names the argument the caller wrote, the way
                `cyl(teardrop=)` does, instead of a bare ``TypeError`` about a keyword (B-9).
            twist: Refused under its own name, as *scale*.
            slices: Refused under its own name, as *scale* -- it only means anything to a tapered
                or twisted extrusion.

        Returns:
            The extruded :class:`PyShape`.

        Raises:
            UnsupportedByBackendError: If *scale*, *twist* or *slices* is given.

        Examples:
            .. pythonscad-example::

                from pybosl2 import square, use_backend

                with use_backend("sdf"):
                    shape = square([20, 10]).linear_extrude(height=6)
                shape.show()

        """
        shaping = {"scale": scale, "twist": twist, "slices": slices}
        given = [name for name, value in shaping.items() if value is not None]
        if given:
            from pybosl2.exceptions import UnsupportedByBackendError

            raise UnsupportedByBackendError(
                f"linear_extrude({'=, '.join(given)}=)",
                "sdf",
                hint="a distance field's extrusion is a prism; tapering or twisting one is a "
                "different surface, not a render hint that can be ignored the way `convexity` "
                'is. Build it inside `with use_backend("csg")` and bring it over with .to_csg().',
            )
        return self.extrude(
            height,
            rounding_top=rounding_top,
            rounding_bottom=rounding_bottom,
            center=center,
            res=res,
        )

    def extrude(
        self,
        height: float,
        rounding_top: float = 0,
        rounding_bottom: float = 0,
        center: bool = False,
        res: int | None = None,
    ) -> PyShape:
        """Extrude to a specific height along Z (base at z=0, or centered), returning a PyShape.

        The optional rim treatments follow polygon_prism()'s convention (positive roundover,
        negative flare) and reuse the same construction, over this shape's own SDF.

        Args:
            height: Height to extrude to.
            rounding_top: Rounding radius applied to the top edge.
            rounding_bottom: Rounding radius applied to the bottom edge.
            center: Centre the result on z=0 rather than standing it on the plane.
            res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value
                applies.
                Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

        """
        if not (height > 0):
            raise Bosl2ValueError(f"extrude() needs height > 0, got {height}")
        fn = self._sdf_fn
        h = float(height)
        z0 = -h / 2 if center else 0.0

        def sdf_fn(x, y, z):  # type: ignore[no-untyped-def]
            d2d = fn(x, y)
            zz = z - z0
            out = lv.max(d2d, lv.max(zz - h, -zz))
            if rounding_top > 0:
                q1, q2 = d2d + rounding_top, (zz - h) + rounding_top
                out = lv.max(
                    out,
                    lv.min(lv.max(q1, q2), 0) + _lv_hypot(lv.max(q1, 0), lv.max(q2, 0)) - rounding_top,
                )
            if rounding_bottom > 0:
                q1, q2 = d2d + rounding_bottom, -zz + rounding_bottom
                out = lv.max(
                    out,
                    lv.min(lv.max(q1, q2), 0) + _lv_hypot(lv.max(q1, 0), lv.max(q2, 0)) - rounding_bottom,
                )
            if rounding_top < 0:
                f = -rounding_top
                du = lv.min(lv.abs(d2d), f + 1)
                ring = lv.max(f - _lv_hypot(du - f, zz - (h - f)), lv.max(zz - h, (h - f) - zz))
                ring = lv.max(ring, lv.abs(d2d) - f)
                out = lv.min(out, ring)
            if rounding_bottom < 0:
                f = -rounding_bottom
                du = lv.min(lv.abs(d2d), f + 1)
                ring = lv.max(f - _lv_hypot(du - f, zz - f), lv.max(-zz, zz - f))
                ring = lv.max(ring, lv.abs(d2d) - f)
                out = lv.min(out, ring)
            return out

        flare = max(0.0, -rounding_top, -rounding_bottom)
        extruded = PyShape(
            sdf_fn,
            [self.mn[0] - flare, self.mn[1] - flare, z0],
            [self.mx[0] + flare, self.mx[1] + flare, z0 + h],
            res if res is not None else self.res,
        )
        # A 2-D SDF becomes geometry only by extruding, so this is where a recorded colour or
        # preview modifier is handed on -- carried across as metadata, so the result stays a field
        # rather than being meshed to apply it (SPEC C-19, B-5).
        if self._colour is not None or self._modifier is not None:
            extruded._colour = self._colour
            extruded._modifier = self._modifier
        return extruded

    def revolve_sdf(self, angle: float = 360.0, res: int = 10) -> PyShape:
        """Revolve this 2-D profile around the Z axis, returning a 3-D PyShape.

        Args:
            angle: degrees to revolve (default 360 for full solid of revolution)
            res: meshing resolution (default 10). Omitted, the ambient ``use_defaults(res=...)`` value applies.
                Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
        """
        from pybosl2.sdf.skin import _revolve_sdf

        return _revolve_sdf(self, angle=angle, res=res)

    rotate_sweep = revolve_sdf

    def rotate_extrude(
        self,
        angle: float = 360.0,
        convexity: int | None = None,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
        res: int | None = None,
    ) -> PyShape:
        """Revolve this 2-D profile about the Z axis into a solid -- the contract's spelling.

        The same operation as :meth:`revolve_sdf`, under the name `Flat` declares and the CSG 2-D
        shape already used (SPEC C-17, PAR-4). Having only the backend's own name made a caller's
        code backend-specific for no reason.

        Args:
            angle: sweep angle in degrees (default: a full revolution).
            convexity: accepted for signature parity with the CSG spelling; a field has no
                facet count to hint at.
            fn: accepted and ignored -- tessellation is `res` on this backend (SPEC B-9). Omitted, the ambient
                ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back out to fa/fs.
            fa: accepted and ignored, as *fn*. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
            fs: accepted and ignored, as *fn*. Omitted, the ambient ``use_defaults(fs=...)`` value applies.
            res: sampling resolution; the ambient default applies when omitted. Omitted, the ambient
                ``use_defaults(res=...)`` value applies.
                Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

        Returns:
            The revolved :class:`PyShape`.

        Examples:
            .. pythonscad-example::

                from pybosl2 import square, use_backend

                with use_backend("sdf"):
                    shape = square([6, 20]).right(14).rotate_extrude()
                shape.show()

        """
        _ = (convexity, fn, fa, fs)
        return self.revolve_sdf(angle=angle, res=res if res is not None else self.res)

    def distribute_on_path(
        self,
        path: "Path2D",
        num_copies: int | None = None,
        spacing: float | None = None,
        start_pos: float | None = None,
        dist: Sequence[float] | None = None,
        rotate_children: bool = True,
    ) -> PyShape2D:
        """Place copies of this shape along *path*, unioned into one shape (SPEC S-32).

        The 2-D twin of :meth:`pybosl2.sdf.shapes3d.SdfSolid.distribute_on_path`, built on the
        same `Distributable` matrices, so the placement is identical on both backends.

        Args:
            path: the route to place copies along, as a `Path2D` or a point sequence.
            num_copies: how many copies (default: one per path point).
            spacing: distance between copies along the path.
            start_pos: distance along the path to start at.
            dist: explicit distances along the path, one per copy.
            rotate_children: turn each copy to follow the path direction.

        Returns:
            The copies, unioned into one shape.

        Examples:
            .. pythonscad-example::

                from pybosl2 import Path2D, square, use_backend

                with use_backend("sdf"):
                    route = Path2D([[0, 0], [40, 0], [40, 30]])
                    trail = square([6, 4]).distribute_on_path(route, num_copies=8)
                trail.linear_extrude(height=3).show()

        """
        # Built on the inherited `path_copies`, which places the copies, rather than on a second
        # copy of the placement arithmetic: `distribute_on_path` is `path_copies` plus a union,
        # and two implementations of one placement would drift (PLAN O-1c).
        placed: list[PyShape2D] = self.path_copies(
            path,
            spacing=spacing,
            start_pos=start_pos,
            dist=dist,
            rotate_children=rotate_children,
            num_copies=num_copies,
        )
        if not placed:
            raise Bosl2ValueError("distribute_on_path(): the path produced no positions to place a copy at.")
        out = placed[0]
        for piece in placed[1:]:
            out = out | piece
        return out

    def linear_sweep_sdf(  # type: ignore[no-untyped-def]
        self,
        height: float = 1.0,
        twist: float = 0.0,
        scale=1.0,
        shift=(0.0, 0.0),
        center: bool = False,
        slices: int | None = None,
        res: int = 10,
    ) -> PyShape:
        """Extrude this 2-D SDF shape vertically with optional twist, scale, and XY shift.

        Args:
            height: extrusion height (default 1)
            twist: total degrees of twist over *height* (default 0)
            scale: final scale factor or ``[sx, sy]`` at the top (default 1)
            shift: XY displacement of the top relative to the bottom (default [0, 0])
            center: centre the extrusion on Z (default: sits on z=0..height)
            slices: ignored -- the field is continuous, so there is nothing to subdivide (accepted so the signature
                matches the CSG sweep)
            res: meshing resolution (default 10). Omitted, the ambient ``use_defaults(res=...)`` value applies.
                Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
        """
        from pybosl2.sdf.skin import _linear_sweep_sdf

        return _linear_sweep_sdf(
            self,
            height=height,
            twist=twist,
            scale=scale,
            shift=shift,
            center=center,
            slices=slices,
            res=res,
        )

    linear_sweep = linear_sweep_sdf

    def __getattr__(self, name: str) -> Any:
        # A private name is this class's own bookkeeping, probed by copy/pickle/hasattr: answer
        # the miss here rather than meshing the field. Without this, `copy.copy` asked for
        # `__copy__`, the fallback extruded and meshed to answer it, and the lookup recursed until
        # Python gave up -- a `RecursionError` from `copy.copy(circle2d(5))`, measured in the real
        # app, where the solid's own `__getattr__` has had this guard since T3.
        if name.startswith("_"):
            raise AttributeError(name)
        # A feature the other backend owns refuses under its own name, as it does on the solid.
        # `projection` is in `CSG_ONLY_FEATURES` and used to arrive here and *work*, returning a
        # raw `PyOpenSCAD` from inside `use_backend("sdf")` -- the third case PLAN B-P4 names.
        unsupported = _unsupported_feature("sdf", name)
        if unsupported is not None:
            raise unsupported
        # Nothing is left that a *2-D* field can honestly answer by meshing. The solid's fallback
        # forwards the names in `_MESH_OPERATIONS`, because meshing is what they are for; this one
        # had to extrude first, and `extrude(0.01)` is a slab 0.01 thick -- so every answer it
        # gave was about that slab and not about the shape the caller was holding (SPEC B-5).
        raise UnsupportedByBackendError(
            name,
            "sdf",
            hint=f"a 2-D distance field has no {name!r}. Extrude it to the height you mean and "
            f"convert explicitly -- `.extrude(h).to_csg().{name}(...)` -- which is a one-way trip "
            f"out of the field, and why it is not taken for you (SPEC B-5).",
        )


def circle2d(radius: float | None = None, diameter: float | None = None, res: int = 10) -> PyShape2D:
    """Return a circle at the origin -- the exact SDF `length(p) - radius`.

    Args:
        radius: Radius of the circle.
        diameter: Diameter, instead of *radius*.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    """
    rad = _radius(radius=radius, diameter=diameter, dflt=1)
    out = PyShape2D(lambda x, y: _lv_hypot(x, y) - rad, [-rad, -rad], [rad, rad], res)
    out._anchor_geom = EllipseAnchor2D(rad, rad)
    out._symmetry = ((0.0, 0.0), 0.0)
    # A circle *is* a point grown by a disc, which is the `Hull2D` claim exactly. The symmetry
    # above already keeps the box through a turn about the origin; the hull is what keeps it once
    # the circle has been moved off it, where the rotated corner box was 1.85 wide (T136).
    out._hull = ([[0.0, 0.0]], float(rad))
    return out


def _rect_hull(hx: float, hy: float, per_corner: "Sequence[float]", mode: EdgeMode) -> "tuple[Hull2D, bool]":
    """The `Hull2D` claim for a rectangle whose corners are treated by *per_corner*.

    Three cases, and the plain corners are the fallback because they are always safe: the treated
    rectangle is a subset of the untreated one, so `conv(corners)` contains it whatever was done to
    them. What the two special cases buy is tightness after a turn.

    * **Chamfered** -- the chamfer's own endpoints are the shape's vertices, so they are the exact
      extreme set, per-corner amounts and all.
    * **Rounded by one radius** -- a uniformly rounded rectangle is exactly the inset rectangle
      grown by that radius, which is the claim this type is for.
    * **Rounded by different radii** -- insetting by the largest and growing by it again would cut
      inside a corner rounded by less, and a corner rounded by *nothing* is a vertex sitting
      outside that region. Under-claiming is the direction that clips geometry, so this falls back.

    Args:
        hx: Half the width.
        hy: Half the height.
        per_corner: The four amounts, in `_rect2d` corner order.
        mode: Whether the amounts are roundings or chamfers.

    Returns:
        The claim, and whether it is the shape's *extreme set* rather than merely containing it.
        Only the last case is loose, and `hull` refuses on a loose claim rather than over-claiming
        the corners rounded by less than the largest (T139).

    """
    corners = [[sx * hx, sy * hy] for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    if not any(per_corner):
        return (corners, 0.0), True
    if mode is EdgeMode.CHAMFER:
        # _rect2d corner order is [(-,-), (+,-), (-,+), (+,+)].
        signs = [(-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0)]
        points: list[list[float]] = []
        for (sx, sy), cut in zip(signs, per_corner, strict=True):
            points.append([sx * (hx - cut), sy * hy])
            points.append([sx * hx, sy * (hy - cut)])
        return (points, 0.0), True
    radius = float(per_corner[0])
    if any(abs(float(a) - radius) > 1e-12 for a in per_corner):
        return (corners, 0.0), False
    return ([[sx * (hx - radius), sy * (hy - radius)] for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)], radius), True


def rect2d(  # type: ignore[no-untyped-def]
    size,
    rounding: "float | Sequence[float]" = 0,
    chamfer: "float | Sequence[float]" = 0,
    anchor: "Anchor | Sequence[float]" = CENTER,
    atype: "RectAnchorType | str" = RectAnchorType.BOX,
    res: int = 10,
) -> PyShape2D:
    """Return an axis-aligned rectangle with optional corner rounding or chamfering -- a single radius.

    for all four corners, or a per-corner list in BOSL2 rect() order ([X+Y+, X-Y+, X-Y-, X+Y-],
    counterclockwise from the +x+y corner), reusing the same per-corner quadrant SDF the 3-D
    cuboid edge machinery is built on. `anchor` uses the usual direction-vector convention.

    Args:
        size: Rectangle size, a scalar or ``[width, height]``.
        rounding: Corner rounding radius: one value, or one per corner.
        chamfer: Corner chamfer size: one value, or one per corner.
        anchor: Anchor as a direction vector, e.g. ``[-1, 0]`` for the left edge.
        atype: What the anchor measures against: :attr:`~pybosl2.enums.RectAnchorType.BOX`, the
            bounding box, or :attr:`~pybosl2.enums.RectAnchorType.PERIM`, the treated outline --
            which moves the four *corner* anchors onto the middle of each corner's arc or chamfer
            and leaves the edge anchors where they were. It was refused on this backend until
            T159, for want of an outline to measure; the outline is `rect_path`'s, the same one
            the CSG constructor anchors to, so the two agree.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Raises:
        Bosl2ValueError: If *atype* is neither BOX nor PERIM, or rounding and chamfer are both set.

    """
    if str(atype) not in tuple(member.value for member in RectAnchorType):
        raise Bosl2ValueError(
            f"rect(): atype must be one of {', '.join(repr(m.value) for m in RectAnchorType)}, got {atype!r}."
        )
    sz = [float(size), float(size)] if isinstance(size, (int, float)) else [float(v) for v in size]
    hx, hy = sz[0] / 2, sz[1] / 2
    has_rounding = (rounding != 0) if isinstance(rounding, (int, float)) else any(rounding)
    has_chamfer = (chamfer != 0) if isinstance(chamfer, (int, float)) else any(chamfer)
    if has_rounding and has_chamfer:
        raise Bosl2ValueError("Cannot specify nonzero rounding and chamfer together")
    mode = EdgeMode.CHAMFER if has_chamfer else EdgeMode.ROUND
    amt = chamfer if has_chamfer else rounding
    per_corner = [float(amt)] * 4 if isinstance(amt, (int, float)) else [float(v) for v in amt]
    if not (len(per_corner) == 4):
        raise Bosl2ValueError(f"per-corner treatment needs 4 values, got {per_corner}")
    if not (max(per_corner) <= min(hx, hy) + 1e-09):
        raise Bosl2ValueError(f"corner treatment {per_corner} exceeds half the rectangle {sz}")
    # BOSL2 corner order [(+,+), (-,+), (-,-), (+,-)] -> _rect2d's [(-,-), (+,-), (-,+), (+,+)].
    amount = [per_corner[2], per_corner[3], per_corner[1], per_corner[0]]

    def sdf_fn(x, y):  # type: ignore[no-untyped-def]
        return _rect2d(x, y, hx, hy, amount, mode)

    shape = PyShape2D(sdf_fn, [-hx, -hy], [hx, hy], res)
    shape._symmetry = ((0.0, 0.0), 90.0 if abs(hx - hy) < 1e-12 else 180.0)
    shape._hull, shape._hull_tight = _rect_hull(hx, hy, per_corner, mode)
    treated = has_rounding or has_chamfer
    if treated and str(atype) == RectAnchorType.PERIM:
        shape._anchor_geom = PathAnchor2D(_rect_path(sz, rounding=rounding, chamfer=chamfer))
    else:
        shape._anchor_geom = TrapezoidAnchor2D(width1=sz[0], height=sz[1])
    return shape.reanchor(anchor)


def supershape2d(
    step: float = 0.5,
    n: int | None = None,
    m1: float = 4,
    m2: float | None = None,
    n1: float | None = None,
    n2: float | None = None,
    n3: float | None = None,
    a: float = 1,
    b: float | None = None,
    radius: float | None = None,
    diameter: float | None = None,
    res: int = 10,
) -> PyShape2D:
    """Return a superformula shape -- the outline sampled in plain Python (pysolidfive._paths, same.

    parameters and sampling as the bosl2 port's supershape()) and turned into a polygon2d().

    Args:
        step: Angular step in degrees between sampled points.
        n: Number of points to sample, instead of *step*.
        m1: Superformula rotational symmetry of the first term.
        m2: Superformula rotational symmetry of the second term; defaults to *m1*.
        n1: Superformula exponent controlling overall roundness.
        n2: Superformula exponent on the first term; defaults to *n1*.
        n3: Superformula exponent on the second term; defaults to *n1*.
        a: Superformula scale of the first term.
        b: Superformula scale of the second term; defaults to *a*.
        radius: Radius the outline is scaled to.
        diameter: Diameter, instead of *radius*.
        res: libfive meshing resolution passed to frep(). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    return polygon2d(
        Path2D(
            _supershape_path(
                step=step, n=n, m1=m1, m2=m2, n1=n1, n2=n2, n3=n3, a=a, b=b, radius=radius, diameter=diameter
            )
        ),
        res=res,
    )


def polygon2d(paths: "Path2D | Sequence[Path2D]", res: int = 10) -> PyShape2D:
    """Return an arbitrary SIMPLE polygon (or a list of disjoint ones), via the same convex-deficiency.

    decomposition polygon_prism() uses -- concave outlines welcome, holes not supported.

    Args:
        paths: one outline as a `Path2D`, or several disjoint ones (SPEC C-7a).
        res: libfive meshing resolution passed to frep(). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The polygon as a 2-D SDF shape.

    Raises:
        Bosl2ValueError: If `paths` is not a `Path2D` (or a sequence of them), or an outline has
            fewer than 3 points.

    """
    path_list = as_path_list(paths, "paths", "polygon2d")
    for p in path_list:
        if not (len(p) >= 3):
            raise Bosl2ValueError(f"polygon2d(): every path needs >= 3 points, got {len(p)}")

    def sdf_fn(x, y):  # type: ignore[no-untyped-def]
        d = None
        for p in path_list:
            dp = _polygon_sdf_xy(x, y, p)
            d = dp if d is None else lv.min(d, dp)
        return d

    xs = [p[0] for path in path_list for p in path]
    ys = [p[1] for path in path_list for p in path]
    out = PyShape2D(sdf_fn, [min(xs), min(ys)], [max(xs), max(ys)], res)
    # The outline's own points are the exact extreme set in every direction, so a turn can read a
    # tight box off them instead of transforming the corners of this one. `regular_ngon2d`,
    # `star2d`, `trapezoid2d` and `supershape2d` all build through here, which is why a star turned
    # off its symmetry step stops reporting a box 4.5 too wide (T136).
    out._hull = ([[float(p[0]), float(p[1])] for path in path_list for p in path], 0.0)
    # The same points are what the anchor is measured against, hull-wise, which is BOSL2's
    # `extent=true`. `regular_ngon2d` and `star2d` build through here and then say which of the two
    # outline anchor types they want (T159).
    out._anchor_geom = PathAnchor2D([[float(p[0]), float(p[1])] for path in path_list for p in path])
    return out


def region2d(paths: "Path2D | Sequence[Path2D]", res: int = 10) -> PyShape2D:
    """BOSL2-style REGION data as a PyShape2D: a list of simple outlines with even-odd nesting.

    semantics -- an outline inside another outline is a hole, an outline inside a hole is an
    island, and so on -- exactly what the real-BOSL2 region functions (make_region/union/
    difference/offset_stroke/...) hand back and what the native `region()` helper in
    base_bgtk.py renders via polygon(paths=...). This is the SDF equivalent for code building
    on pysolidfive: nesting depths are worked out once in Python (ray-casting a vertex of each
    outline against the others), holes subtract from their direct parents, and islands rejoin
    the union.

    Args:
        paths: The outlines making up the region, nested even-odd so inner rings are holes.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    cleaned = as_path_list(paths, "paths", "region2d")
    for p in cleaned:
        if not (len(p) >= 3):
            raise Bosl2ValueError(f"region2d(): every outline needs >= 3 points, got {len(p)}")

    def contains(poly: Sequence[Sequence[float]], pt: Sequence[float]) -> bool:
        # Standard even-odd ray cast (+x direction).
        x, y = pt
        inside = False
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            if (y1 > y) != (y2 > y):
                t = (y - y1) / (y2 - y1)
                if x < x1 + t * (x2 - x1):
                    inside = not inside
        return inside

    depths = []
    for i, p in enumerate(cleaned):
        depth = sum(1 for j, q in enumerate(cleaned) if j != i and contains(q, p[0]))  # type: ignore[misc,arg-type]
        depths.append(depth)

    def sdf_fn(x, y):  # type: ignore[no-untyped-def]
        d = None
        for i, p in enumerate(cleaned):
            if depths[i] % 2 != 0:
                continue  # holes are handled from their parents below
            dp = _polygon_sdf_xy(x, y, p)
            for j, q in enumerate(cleaned):
                if j != i and depths[j] == depths[i] + 1 and contains(p, q[0]):  # type: ignore[arg-type]
                    dp = lv.max(dp, -_polygon_sdf_xy(x, y, q))
            d = dp if d is None else lv.min(d, dp)
        return d

    xs = [p[0] for path in cleaned for p in path]
    ys = [p[1] for path in cleaned for p in path]
    return PyShape2D(sdf_fn, [min(xs), min(ys)], [max(xs), max(ys)], res)


def text2d(
    text: str,
    *,
    size: float | None = None,
    font: str = "Liberation Sans",
    halign: "HAlign | str | None" = None,
    valign: "VAlign | str | None" = None,
    spacing: float = 1.0,
    direction: str = "ltr",
    language: str = "en",
    script: str = "latin",
    em: float | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int = 10,
) -> PyShape2D:
    """Return 2-D text as a :class:`PyShape2D` SDF built from PythonSCAD glyph outlines.

    Extracts the 2-D glyph contours via PythonSCAD's native ``text()`` font engine and
    assembles outer outlines and inner glyph holes (such as the counters in ``O``, ``A``,
    ``B``) with :func:`region2d`.

    **This is the one SDF constructor that needs the CSG runtime** (SPEC B-10). A glyph is a
    curve somebody else drew, so neither backend defines it: the outlines come from PythonSCAD's
    font engine and the field is built from them. That is also why the two backends agree on text
    to the last digit rather than to a tolerance -- `text("AB")` measures 19.7222 x 10.7639 on
    both -- and why ``use_backend("sdf")`` does not free `text()` from needing `pythonscad`.

    Args:
        text: The string content.
        size: OpenSCAD's font size -- the em divided by 0.72 (default 10). Give this or *em*,
            not both.
        font: Font family name, resolved by the host's font engine. An unknown name does **not**
            raise: the engine substitutes, silently and differently per machine (SPEC B-10).
        halign: Horizontal alignment (``"left"``, ``"center"``, ``"right"``; default ``"center"``).
        valign: Vertical alignment (``"top"``, ``"center"``, ``"baseline"``, ``"bottom"``; default ``"baseline"``).
        spacing: Character spacing factor.
        direction: Text direction (``"ltr"``, ``"rtl"``, ``"ttb"``, ``"btt"``).
        language: Language code.
        script: Script code.
        em: The em square -- the font's own size, unscaled. ``em=10`` is ``size=7.2`` (BOSL2's
            ``u_mul(em, 0.72)``); giving it beside *size* raises (SPEC D-5).
        fn: Curve fragment count for glyph outlines. Omitted, the ambient ``use_defaults(fn=...)`` value applies.
        fa: Minimum fragment angle for glyph outlines. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Minimum fragment size for glyph outlines. Omitted, the ambient ``use_defaults(fs=...)`` value applies.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D SDF shape representing the text outlines.

    """
    from pybosl2._native import native

    h = halign if halign is not None else "center"
    v = valign if valign is not None else "baseline"
    try:
        raw = native("text")(
            text,
            size=_text_size(size, em),
            font=font,
            halign=h,
            valign=v,
            spacing=spacing,
            direction=direction,
            language=language,
            script=script,
            fn=fn,
            fa=fa,
            fs=fs,
        )
    except BackendRuntimeMissingError as missing:
        # `native()` raises for the backend it belongs to, which is the wrong backend here and
        # offers the wrong remedy: a caller inside `use_backend("sdf")` was told to "build on the
        # other backend", which is both what they had already left and no help if they went back
        # -- the CSG side reads its glyphs from the same engine (SPEC B-10, E-2, E-4).
        raise BackendRuntimeMissingError(
            "pythonscad",
            "sdf",
            "the PythonSCAD app, or `pip install pythonscad`",
            needed_for="for the glyph outlines text() is built from",
            shared=True,
        ) from missing
    contours = raw.mesh()
    paths: list[Path2D] = []
    for ring in contours:
        pts = [[float(p[0]), float(p[1])] for p in ring]
        if len(pts) >= 2 and pts[0] == pts[-1]:
            pts = pts[:-1]
        if len(pts) >= 3:
            paths.append(Path2D(pts))
    if not paths:
        return PyShape2D(lambda x, _y: x * 0.0 + 1.0, [0.0, 0.0], [0.0, 0.0], res)
    return region2d(paths, res=res)


def letter_advances(text: str, *, font: str = "Liberation Sans", size: float = 10) -> list[float]:
    """Return how far the pen moves after each character of *text*: the font's advance widths.

    The second question a font engine answers about a glyph, and the other half of B-10's one door
    (SPEC B-10). :func:`text2d` asks for the outline; this asks for the width, and both go to the
    same engine with the same error when it is missing. It is here, beside `text2d`, rather than
    wherever it happened to be needed, because the exception B-10 states is only worth stating if
    the SDF backend's reaches into the CSG runtime stay in one place and stay declared
    (`tests/test_fonts_come_from_the_host.py::REACHES_THE_CSG_RUNTIME`).

    **Not the glyph's ink width**, which is what the outline `text2d` returns would give and is a
    different number: ``"I"`` at size 8 advances 2.900 and inks 1.233, and a space advances 3.700
    and inks nothing at all. Laying text out by ink would overlap every letter after a narrow one
    and stack every space on its neighbours, which is why this needs the engine rather than the
    contours already in hand.

    Args:
        text: The string to measure, character by character.
        font: Font family name, resolved by the host's font engine. An unknown name does **not**
            raise: the engine substitutes, silently and differently per machine (SPEC B-10).
        size: Font size, in the units the widths come back in.

    Returns:
        One advance width per character of *text*.

    Raises:
        BackendRuntimeMissingError: If `pythonscad` is not importable. Switching backends does not
            help -- the CSG side reads the same engine (SPEC E-2, E-4).

    Examples:
        .. pythonscad-example::

            from pybosl2 import use_backend
            from pybosl2.sdf.shapes2d import letter_advances, text2d

            with use_backend("sdf"):
                widths = letter_advances("AB", size=10)
                text2d("AB", size=10).linear_extrude(height=sum(widths) / 10).show()

    """
    from pybosl2._native import native

    metrics = native("textmetrics")
    try:
        # `native()` itself never raises -- the handle is lazy and the import happens on the first
        # call -- so the try has to be around the calls, not around the lookup.
        advances = [metrics(char, font=font, size=size)["advance"] for char in text]
    except BackendRuntimeMissingError as missing:
        # The same re-raise `text2d` does, and for the same reason: the handle raises on behalf of
        # the backend it belongs to, which would tell a caller inside `use_backend("sdf")` to go
        # back to the backend they just left (SPEC B-10, E-2, E-4).
        raise BackendRuntimeMissingError(
            "pythonscad",
            "sdf",
            "the PythonSCAD app, or `pip install pythonscad`",
            needed_for="for the letter widths text along a path is laid out by",
            shared=True,
        ) from missing
    return [float(cast("Sequence[float]", advance)[0]) for advance in advances]


def stroke2d(
    path: "Path2D",
    width: float = 1,
    closed: bool = False,
    res: int = 10,
) -> PyShape2D:
    """Return a path drawn with round caps and joins (BOSL2 stroke()'s default look) -- exactly, as.

    the min over the segments' capsule SDFs (distance-to-segment minus width/2).

    Args:
        path: The path to draw.
        width: Width of the drawn line.
        closed: Join the last point back to the first before drawing.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    path = cast("Path2D", require_path(path, "path", "stroke2d", Path2D))
    pts = as_points(path)
    if not (len(pts) >= 2):
        raise Bosl2ValueError("stroke2d() needs at least 2 points")
    segs = pts if closed else pts[:-1]

    def sdf_fn(x, y):  # type: ignore[no-untyped-def]
        diameter2 = None
        n = len(pts)
        for i in range(len(segs)):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            ex, ey = bx - ax, by - ay
            elen2 = ex * ex + ey * ey
            if elen2 < 1e-18:
                continue
            px, py = x - ax, y - ay
            t = lv.max(0, lv.min(1, (px * ex + py * ey) / elen2))
            dx, dy = px - t * ex, py - t * ey
            seg_d2 = dx * dx + dy * dy
            diameter2 = seg_d2 if diameter2 is None else lv.min(diameter2, seg_d2)
        return lv.sqrt(diameter2) - width / 2

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    g = width / 2
    return PyShape2D(sdf_fn, [min(xs) - g, min(ys) - g], [max(xs) + g, max(ys) + g], res)


def _claim_discs(shape: Any) -> "list[tuple[float, float, float]] | None":
    """The shape's extreme set as discs, or None when it has none this is allowed to use.

    A disc-level claim is preferred: the hull of unequal discs is extreme in several radii at once
    and records them, so a hull can be hulled again. Otherwise a *tight* `Hull2D` is read as its
    points at its single radius. A **loose** claim is no more usable than none at all -- `bounds`
    only needs something containing the shape, and a hull built from that adds material at the
    boundary the claim does not touch (T139).

    Args:
        shape: the operand.

    """
    discs = getattr(shape, "_hull_discs", None)
    if discs is not None:
        return [(float(c[0]), float(c[1]), float(c[2])) for c in discs]
    claim = getattr(shape, "_hull", None)
    if claim is None or not getattr(shape, "_hull_tight", True):
        return None
    points, radius = claim
    return [(float(p[0]), float(p[1]), float(radius)) for p in points]


def _hull_from_claims(discs: "Sequence[tuple[float, float, float]]", res: int) -> PyShape2D:
    """The 2-D convex hull of shapes described by their extreme-point claims.

    Each claim is `(points, radius)`: the shape lies inside the convex hull of its points grown by
    a ball of that radius. Read every claim point as a disc of its claim's radius and the union's
    hull is the hull of those discs, which splits in two:

    * **Every radius the same** -- including the all-polygon case, where they are all zero. Then
      `hull(P + ball(r))` *is* `hull(P) + ball(r)`, so :func:`hull2d_discs` gives it exactly and
      the corners come out as genuine arcs rather than facets.
    * **Radii differ** -- there is no single growth, so the boundary is tangent *segments* joined
      by arcs of differing radii. T139 faceted that over a fixed number of support directions;
      :func:`_hull_of_unequal_discs` builds it exactly (T140), so neither branch approximates and
      there is no facet count to choose.

    Args:
        discs: every operand's extreme points, each read as a disc of its claim's radius.
        res: the SDF sampling resolution for the shape this returns.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The hull, as a 2-D SDF shape, carrying *these* discs as its own extreme set so that a hull
        can be hulled again without widening.

    """
    if len({round(d[2], 12) for d in discs}) == 1:
        out = hull2d_discs(list(discs), res=res)
    else:
        out = _hull_of_unequal_discs(discs, res=res)
    out._hull_discs = [(float(d[0]), float(d[1]), float(d[2])) for d in discs]
    return out


def _hull_of_unequal_discs(discs: "Sequence[Sequence[float]]", res: int) -> PyShape2D:
    """The exact convex hull of discs whose radii differ, as a 2-D SDF shape.

    `hull2d_discs` offsets the centres' polygon, which is only the hull when every radius is the
    same. With unequal radii the boundary is the discs' common outer tangent *segments* joined by
    arcs of differing radii, and the signed distance is a `max` over those features -- see
    :func:`~pybosl2.sdf.paths.disc_hull_sdf_xy`. Exact, so nothing here takes a facet count.

    Args:
        discs: the discs, each ``(x, y, radius)``.
        res: the SDF sampling resolution for the shape this returns.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The hull, as a 2-D SDF shape.

    """
    kept = _drop_contained_discs(discs)
    if len(kept) == 1:
        cx, cy, radius = kept[0]
        return circle2d(radius=radius, res=res).translate([cx, cy])
    lines, arcs = _disc_hull_features(kept)
    if not lines:  # pragma: no cover - defensive: two distinct discs always share a tangent once
        # containment is removed, and a single disc returned above.
        raise Bosl2ValueError("hull(): the shapes have no common supporting line")
    low = [min(c[i] - c[2] for c in kept) for i in (0, 1)]
    high = [max(c[i] + c[2] for c in kept) for i in (0, 1)]
    return PyShape2D(lambda x, y: _disc_hull_sdf_xy(x, y, kept, lines, arcs), low, high, res)


def hull2d_discs(discs: list, res: int = 10) -> PyShape2D:  # type: ignore[type-arg]
    """Return the convex hull of a set of discs [(x, y, r), ...] -- the SDF equivalent of the.

    hull(circle().translate(), circle().translate(), ...) idiom all over shapes.py. EXACT for
    equal radii (the true distance to the centers' convex hull, minus r -- computed with the
    branchless exact-convex form, so the rounded corners are genuine arcs, not the sharp
    corners a plain half-plane max would give); for mixed radii it conservatively uses the
    largest radius for the hull body unioned with each disc exactly, which matches the visual
    silhouette whenever the smaller discs sit inside the hull of the larger ones.

    Args:
        discs: The discs to hull, each ``(x, y, radius)``.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    ds = [(float(c[0]), float(c[1]), float(c[2])) for c in discs]
    if not (ds):
        raise Bosl2ValueError("hull2d_discs() needs at least one disc")
    if len(ds) == 1:
        cx, cy, r = ds[0]
        return circle2d(radius=r, res=res).translate([cx, cy])

    centers = [[c[0], c[1]] for c in ds]
    rmax = max(c[2] for c in ds)

    def sdf_fn(x, y):  # type: ignore[no-untyped-def]
        if len(centers) == 2 or _collinear(centers):
            # Degenerate hull: distance to the segment chain between extreme centers.
            diameter2 = None
            for i in range(len(centers) - 1):
                ax, ay = centers[i]
                bx, by = centers[i + 1]
                ex, ey = bx - ax, by - ay
                elen2 = ex * ex + ey * ey
                if elen2 < 1e-18:
                    continue
                px, py = x - ax, y - ay
                t = lv.max(0, lv.min(1, (px * ex + py * ey) / elen2))
                dx, dy = px - t * ex, py - t * ey
                sd2 = dx * dx + dy * dy
                diameter2 = sd2 if diameter2 is None else lv.min(diameter2, sd2)
            body = lv.sqrt(diameter2) - rmax
        else:
            hull_pts = _hull2d_points(centers)
            halfmax = _halfplane_max_sdf(x, y, hull_pts)
            true_out = lv.sqrt(_polygon_dist2_xy(x, y, hull_pts))
            exact = lv.max(halfmax, true_out + _PENALTY * lv.min(halfmax, 0))
            body = exact - rmax
        out = body
        for cx, cy, r in ds:
            if r < rmax - 1e-12:
                out = lv.min(out, _lv_hypot(x - cx, y - cy) - r)
        return out

    xs = [c[0] - c[2] for c in ds] + [c[0] + c[2] for c in ds]
    ys = [c[1] - c[2] for c in ds] + [c[1] + c[2] for c in ds]
    return PyShape2D(sdf_fn, [min(xs), min(ys)], [max(xs), max(ys)], res)


# ---------------------------------------------------------------------------
#  additional 2-D shapes
# ---------------------------------------------------------------------------


def square2d(
    size: float | Sequence[float] = 10,
    anchor: "Anchor | Sequence[float]" = CENTER,
    rounding: "float | Sequence[float]" = 0,
    chamfer: "float | Sequence[float]" = 0,
    res: int = 10,
) -> PyShape2D:
    """Return a square of the given *size* (scalar or ``[w, h]``). Delegates to rect2d().

    The corner treatments are `rect2d`'s, forwarded: a square is a rectangle, and
    :func:`pybosl2.shapes2d.square.square` has taken ``rounding``/``chamfer`` on the CSG side all
    along. This signature did not declare them, so `pybosl2.flat.square` had nothing to forward
    them to and dropped them -- ``flat.square(size=20, rounding=4)`` built a field identical to
    the untreated square at every sampled point while the CSG backend cut the corner back to
    (10, -6). That is the one defect B-9 does not allow: not a refusal naming the option, a
    silently different answer (T158).

    Args:
        size: Square size, a scalar or ``[width, height]``.
        anchor: Anchor as a direction vector, e.g. ``[-1, 0]`` for the left edge.
        rounding: Corner rounding radius: one value, or one per corner.
        chamfer: Corner chamfer size: one value, or one per corner.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
    """
    sz = [float(size), float(size)] if isinstance(size, (int, float)) else list(size)
    return rect2d(sz, rounding=rounding, chamfer=chamfer, anchor=anchor, res=res)


def ellipse2d(
    radius: float | Sequence[float] | None = None,
    diameter: float | Sequence[float] | None = None,
    res: int = 10,
) -> PyShape2D:
    """Return an ellipse with semi-axes *radius* (``[rx, ry]``) or full diameters *diameter* (``[dx, dy]``).

    Built by non-uniformly scaling a unit circle SDF, which gives an exact algebraic distance
    whose zero-isosurface is the desired ellipse.

    Args:
        radius: Semi-axes as ``[rx, ry]``, or one value for a circle.
        diameter: Full diameters as ``[dx, dy]``, instead of *radius*.
        res: Sampling resolution for the SDF backend. Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    if radius is not None:
        rx, ry = (
            (float(radius), float(radius)) if isinstance(radius, (int, float)) else (float(radius[0]), float(radius[1]))
        )
    elif diameter is not None:
        dx, dy = (
            (float(diameter), float(diameter))
            if isinstance(diameter, (int, float))
            else (float(diameter[0]), float(diameter[1]))
        )
        rx, ry = dx / 2, dy / 2
    else:
        rx = ry = 1.0

    def sdf_fn(x, y):  # type: ignore[no-untyped-def]
        return _lv_hypot(x / max(rx, 1e-9), y / max(ry, 1e-9)) - 1.0

    out = PyShape2D(sdf_fn, [-rx, -ry], [rx, ry], res)
    out._anchor_geom = EllipseAnchor2D(rx, ry)
    out._symmetry = ((0.0, 0.0), 0.0 if abs(rx - ry) < 1e-12 else 180.0)
    return out


def _ngon_anchor_geom(
    ring: "Sequence[Sequence[float]]",
    num_sides: int,
    rad: float,
    *,
    rounding: float,
    chamfer: float,
    realign: bool,
    align_tip: "Sequence[float] | None",
    align_side: "Sequence[float] | None",
) -> PathAnchor2D:
    """Return what `anchor=` is measured against on a regular polygon.

    `reorient(..., path=path, extent=false)`: BOSL2 anchors a regular polygon by casting a ray from
    the centre, against the **treated** outline, and gives it no anchor type to choose. A rounding
    insets the tip, so the untreated vertex ring is a different answer -- 0.309mm on a hexagon of
    radius 10 rounded by 2 -- which is why a rounded one builds the same path the CSG constructor
    draws rather than reusing the ring that is already to hand (T159). A chamfer is baked into the
    ring itself, so there the ring *is* the outline.

    Args:
        ring: the vertex ring the field was built from, chamfered and turned.
        num_sides: how many sides.
        rad: the circumradius.
        rounding: the corner rounding, or 0.
        chamfer: the corner chamfer, or 0.
        realign: whether a face centre faces +X.
        align_tip: the direction vertex 0 was turned to, or None.
        align_side: the direction side 0's normal was turned to, or None.

    Returns:
        The ray anchor geometry over the treated outline.

    """
    if not rounding:
        return PathAnchor2D(ring, extent=False)
    outline = _regular_ngon_path(
        num_sides,
        rad,
        rounding=rounding,
        chamfer=chamfer,
        realign=realign,
        align_tip=align_tip,
        align_side=align_side,
    )
    return PathAnchor2D(outline, extent=False)


def _ngon_radius(
    num_sides: int,
    *,
    radius: float | None,
    diameter: float | None,
    outer_radius: float | None,
    outer_diameter: float | None,
    inner_radius: float | None,
    inner_diameter: float | None,
    side: float | None,
) -> float:
    """Return a regular polygon's circumradius from whichever of BOSL2's seven spellings was given.

    The apothem and the side length are converted to a circumradius first, as BOSL2 does, so the
    precedence below is a plain `_radius` call: inner, then outer, then plain, then side.

    Args:
        num_sides: how many sides, which is what relates an apothem or a side to the circumradius.
        radius: the circumradius.
        diameter: twice the circumradius.
        outer_radius: the circumradius (BOSL2 ``or``).
        outer_diameter: twice it (BOSL2 ``od``).
        inner_radius: the apothem, to the middle of a face.
        inner_diameter: twice the apothem.
        side: the length of one side.

    Returns:
        The circumradius.

    Raises:
        Bosl2ValueError: if none of them resolves, which cannot happen while `side` falls back to 1.

    """
    scale = 1 / math.cos(math.radians(180.0 / num_sides))
    from_side = side / 2 / math.sin(math.radians(180.0 / num_sides)) if side is not None else None
    rad = _radius(
        radius1=inner_radius * scale if inner_radius is not None else None,
        diameter1=inner_diameter * scale if inner_diameter is not None else None,
        radius2=outer_radius,
        diameter2=outer_diameter,
        radius=radius,
        diameter=diameter,
        dflt=from_side if from_side is not None else 1,
    )
    if rad is None:  # pragma: no cover
        # defensive: _radius() falls back to dflt (the side-derived radius, or 1), so it returns
        # None only when dflt is None too -- which cannot happen here.
        raise Bosl2ValueError(
            "regular_ngon2d(): need one of radius, diameter, outer_radius, outer_diameter, inner_radius, inner_diameter, or side."  # noqa: E501
        )
    return float(rad)


def regular_ngon2d(
    num_sides: int = 6,
    radius: float | None = None,
    diameter: float | None = None,
    outer_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_radius: float | None = None,
    inner_diameter: float | None = None,
    side: float | None = None,
    realign: bool = False,
    rounding: "float | Sequence[float]" = 0,
    chamfer: "float | Sequence[float]" = 0,
    align_tip: "Sequence[float] | None" = None,
    align_side: "Sequence[float] | None" = None,
    res: int = 10,
) -> PyShape2D:
    """Return a regular num_sides-gon (triangle, square, pentagon, hexagon, ...) as a signed-distance field.

    Size is controlled by one of the radius/diameter/side parameters:
    ``inner_radius``/``inner_diameter`` > ``outer_radius``/``outer_diameter`` > ``radius``/``diameter`` > ``side``.

    Args:
        num_sides:       number of sides (default 6)
        radius:     radius/diameter to the vertices
        diameter:     radius/diameter to the vertices
        outer_radius: outer radius/diameter (BOSL2 ``or``)
        outer_diameter: outer radius/diameter (BOSL2 ``or``)
        inner_radius:   inner radius/diameter (apothem to face centres)
        inner_diameter:   inner radius/diameter (apothem to face centres)
        side:    length of each side
        realign: rotate so a face centre faces +X (default: vertex at +X)
        rounding: uniform corner rounding radius (default none), exact via the inward offset
            dilated back out. A per-corner list or a negative value is refused by name.
        chamfer: uniform corner chamfer (default none). BOSL2 cuts an n-gon's corner
            **perpendicular to its vertex axis**, which is not the tangent chord the other
            outlines use, so this builds its own -- the difference is 0.40mm on a hexagon and
            2.0mm on a triangle (T157).
        align_tip: turn the polygon so vertex 0 points this way (before any spin).
        align_side: turn the polygon so side 0's normal points this way (before any spin).
        res: meshing resolution (default 10). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    import math as _m

    rad = _ngon_radius(
        num_sides,
        radius=radius,
        diameter=diameter,
        outer_radius=outer_radius,
        outer_diameter=outer_diameter,
        inner_radius=inner_radius,
        inner_diameter=inner_diameter,
        side=side,
    )
    pts = [[_m.cos(2 * _m.pi * i / num_sides) * rad, _m.sin(2 * _m.pi * i / num_sides) * rad] for i in range(num_sides)]
    round_by = _uniform_treatment(rounding, "rounding", "regular_ngon")
    chamfer_by = _uniform_treatment(chamfer, "chamfer", "regular_ngon")
    if round_by and chamfer_by:
        # `_treated_convex2d` makes this call for the outlines it treats itself, and cannot make it
        # here: an n-gon's chamfer is baked into the points before it is reached, so it would see
        # a rounding alone and build one.
        raise Bosl2ValueError("regular_ngon2d(): cannot set both rounding and chamfer at the same time.")
    if chamfer_by:
        pts = _ngon_chamfer_points(num_sides, rad, chamfer_by)
    turn = _ngon_turn(num_sides, realign=realign, align_tip=align_tip, align_side=align_side)
    if turn:
        cosine, sine = _m.cos(_m.radians(turn)), _m.sin(_m.radians(turn))
        pts = [[p[0] * cosine - p[1] * sine, p[0] * sine + p[1] * cosine] for p in pts]

    out = _treated_convex2d(pts, rounding=round_by, chamfer=0.0, res=res, function="regular_ngon2d")
    out._anchor_geom = _ngon_anchor_geom(
        pts,
        num_sides,
        rad,
        rounding=round_by,
        chamfer=chamfer_by,
        realign=realign,
        align_tip=align_tip,
        align_side=align_side,
    )
    # The turn is a whole number of steps only when nothing turned it off-step, so the symmetry
    # claim travels with the shape only then: `align_tip=[1, 1]` on a hexagon is not symmetric
    # about the x axis any more, and a box read off the old claim came out 4.5 too wide (T136).
    if not turn % (360.0 / num_sides):
        out._symmetry = ((0.0, 0.0), 360.0 / num_sides)
    return out


def _ngon_turn(
    num_sides: int,
    *,
    realign: bool,
    align_tip: "Sequence[float] | None",
    align_side: "Sequence[float] | None",
) -> float:
    """Return the degrees a regular n-gon turns before its anchor, BOSL2's order exactly.

    `align_tip` wins over `align_side` where both are given -- the CSG path builder's `elif`, kept
    here rather than reasoned about, because a difference would be a silent cross-backend one.

    Args:
        num_sides: the number of sides, which sets the half-step.
        realign: turn back half a step.
        align_tip: point vertex 0 this way, or None.
        align_side: point side 0's normal this way, or None.

    Returns:
        The turn in degrees.

    """
    turn = 0.0
    if align_tip is not None:
        turn += math.degrees(math.atan2(float(align_tip[1]), float(align_tip[0])))
    elif align_side is not None:
        turn += math.degrees(math.atan2(float(align_side[1]), float(align_side[0]))) + 180.0 / num_sides
    if realign:
        turn -= 180.0 / num_sides
    return turn


def _ngon_chamfer_points(num_sides: int, radius: float, chamfer: float) -> list[list[float]]:
    """Return a chamfered regular n-gon's 2n corners -- cut perpendicular to each vertex axis.

    BOSL2 insets the vertex by `chamfer/sin(half_angle)` along its own axis and then steps
    `chamfer*cos(180/n)/sin(180/n)` either side of it, perpendicular to that axis. Since
    `half_angle = 90 - 180/n`, the inset is `chamfer/cos(180/n)`.

    Args:
        num_sides: the number of sides.
        radius: the circumradius of the untreated polygon.
        chamfer: the chamfer size.

    Returns:
        The chamfered outline, 2 points per original corner.

    Raises:
        Bosl2ValueError: if the chamfer is too large for the polygon, as BOSL2's own does.

    """
    step = math.radians(180.0 / num_sides)
    inset = chamfer / math.cos(step)
    reach = chamfer * math.cos(step) / math.sin(step)
    # The cut has to stay inside its own half-step, or neighbouring chamfer faces cross and the
    # outline is self-intersecting: `atan(reach / (radius - inset)) <= 180/num_sides`, which
    # rearranges to this. BOSL2 guards `inset >= radius` instead, which for a 12-gon of radius 10
    # allows 9.66 where the outline breaks above 0.668 -- a factor of 14 (T157, fixed on both
    # backends).
    limit = radius / (1 / math.tan(step) ** 2 + 1 / math.cos(step))
    if chamfer > limit:
        raise Bosl2ValueError(
            f"chamfer value {chamfer} is too large for a {num_sides}-gon of radius {radius}: "
            f"above {limit:.6g} the chamfer faces of neighbouring corners cross each other. "
            f"Use a smaller chamfer, or more sides."
        )
    out: list[list[float]] = []
    for index in range(num_sides):
        axis = 2 * math.pi * index / num_sides
        centre = ((radius - inset) * math.cos(axis), (radius - inset) * math.sin(axis))
        across = (-math.sin(axis) * reach, math.cos(axis) * reach)
        out.append([centre[0] - across[0], centre[1] - across[1]])
        out.append([centre[0] + across[0], centre[1] + across[1]])
    return out


def star2d(
    num_sides: int = 5,
    radius: float | None = None,
    inner_radius: float | None = None,
    diameter: float | None = None,
    outer_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_diameter: float | None = None,
    step: int | None = None,
    realign: bool = False,
    align_tip: "Sequence[float] | None" = None,
    align_pit: "Sequence[float] | None" = None,
    atype: "str | AnchorType" = AnchorType.HULL,
    res: int = 10,
) -> PyShape2D:
    """Return a num_sides-pointed star polygon as a signed-distance field.

    Args:
        num_sides:       number of stellate tips (default 5)
        radius: radius to the tips
        outer_radius: radius to the tips (BOSL2 ``or``)
        inner_radius:      radius to the inner corners
        diameter:    diameter to the tips
        outer_diameter:    diameter to the tips
        inner_diameter:      diameter to the inner corners
        step:    compute inner radius by drawing a line ``step`` tips around
        realign: put edge midpoint on +X instead of tip (default False)
        align_tip: turn the star so tip 0 points this way (before any spin).
        align_pit: turn the star so inner corner 0 points this way (before any spin).
        atype: what ``anchor=`` measures against -- :attr:`~pybosl2._helpers.AnchorType.HULL`, the
            star's convex hull, which is BOSL2's default and puts a side anchor out in the air
            between two tips, or :attr:`~pybosl2._helpers.AnchorType.INTERSECT`, the outline
            itself, which brings the notch to the origin instead. The choice could not be offered
            until the two backends anchored a star the same way (T159, SPEC PAR-4).
        res: meshing resolution (default 10). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    import math as _m

    rad = _radius(radius1=outer_radius, diameter1=outer_diameter, radius=radius, diameter=diameter, dflt=1)
    if step is not None:
        stepr = rad * _m.cos(_m.radians(180 * step / num_sides)) / _m.cos(_m.radians(180 * (step - 1) / num_sides))
    else:
        stepr = rad
    inner_r = _radius(radius=inner_radius, diameter=inner_diameter, dflt=stepr)

    pts = []
    for i in range(2 * num_sides, 0, -1):
        a = _m.radians(180.0 * i / num_sides)
        rr = inner_r if i % 2 else rad
        pts.append([rr * _m.cos(a), rr * _m.sin(a)])
    # A pit is half a step round from a tip, which is what `align_side` is to `align_tip` on an
    # n-gon -- so the turn is the same function, and `realign` is the same half-step back.
    turn = _ngon_turn(num_sides, realign=realign, align_tip=align_tip, align_side=align_pit)
    if turn:
        cosine, sine = _m.cos(_m.radians(turn)), _m.sin(_m.radians(turn))
        pts = [[p[0] * cosine - p[1] * sine, p[0] * sine + p[1] * cosine] for p in pts]

    out = polygon2d(Path2D(pts), res=res)
    out._anchor_geom = _path_anchor_2d(pts, atype)
    if not turn % (360.0 / num_sides):
        out._symmetry = ((0.0, 0.0), 360.0 / num_sides)
    return out


def _uniform_treatment(
    amount: "float | Sequence[float]",
    name: str,
    function: str,
) -> float:
    """Return a corner treatment as one non-negative number, or refuse it by name (SPEC B-9).

    Two of BOSL2's spellings are outside what the convex constructions below can do, and both are
    refused here rather than approximated:

    * **a per-corner list.** Rounding a convex outline is the Minkowski sum of its inward offset
      and a disc -- one disc, so one radius. Four different radii are four different offsets, and
      their union is not the sum of any single pair.
    * **a negative value**, which BOSL2 draws as a concave fillet *outside* the corner. That is a
      subtraction, not a sum, and `flip=` only chooses which way it faces.

    Args:
        amount: what the caller asked for.
        name: the parameter's name, for the message.
        function: the constructor's name, for the message.

    Returns:
        The treatment as a float, 0 when there is none.

    Raises:
        UnsupportedByBackendError: for a per-corner list or a negative value.

    """
    # narrowed the positive way round: `Sequence[float]` is not narrowed by ruling out list and
    # tuple, since a Sequence need be neither, and mypy --strict says so.
    if not isinstance(amount, (int, float)):
        if not any(amount):
            return 0.0
        raise UnsupportedByBackendError(
            f"{function}({name}=[...])",
            "sdf",
            hint=(
                "a per-corner treatment is not one Minkowski sum, which is what makes the uniform "
                "case exact here. Give one number for all four corners, or build it on the csg "
                "backend."
            ),
        )
    if amount < 0:
        raise UnsupportedByBackendError(
            f"{function}({name}=) with a negative value",
            "sdf",
            hint=(
                "a negative treatment is a concave fillet outside the corner -- a subtraction "
                "rather than the dilation this builds. Build it on the csg backend."
            ),
        )
    return float(amount)


def _treated_convex2d(
    pts: "Sequence[Sequence[float]]",
    *,
    rounding: float,
    chamfer: float,
    res: int,
    function: str,
) -> PyShape2D:
    """Return a convex outline's field with one uniform corner treatment, exactly.

    Rounding is the outline's inward offset dilated back out (`_dilated_polygon_sdf`); a chamfer is
    the same corner circles' chords, which is still a convex polygon and needs nothing new. Both
    are exact against BOSL2's own outline -- 3.1e-15 and 1.6e-15 on the trapezoid (T157).

    Args:
        pts: the untreated convex outline.
        rounding: uniform corner radius, or 0.
        chamfer: uniform corner chamfer, or 0.
        res: meshing resolution.
        function: the calling constructor's name, for the messages.

    Returns:
        The treated outline as a 2-D field shape.

    Raises:
        Bosl2ValueError: if both treatments are asked for at once, which no corner can be.

    """
    if rounding and chamfer:
        raise Bosl2ValueError(f"{function}(): cannot set both rounding and chamfer at the same time.")
    if chamfer:
        return polygon2d(Path2D([list(p) for p in _corner_cut_points(pts, chamfer)]), res=res)
    if not rounding:
        return polygon2d(Path2D([list(p) for p in pts]), res=res)
    centres = _corner_circle_centres(pts, rounding)

    def sdf_fn(x, y):  # type: ignore[no-untyped-def]
        return _dilated_polygon_sdf(x, y, centres, rounding)

    # The box is the *offset* outline's, grown by the radius -- not the untreated outline's, which
    # is what a rounded corner gives back. A rounded hexagon of radius 20 reaches 19.54, and
    # reporting 20 made the bound disagree with the solid by the rounding's own sagitta (SPEC S-2b).
    xs = [float(c[0]) for c in centres]
    ys = [float(c[1]) for c in centres]
    out = PyShape2D(
        sdf_fn,
        [min(xs) - rounding, min(ys) - rounding],
        [max(xs) + rounding, max(ys) + rounding],
        res,
    )
    # The dilation's exact extreme set is the offset outline's corners plus the radius, which is
    # what `_hull` means -- the same claim `offset()` makes when it grows a shape (T139).
    out._hull = ([[float(c[0]), float(c[1])] for c in centres], rounding)
    return out


def trapezoid2d(
    height: float | None = None,
    width1: float | None = None,
    width2: float | None = None,
    angle: float | None = None,
    shift: float = 0,
    chamfer: "float | Sequence[float]" = 0,
    rounding: "float | Sequence[float]" = 0,
    flip: bool = False,
    res: int = 10,
) -> PyShape2D:
    """Return a trapezoid with parallel front and back sides, as a signed-distance field.

    Args:
        height:    Y-axis height
        width1:   X-axis width of the front end
        width2:   X-axis width of the back end
        angle:  if given in place of height/width1/width2, the missing value is derived
        shift: X-axis shift of the back (default 0)
        rounding: uniform corner rounding radius (default none). A per-corner list or a negative
            value is refused by name -- see :func:`_uniform_treatment`.
        chamfer: uniform corner chamfer (default none), with the same restriction.
        flip: point negative roundings/chamfers forward/back instead of left/right. Accepted, and
            inert here: it only chooses which way a *negative* treatment faces, and those are
            refused, so there is nothing for it to turn (SPEC B-9).
        res: meshing resolution (default 10). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    import math as _m

    defined = sum(x is not None for x in (height, width1, width2, angle))
    if defined != 3:
        raise Bosl2ValueError(
            f"trapezoid2d(): give exactly three of height=, width1=, width2= and angle= (got {defined})."
        )

    if height is None:
        height = abs(width2 - width1) / 2 / _m.tan(_m.radians(abs(angle)))  # type: ignore[operator,arg-type]
    if width1 is None:
        width1 = width2 + 2 * (height * _m.tan(_m.radians(angle)) + shift)  # type: ignore[operator,arg-type]
    if width2 is None:
        width2 = width1 - 2 * (height * _m.tan(_m.radians(angle)) + shift)  # type: ignore[operator,arg-type]
    if not (width1 >= 0):
        raise Bosl2ValueError("Degenerate trapezoid geometry.")
    if not (width2 >= 0):
        raise Bosl2ValueError("Degenerate trapezoid geometry.")
    if not (height > 0):
        raise Bosl2ValueError("Degenerate trapezoid geometry.")

    pts = [
        [width2 / 2 + shift, height / 2],
        [-width2 / 2 + shift, height / 2],
        [-width1 / 2, -height / 2],
        [width1 / 2, -height / 2],
    ]
    _ = flip  # see the docstring: nothing to turn while negative treatments are refused
    out = _treated_convex2d(
        pts,
        rounding=_uniform_treatment(rounding, "rounding", "trapezoid"),
        chamfer=_uniform_treatment(chamfer, "chamfer", "trapezoid"),
        res=res,
        function="trapezoid2d",
    )
    # `reorient(..., size=[w1, h], size2=w2, shift=shift)`: the X anchor is interpolated at the
    # anchor's own height, so RIGHT is the middle of the slanted side and not a box corner (T159).
    out._anchor_geom = TrapezoidAnchor2D(width1=width1, height=height, width2=width2, shift=shift)
    return out


_KEYHOLE_EPS = 1e-9


def _sampled_arc(
    centre: tuple[float, float],
    radius: float,
    start_deg: float,
    sweep_deg: float,
    per_deg: float,
) -> list[list[float]]:
    """Sample an arc of *sweep_deg* (signed: negative sweeps clockwise) at roughly *per_deg* density."""
    n = max(3, int(abs(sweep_deg) * per_deg))
    out = []
    for i in range(n):
        a = math.radians(start_deg + sweep_deg * i / (n - 1))
        out.append([centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)])
    return out


def _dedupe_ring(pts: list[list[float]]) -> list[list[float]]:
    """Drop consecutive duplicate points (and a repeated closing point) from a sampled ring."""
    out: list[list[float]] = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > _KEYHOLE_EPS or abs(p[1] - out[-1][1]) > _KEYHOLE_EPS:
            out.append(p)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < _KEYHOLE_EPS and abs(out[0][1] - out[-1][1]) < _KEYHOLE_EPS:
        out.pop()
    return out


def keyhole_outline(
    length: float = 15,
    radius1: float = 5,
    radius2: float = 10,
    shoulder_radius: float = 0,
    diameter1: float | None = None,
    diameter2: float | None = None,
    res: int = 10,
) -> list[list[float]]:
    """Return the classic keyhole outline as a counter-clockwise list of ``[x, y]`` points.

    The shape BOSL2's ``keyhole()`` builds: circle *radius1* at the origin, circle *radius2* at
    ``[0, -length]``, joined by a parallel-sided neck that runs tangent to the SMALLER of the two.
    Where the neck's walls meet the larger circle they cross at a genuine corner, and
    *shoulder_radius* rounds that corner off with a concave fillet -- so unlike the arcs and walls,
    the fillet ADDS material, filling the inside corner rather than cutting it away.

    The fillet centre sits ``shoulder_radius`` off the wall and ``radius + shoulder_radius`` from
    the large circle's centre, which is what makes it tangent to both; that construction also fixes
    how far down the neck the shoulder lands, hence the ``dy`` below.

    Args:
        length:     distance between the two circle centres (default 15)
        radius1:    radius of the circle at the origin (default 5)
        radius2:    radius of the circle at ``[0, -length]`` (default 10)
        shoulder_radius: concave fillet radius at the two shoulders; 0 leaves them sharp
        diameter1:  diameter form of *radius1*
        diameter2:  diameter form of *radius2*
        res: point density (default 10). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The outline points, counter-clockwise, without a repeated closing point.

    """
    r1v = _pick_radius(radius=radius1, diameter=diameter1, dflt=5)
    r2v = _pick_radius(radius=radius2, diameter=diameter2, dflt=10)
    sh = float(shoulder_radius or 0.0)
    if not (length > 0):
        raise Bosl2ValueError("keyhole_outline(): length must be positive.")
    if not (min(r1v, r2v) > 0):
        raise Bosl2ValueError("keyhole_outline(): both radii must be positive.")
    if not (sh >= 0):
        raise Bosl2ValueError("keyhole_outline(): shoulder_radius cannot be negative.")

    # Build with the smaller circle at the origin, then rotate a half turn if it was the other way
    # round: a half turn preserves the winding, so the result stays counter-clockwise either way.
    small, big = min(r1v, r2v), max(r1v, r2v)
    flipped = r1v > r2v
    per_deg = max(12, res * 4) / 90.0

    # How far down the neck the shoulder lands: the fillet centre is (small+sh) off the axis and
    # (big+sh) from the large circle's centre, so the axial offset closes the right triangle.
    dy = math.sqrt((big + sh) ** 2 - (small + sh) ** 2)
    if not (dy < length):
        raise Bosl2ValueError(
            f"keyhole_outline(): no room for a neck between the circles "
            f"(length={length}, radii={r1v}/{r2v}, shoulder_radius={sh})."
        )

    stadium = (big - small) < _KEYHOLE_EPS  # equal radii: the walls meet the far circle tangentially
    fillet = sh > _KEYHOLE_EPS and not stadium
    centre_r = (small + sh, -length + dy)  # right-hand fillet centre
    wall_r = [small, -length + dy]  # where that fillet meets the wall
    circle_r = (
        [big * (small + sh) / (big + sh), -length + big * dy / (big + sh)] if not stadium else [small, -length]
    )  # ...and where it meets the large circle

    pts = _sampled_arc((0.0, 0.0), small, 0.0, 180.0, per_deg)  # small circle, over the top
    pts.append([-wall_r[0], wall_r[1]])  # down the left wall
    if fillet:  # concave, so it is traced clockwise while the rest runs counter-clockwise
        to_circle = math.degrees(math.atan2(circle_r[1] - centre_r[1], -circle_r[0] + centre_r[0]))
        pts += _sampled_arc((-centre_r[0], centre_r[1]), sh, 0.0, to_circle % 360 - 360, per_deg)

    right = math.degrees(math.atan2(circle_r[1] + length, circle_r[0]))
    pts += _sampled_arc((0.0, -length), big, 180 - right, (right + 360) - (180 - right), per_deg)

    if fillet:
        from_circle = math.degrees(math.atan2(circle_r[1] - centre_r[1], circle_r[0] - centre_r[0]))
        pts += _sampled_arc(centre_r, sh, from_circle, (180 - from_circle) % 360 - 360, per_deg)
    else:
        pts.append(list(wall_r))  # sharp shoulder: the corner itself

    pts = _dedupe_ring(pts)
    return [[-p[0], -length - p[1]] for p in pts] if flipped else pts


def keyhole2d(
    length: float = 15,
    radius1: float = 5,
    radius2: float = 10,
    shoulder_radius: float = 0,
    diameter1: float | None = None,
    diameter2: float | None = None,
    res: int = 10,
) -> PyShape2D:
    """Return a keyhole slot -- two circles joined by a parallel-sided neck -- as an SDF polygon.

    The outline itself is :func:`keyhole_outline`; see there for the construction and for the
    meaning of *shoulder_radius*.

    Args:
        length:     distance between the two circle centres (default 15)
        radius1:    radius of the circle at the origin (default 5)
        radius2:    radius of the circle at ``[0, -length]`` (default 10)
        shoulder_radius: concave fillet radius at the two shoulders; 0 leaves them sharp
        diameter1:  diameter form of *radius1*
        diameter2:  diameter form of *radius2*
        res: meshing resolution (default 10). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    """
    pts = keyhole_outline(
        length=length,
        radius1=radius1,
        radius2=radius2,
        shoulder_radius=shoulder_radius,
        diameter1=diameter1,
        diameter2=diameter2,
        res=res,
    )
    return polygon2d(Path2D(pts), res=res)


PyShape2D = SdfShape2D
