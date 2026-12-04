# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/flat.py
# FileSummary: Statically typed 2D shape constructors and backend-neutral flat shape facade.
# DocCategory: Foundational
# FileGroup: BOSL2

"""Statically typed 2D shape constructors and backend-neutral flat shape facade."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol, Self, cast, runtime_checkable

from pybosl2._backend import Shape, current_backend
from pybosl2._edges_lang import resolve_anchor
from pybosl2._helpers import circle_fit_2d
from pybosl2.constants import CENTER
from pybosl2.defaults import resolve_res as _resolve_res
from pybosl2.enums import HAlign, RectAnchorType, VAlign
from pybosl2.exceptions import Bosl2ValueError, UnsupportedByBackendError
from pybosl2.groups import EdgeTreatment, Placement, resolve_edge_treatment, resolve_placement_2d
from pybosl2.path2d import Path2D
from pybosl2.paths import require_path

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pybosl2._backend import Solid
    from pybosl2._edges_lang import Anchor
    from pybosl2.bounds import Bounds2D


__all__ = [
    "Flat",
    "circle",
    "ellipse",
    "regular_ngon",
    "star",
    "trapezoid",
    "polygon",
    "rect",
    "square",
    "text",
]


@runtime_checkable
class Flat(Shape, Protocol):
    """A 2-D shape: :class:`~pybosl2._backend.Shape` plus what only two dimensions can do.

    Everything shared with solids — the ``backend`` tag, the boolean operators, the transforms,
    ``bounds()`` and ``show()`` — is declared once on ``Shape`` (SPEC C-15, C-18). What is left
    here is the way up into three dimensions (SPEC C-17).
    """

    def bounds(self) -> Bounds2D:
        """Return the 2-D axis-aligned bounding box (SPEC S-2b)."""
        ...

    def rotate(
        self,
        a: float | Sequence[float] | None = None,
        v: Sequence[float] | None = None,
    ) -> Flat:
        """Rotate this shape *a* degrees about Z.

        Args:
            a: The rotation angle in degrees, or a 3-vector whose Z component is used.
            v: The axis to rotate about. A 2-D shape only turns about Z, so this is carried for
                the signature it shares with :meth:`~pybosl2._backend.Shape.rotate`.

        Returns:
            The rotated shape.

        """
        ...

    # `height`, `center` and `convexity` are what both extruders take. The CSG spelling adds
    # `twist`, `scale`, `slices` and the facet controls; the SDF one adds the roundings and `res`.
    def linear_extrude(
        self,
        height: float,
        *,
        center: bool = False,
        convexity: int | None = None,
        scale: "float | Sequence[float] | None" = None,
        twist: float | None = None,
        slices: int | None = None,
    ) -> Solid:
        """Extrude this 2-D shape into a 3-D solid.

        *scale*, *twist* and *slices* shape the extrusion rather than hinting at its rendering, so
        unlike *convexity* the SDF backend cannot ignore them -- a distance field's extrusion is a
        prism. They are on the shared contract so that a caller passing one gets a refusal naming
        the argument it wrote, the way `cyl(teardrop=)` does, instead of a bare `TypeError` about a
        keyword from inside the backend (T133; SPEC C-17, C-21, B-9).

        Args:
            height: Height of the extrusion.
            center: Centre the result on Z instead of sitting it on the XY plane.
            convexity: Convexity hint for preview rendering; a field backend may ignore it.
            scale: Scale factor at the far end, tapering the extrusion. CSG only.
            twist: Degrees of rotation over the extrusion's height. CSG only.
            slices: Number of intermediate layers a twisted or tapered extrusion is built from.
                CSG only.

        """
        ...

    # The rest of the way up into three dimensions (SPEC C-17), and the operations only an outline
    # has. Declared because the objects have them and C-20 says the contract is the whole object;
    # `Any` where the two backends spell an option differently (PLAN T-6c).
    # The SDF spelling also takes `res`, which is its own resolution control; a mesh backend has
    # no field to sample (B-9), so the shared contract stops at the facet parameters.
    def rotate_extrude(
        self,
        angle: float = 360.0,
        *,
        convexity: int | None = None,
        fn: int | None = None,
        fa: float | None = None,
        fs: float | None = None,
    ) -> Solid:
        """Revolve this 2-D shape about the Z axis into a solid.

        Args:
            angle: Sweep angle in degrees; 360 for a full revolution.
            convexity: Convexity hint for preview rendering.
            fn: Segment count. Omitted, the ambient ``use_defaults(fn=...)`` value applies.
            fa: Minimum fragment angle. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
            fs: Minimum fragment size. Omitted, the ambient ``use_defaults(fs=...)`` value applies.

        Returns:
            The revolved solid, on whichever backend is active.

        """
        ...

    # T-6c's sanctioned `Any`, and the comment it requires. The two spellings are
    # `CsgShape2D.offset(radius, delta, chamfer, fn, fa, fs)` and `SdfShape2D.offset(delta, radius)`.
    # The shared pair is `radius`/`delta` -- but `offset(radius=)` rounds the corners, so R-1
    # requires the facet controls with it, and the SDF side has none: a field is sampled by `res`,
    # not by fragments (B-9). Declaring `fn` would make `SdfShape2D` stop conforming; declaring the
    # pair without it breaks R-1. T79 measured both ways round and left this one loose.
    def offset(self, *args: Any, **kwargs: Any) -> Self:
        """Return this outline grown or shrunk by a distance."""
        ...

    # `Self`, not a shared type: each backend's implementation takes its own kind, since a CSG
    # shape and an SDF one cannot be combined (A-6). The same reasoning as `chain_hull` in T76.
    def hull(self, *others: Self) -> Self:
        """Return the convex hull of this shape and any others."""
        ...

    def fill(self) -> Self:
        """Return this outline with its interior holes closed.

        Declared because both 2-D implementations have it (SPEC C-20). Note that `fill` is listed
        in ``CSG_ONLY_FEATURES`` while the SDF implementation meshes the field, crosses to CSG and
        comes back — a refusal that never fires (SPEC §12.2, PLAN B-P4).
        """
        ...

    # In-plane transforms. Both dimensions can honour a flip and a Z-rotation, so C-22 would put
    # these on `Shape` -- they stay here only until the 3-D side grows the same spellings, which is
    # the C-21 synonym work (SPEC §12.2).


def circle(
    radius: float | None = None,
    diameter: float | None = None,
    *,
    points: "Path2D | None" = None,
    corner: "Path2D | None" = None,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    placement: Placement | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int | None = None,
) -> Flat:
    """Return a circle on the active backend.

    Creates a 2D circle with the specified parameters.

    Args:
        radius: Radius of the circle.
        diameter: Diameter of the circle.
        points: Three 2-D points the circle should pass through.
        corner: A :class:`~pybosl2.path2d.Path2D` of three points; the circle is tangent to both legs.
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor.
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        fn: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fs=...)`` value applies.
        res: SDF backend's resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D flat shape representing a circle.

    Examples:
        .. pythonscad-example::

            from pybosl2.flat import circle
            circle(radius=15).linear_extrude(height=5).show()

    """
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="circle")
    if current_backend() == "sdf":
        from pybosl2.sdf.shapes2d import circle2d

        fit = circle_fit_2d(
            points=None if points is None else cast("Path2D", require_path(points, "points", "circle", Path2D)).to_list,
            corner=None if corner is None else cast("Path2D", require_path(corner, "corner", "circle", Path2D)).to_list,
            radius=radius,
            diameter=diameter,
        )
        if fit is not None:
            # The fit decides the centre, so there is no anchor or spin left to apply -- the same
            # rule the CSG constructor states. Nothing had to be invented for the field: both
            # forms were closed-form arithmetic already written in `pybosl2._helpers`, and this
            # path simply never called it (T158).
            centre, fitted = fit
            return cast("Flat", circle2d(radius=fitted, res=_resolve_res(res) or 10).translate(centre))
        return cast(
            "Flat",
            _placed_2d(
                circle2d(radius=radius, diameter=diameter, res=_resolve_res(res) or 10),
                spin,
                anchor,
            ),
        )

    from pybosl2.shapes2d.circle import circle as csg_circle

    return cast(
        "Flat",
        csg_circle(
            radius=radius,
            diameter=diameter,
            points=points,
            corner=corner,
            anchor=anchor,
            spin=spin,
            fn=fn,
            fa=fa,
            fs=fs,
        ),
    )


def square(
    size: float | Sequence[float] = 1,
    *,
    center: bool | None = None,
    rounding: float | Sequence[float] = 0,
    chamfer: float | Sequence[float] = 0,
    treatment: EdgeTreatment | None = None,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float | None = None,
    placement: Placement | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int | None = None,
) -> Flat:
    """Return a square on the active backend.

    Creates a 2D square with the specified size and corner treatments.

    Args:
        size: Size of the square (scalar or 2-element sequence).
        center: Whether to center the shape (CSG only).
        rounding: Corner rounding radius.
        chamfer: Corner chamfer distance.
        treatment: A rounding or a chamfer as one value (SPEC G-1). An edge is rounded or chamfered,
            never both, so this makes the pair unrepresentable rather than checked; giving it beside
            rounding= or chamfer= raises (SPEC G-3).
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor.
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        fn: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fs=...)`` value applies.
        res: SDF backend's resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D flat shape representing a square.

    Examples:
        .. pythonscad-example::

            from pybosl2.flat import square
            square(size=20, rounding=2).linear_extrude(height=5).show()

    """
    rounding, chamfer = resolve_edge_treatment(treatment, rounding, chamfer, "square")
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="square")
    # `center` is `anchor` spelled as a boolean -- the CSG constructor's own rule, applied here so
    # both paths read it the same way. It was read on neither path before T158: the field path
    # never looked at it and `center=False` left the square centred, where the CSG one moved it.
    if center is not None:
        anchor = CENTER if center else cast("Any", [-1, -1, 0])
    if current_backend() == "sdf":
        from pybosl2.sdf.shapes2d import square2d

        try:
            resolved_anchor = resolve_anchor(cast("Any", anchor)).vector_2d.tolist()
        except Exception:
            resolved_anchor = list(anchor)
        return cast(
            "Flat",
            _placed_2d(
                square2d(
                    size=size,
                    anchor=resolved_anchor,
                    rounding=rounding,
                    chamfer=chamfer,
                    res=_resolve_res(res) or 10,
                ),
                spin,
            ),
        )

    from pybosl2.shapes2d.square import square as csg_square

    return cast(
        "Flat",
        csg_square(
            size=size,
            center=None,  # already folded into `anchor` above, on both paths
            rounding=rounding,
            chamfer=chamfer,
            anchor=anchor,
            spin=spin,
            fn=fn,
            fa=fa,
            fs=fs,
        ),
    )


def _placed_2d(shape: Any, spin: float | None, anchor: "Anchor | Sequence[float] | None" = None) -> Any:
    """Apply the façade's *anchor* and *spin* to a freshly built SDF 2-D shape.

    The 2-D field primitives take no `spin` at all, and only `rect2d` and `square2d` take an
    `anchor` -- `trapezoid2d` used to declare one whose body was `_ = anchor`, and it is gone. So
    the façade places the shape itself, with the `reanchor`/`rotate` pair the field shape already
    offers (SPEC C-10). Anchor first, then spin:
    that is the order the CSG backend uses, and a 20x10 rect at ``anchor=LEFT, spin=30`` lands on
    a different box the other way round.

    Args:
        shape: the freshly built SDF 2-D shape.
        spin: rotation about the origin in degrees, applied after the anchor. `square` declares
            this `float | None`, where the others default it to 0; both mean "do not turn".
        anchor: the anchor to bring to the origin, or None when the primitive already did it.

    Returns:
        The placed shape.

    """
    if anchor is not None:
        try:
            vector = resolve_anchor(cast("Any", anchor)).vector_2d.tolist()
        except Exception:
            vector = list(cast("Sequence[float]", anchor))
        if any(vector):
            shape = shape.reanchor(vector)
    if spin:
        shape = shape.rotate(spin)
    return shape


def _check_rect_atype(atype: "RectAnchorType | str") -> None:
    """Reject a value `rect`'s anchor type has no meaning for, on either backend (SPEC B-9).

    The CSG constructor has checked this all along; the field path never looked, so
    ``rect(atype="hull")`` -- `ellipse`'s vocabulary, not `rect`'s -- and even
    ``rect(atype="nonsense")`` built a box-anchored rectangle and said nothing, while the same
    call named the two legal values on the other backend (T158). An unknown option *value* is the
    same defect as an unknown option: accepted, ignored, and no way to tell.

    Args:
        atype: The value as given.

    Raises:
        ValueError: If it is not one of `RectAnchorType`'s.

    """
    legal = tuple(member.value for member in RectAnchorType)
    if str(atype) not in legal:
        raise Bosl2ValueError(f"rect(): atype must be one of {', '.join(repr(a) for a in legal)}, got {atype!r}.")


def _refuse_perim_anchor(
    rounding: float | Sequence[float],
    chamfer: float | Sequence[float],
    atype: "RectAnchorType | str",
) -> None:
    """Refuse `atype=PERIM` on the SDF backend, where it would change the answer (SPEC B-9).

    The field anchors to the bounding box, which is what ``BOX`` asks for -- measured identical to
    the CSG backend's, to the last digit. ``PERIM`` measures to where the *treated* edge is
    tangent, which needs the outline the rounding was cut from, and a field does not keep one. On
    an untreated rectangle the two are the same point, so that case is not refused: a value that
    asks for nothing is not a request (SPEC B-9's carve-out, and the hole T40 found in it).

    Args:
        rounding: the rounding asked for, which is what makes the two differ.
        chamfer: the chamfer asked for, likewise.
        atype: what the caller asked the anchor to measure against.

    Raises:
        UnsupportedByBackendError: for ``PERIM`` on a rectangle that has a treatment.

    """
    if str(atype) != RectAnchorType.PERIM:
        return
    treated = any(rounding) if isinstance(rounding, (list, tuple)) else bool(rounding)
    treated = treated or (any(chamfer) if isinstance(chamfer, (list, tuple)) else bool(chamfer))
    if not treated:
        return
    raise UnsupportedByBackendError(
        "rect(atype=PERIM)",
        "sdf",
        hint=(
            "the perimeter anchor measures to where the rounded edge is tangent, which needs the "
            "outline and not the field. Anchor to the box, or build it on the csg backend."
        ),
    )


def rect(
    size: float | Sequence[float] = 1,
    *,
    rounding: float | Sequence[float] = 0,
    chamfer: float | Sequence[float] = 0,
    treatment: EdgeTreatment | None = None,
    atype: "RectAnchorType | str" = RectAnchorType.BOX,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    placement: Placement | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int | None = None,
) -> Flat:
    """Return a rectangle on the active backend.

    Creates a 2D rectangle with the specified dimensions and corner treatments.

    Args:
        size: Size of the rectangle (scalar or 2-element sequence).
        rounding: Corner rounding radius.
        chamfer: Corner chamfer distance.
        treatment: A rounding or a chamfer as one value (SPEC G-1). An edge is rounded or chamfered,
            never both, so this makes the pair unrepresentable rather than checked; giving it beside
            rounding= or chamfer= raises (SPEC G-3).
        atype: What the anchor measures against:
            :attr:`~pybosl2.enums.RectAnchorType.BOX`, the bounding box, or
            :attr:`~pybosl2.enums.RectAnchorType.PERIM`, where the treated edge is tangent. The
            two coincide on an untreated rectangle and differ by the treatment otherwise -- a
            20x10 rounded by 3 and anchored LEFT centres at y=0 under BOX and y=2 under PERIM.
            ``PERIM`` is refused by name on the SDF backend, which anchors to the box (SPEC B-9).
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor.
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        fn: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Arc smoothness overrides (CSG backend only). Omitted, the ambient ``use_defaults(fs=...)`` value applies.
        res: SDF backend's resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D flat shape representing a rectangle.

    Examples:
        .. pythonscad-example::

            from pybosl2.flat import rect
            rect(size=[30, 20], rounding=3).linear_extrude(height=5).show()

    """
    rounding, chamfer = resolve_edge_treatment(treatment, rounding, chamfer, "rect")
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="rect")
    _check_rect_atype(atype)
    if current_backend() == "sdf":
        from pybosl2.sdf.shapes2d import rect2d

        _refuse_perim_anchor(rounding, chamfer, atype)

        try:
            resolved_anchor = resolve_anchor(cast("Any", anchor)).vector_2d.tolist()
        except Exception:
            resolved_anchor = list(anchor)
        return cast(
            "Flat",
            _placed_2d(
                rect2d(
                    size=size,
                    rounding=rounding,
                    chamfer=chamfer,
                    anchor=resolved_anchor,
                    res=_resolve_res(res) or 10,
                ),
                spin,
            ),
        )

    from pybosl2.shapes2d.square import rect as csg_rect

    return cast(
        "Flat",
        csg_rect(
            size=size,
            rounding=rounding,
            chamfer=chamfer,
            atype=atype,
            anchor=anchor,
            spin=spin,
            fn=fn,
            fa=fa,
            fs=fs,
        ),
    )


def polygon(
    points: "Path2D",
    *,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    placement: Placement | None = None,
    res: int | None = None,
) -> Flat:
    """Return a polygon on the active backend.

    Creates a 2D polygon from list of points.

    Args:
        points: The outline, as a :class:`~pybosl2.path2d.Path2D` (SPEC C-7a).
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor.
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        res: SDF backend's resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D flat shape representing a polygon.

    Examples:
        .. pythonscad-example::

            from pybosl2 import Path2D
            from pybosl2.flat import polygon
            polygon(points=Path2D([[0, 0], [10, 0], [5, 10]])).linear_extrude(height=5).show()

    """
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="polygon")
    from pybosl2.path2d import Path2D
    from pybosl2.paths import require_path

    points = cast("Path2D", require_path(points, "points", "polygon", Path2D))
    if current_backend() == "sdf":
        from pybosl2.sdf.shapes2d import polygon2d

        return cast(
            "Flat",
            _placed_2d(polygon2d(paths=points, res=_resolve_res(res) or 10), spin, anchor),
        )

    from pybosl2.shapes2d.square import polygon as csg_polygon

    return cast(
        "Flat",
        csg_polygon(
            path=points,
            anchor=anchor,
            spin=spin,
        ),
    )


def text(
    text: str,
    *,
    size: float = 10,
    font: str = "Liberation Sans",
    halign: "HAlign | str | None" = None,
    valign: "VAlign | str | None" = None,
    spacing: float = 1.0,
    direction: str = "ltr",
    language: str = "en",
    script: str = "latin",
    anchor: Anchor | Sequence[float] | None = None,
    spin: float = 0,
    placement: Placement | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int | None = None,
) -> Flat:
    """Return a text shape on the active backend.

    Creates a 2D shape representing the given text.

    Args:
        text: The string content.
        size: Text height.
        font: Font family name, resolved by the host's font engine on **both** backends --
            glyph outlines come from PythonSCAD's `text()` either way, which is why the two
            agree here to the last digit (SPEC B-10). An unknown name does not raise: the
            engine substitutes, silently and differently per machine.
        halign: Horizontal alignment.
        valign: Vertical alignment: "top", "center", "baseline" or "bottom" (default "baseline").
        spacing: Character spacing factor.
        direction: Text direction.
        language: Language code.
        script: Script code.
        anchor: Where the finished text's box lands, in the anchor language (SPEC C-10). ``None``
            leaves it where *halign*/*valign* put it, which is the typographic placement and the
            usual answer for text.
        spin: Z-axis rotation in degrees after anchor.
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        fn: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Arc smoothness overrides. Omitted, the ambient ``use_defaults(fs=...)`` value applies.
        res: SDF backend's resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value
            applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D flat shape representing text.

    Examples:
        .. pythonscad-example::

            from pybosl2.flat import text
            text(text="BOSL2", size=10).linear_extrude(height=3).show()

    """
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="text")
    if current_backend() == "sdf":
        from pybosl2.sdf.shapes2d import text2d

        return cast(
            "Flat",
            _placed_2d(
                text2d(
                    text=text,
                    size=size,
                    font=font,
                    halign=halign,
                    valign=valign,
                    spacing=spacing,
                    direction=direction,
                    language=language,
                    script=script,
                    fn=fn,
                    fa=fa,
                    fs=fs,
                    res=_resolve_res(res) or 10,
                ),
                spin,
                anchor,
            ),
        )

    from pybosl2.shapes2d.ops import text as csg_text

    return cast(
        "Flat",
        csg_text(
            text=text,
            size=size,
            font=font,
            halign=halign,
            valign=valign,
            spacing=spacing,
            direction=direction,
            language=language,
            script=script,
            anchor=anchor,
            spin=spin,
            fn=fn,
            fa=fa,
            fs=fs,
        ),
    )


def ellipse(
    radius: float | Sequence[float] | None = None,
    diameter: float | Sequence[float] | None = None,
    *,
    realign: bool = False,
    circumscribe: bool = False,
    uniform: bool = False,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    placement: Placement | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int | None = None,
) -> Flat:
    """Return an ellipse on the active backend.

    Args:
        radius: Radius, or a per-axis pair.
        diameter: Diameter, or a per-axis pair.
        realign: Rotate by half a segment so a flat faces +X (CSG backend only).
        circumscribe: Draw the polygon *around* the ellipse rather than inside it, so it is never
            undersized (CSG backend only). Like *realign*, this describes the tessellation and not
            the shape, so a field -- which has no segments to place -- accepts it and ignores it;
            SPEC B-9 names this option in its carve-out, and :func:`effective_defaults` says so.
        uniform: Space the segments evenly along the perimeter instead of evenly in angle (CSG
            backend only), which matters only once there are segments -- accepted and ignored on
            the SDF backend for the same reason.
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor (CSG backend only).
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        fn: Arc smoothness override (CSG backend only). Omitted, the ambient ``use_defaults(fn=...)`` value applies;
            ``fn=0`` opts back out to fa/fs.
        fa: Arc smoothness override (CSG backend only). Omitted, the ambient ``use_defaults(fa=...)`` value applies.
        fs: Arc smoothness override (CSG backend only). Omitted, the ambient ``use_defaults(fs=...)`` value applies.
        res: Sampling resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D shape on whichever backend is active.

    Examples:
        .. pythonscad-example::

            from pybosl2.flat import ellipse
            ellipse(radius=[20, 10]).linear_extrude(height=4).show()

    """
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="ellipse")
    if current_backend() == "sdf":
        from pybosl2.sdf.shapes2d import ellipse2d

        return cast(
            "Flat",
            _placed_2d(
                ellipse2d(radius=radius, diameter=diameter, res=_resolve_res(res) or 10),
                spin,
                anchor,
            ),
        )

    from pybosl2.shapes2d import ellipse as csg_ellipse

    return cast(
        "Flat",
        csg_ellipse(
            radius=radius,
            diameter=diameter,
            realign=realign,
            circumscribe=circumscribe,
            uniform=uniform,
            anchor=anchor,
            spin=spin,
            fn=fn,
            fa=fa,
            fs=fs,
        ),
    )


def star(
    tips: int = 5,
    radius: float | None = None,
    inner_radius: float | None = None,
    *,
    diameter: float | None = None,
    inner_diameter: float | None = None,
    step: int | None = None,
    realign: bool = False,
    align_tip: "Sequence[float] | None" = None,
    align_pit: "Sequence[float] | None" = None,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    placement: Placement | None = None,
    res: int | None = None,
) -> Flat:
    """Return a star on the active backend.

    Args:
        tips: Number of points.
        radius: Outer radius (to the tips).
        inner_radius: Inner radius (to the valleys).
        diameter: Outer diameter, instead of *radius*.
        inner_diameter: Inner diameter, instead of *inner_radius*.
        step: Skip-count star form, instead of an inner radius (CSG backend only).
        realign: Rotate by half a point.
        align_tip: Turn the star so tip 0 points this way, before any spin.
        align_pit: Turn the star so inner corner 0 points this way, before any spin. Ignored when
            *align_tip* is given too, which is BOSL2's own precedence.
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor.
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        res: Sampling resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D shape on whichever backend is active.

    Examples:
        .. pythonscad-example::

            from pybosl2.flat import star
            star(tips=6, radius=20, inner_radius=9).linear_extrude(height=4).show()

    """
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="star")
    if current_backend() == "sdf":
        from pybosl2.sdf.shapes2d import star2d

        return cast(
            "Flat",
            _placed_2d(
                star2d(
                    num_sides=tips,
                    radius=radius,
                    inner_radius=inner_radius,
                    diameter=diameter,
                    inner_diameter=inner_diameter,
                    step=step,
                    realign=realign,
                    align_tip=align_tip,
                    align_pit=align_pit,
                    res=_resolve_res(res) or 10,
                ),
                spin,
                anchor,
            ),
        )

    from pybosl2.shapes2d import star as csg_star

    return cast(
        "Flat",
        csg_star(
            tips=tips,
            radius=radius,
            inner_radius=inner_radius,
            diameter=diameter,
            inner_diameter=inner_diameter,
            step=step,
            realign=realign,
            align_tip=align_tip,
            align_pit=align_pit,
            anchor=anchor,
            spin=spin,
        ),
    )


def _regular_ngon_sdf(
    *,
    sides: int,
    radius: float | None,
    diameter: float | None,
    outer_radius: float | None,
    outer_diameter: float | None,
    inner_radius: float | None,
    inner_diameter: float | None,
    side: float | None,
    rounding: float,
    chamfer: float,
    realign: bool,
    align_tip: "Sequence[float] | None",
    align_side: "Sequence[float] | None",
    anchor: Anchor | Sequence[float],
    spin: float,
    res: int | None,
) -> Flat:
    """Build `regular_ngon` on the SDF backend.

    Split out so `regular_ngon` stays inside the S-2 line budget once the apothem and side-length
    options are forwarded; the two branches had grown to 53 code lines between them.

    Args:
        sides: number of sides.
        radius: circumradius, to the corners.
        diameter: circumdiameter.
        outer_radius: a spelling of *radius*.
        outer_diameter: a spelling of *diameter*.
        inner_radius: the apothem, to the face centres.
        inner_diameter: twice the apothem.
        side: the edge length.
        rounding: corner rounding, exact here since T157.
        chamfer: corner chamfer, exact here since T157.
        realign: turn the polygon half a step.
        align_tip: point vertex 0 this way, before the spin.
        align_side: point side 0's normal this way, before the spin.
        anchor: the anchor to bring to the origin.
        spin: rotation about the origin, after the anchor.
        res: sampling resolution.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        The 2-D field shape.

    """
    # This refused `rounding=` until T157, on the stated ground that "the sdf ngon has no corner
    # rounding", and its hint said to "round the field with .round() afterwards". Both were wrong.
    # Growing a field is `f - r`, which rounds corners only where `f` is a true distance, and the
    # convex-polygon field is an underestimate out past the vertices -- following the hint missed
    # BOSL2's outline by 0.40mm on a hexagon and 1.91mm on a triangle. The dilation is a *union*
    # (the outline plus one stadium per edge, `dilated_polygon_sdf`), which is exact to 3.6e-15.
    from pybosl2.sdf.shapes2d import regular_ngon2d

    return cast(
        "Flat",
        _placed_2d(
            regular_ngon2d(
                num_sides=sides,
                radius=radius,
                diameter=diameter,
                outer_radius=outer_radius,
                outer_diameter=outer_diameter,
                inner_radius=inner_radius,
                inner_diameter=inner_diameter,
                side=side,
                rounding=rounding,
                chamfer=chamfer,
                realign=realign,
                align_tip=align_tip,
                align_side=align_side,
                res=_resolve_res(res) or 10,
            ),
            spin,
            anchor,
        ),
    )


def regular_ngon(
    sides: int = 6,
    radius: float | None = None,
    *,
    diameter: float | None = None,
    outer_radius: float | None = None,
    outer_diameter: float | None = None,
    inner_radius: float | None = None,
    inner_diameter: float | None = None,
    side: float | None = None,
    rounding: float = 0,
    chamfer: float = 0,
    realign: bool = False,
    align_tip: "Sequence[float] | None" = None,
    align_side: "Sequence[float] | None" = None,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    placement: Placement | None = None,
    treatment: EdgeTreatment | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int | None = None,
) -> Flat:
    """Return a regular polygon on the active backend.

    Args:
        sides: Number of sides.
        radius: Radius to a vertex.
        diameter: Diameter to a vertex, instead of *radius*.
        outer_radius: Radius of the circumscribed circle.
        outer_diameter: Diameter of the circumscribed circle.
        inner_radius: Radius of the inscribed circle -- the apothem, to the face centres rather
            than the corners. A hexagon is the one polygon where this and *side* coincide with
            *radius*, so neither is a spelling of it.
        inner_diameter: Diameter of the inscribed circle.
        side: Length of each side.
        rounding: Corner rounding radius. Exact on both backends: the outline's inward offset
            dilated back out, which is the same shape BOSL2 draws (SPEC PAR-4).
        chamfer: Corner chamfer. Cut **perpendicular to each vertex axis**, which is BOSL2's
            convention for this shape and not the tangent chord `rect` and `trapezoid` use.
        treatment: A rounding or a chamfer as one value (SPEC G-1). An edge is rounded or
            chamfered, never both, so this makes the pair unrepresentable rather than checked;
            giving it beside rounding= or chamfer= raises (SPEC G-3).
        realign: Rotate by half a side.
        align_tip: Turn the polygon so vertex 0 points this way, before any spin.
        align_side: Turn the polygon so side 0's normal points this way, before any spin. Ignored
            when *align_tip* is given too, which is BOSL2's own precedence.
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor.
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        fn: Fragment count for the rounded corners; ambient default when omitted. Omitted, the ambient
            ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back out to fa/fs.
        fa: Minimum fragment angle for the rounded corners. Omitted, the ambient ``use_defaults(fa=...)`` value
            applies.
        fs: Minimum fragment size for the rounded corners. Omitted, the ambient ``use_defaults(fs=...)`` value
            applies.
        res: Sampling resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D shape on whichever backend is active.

    Raises:
        UnsupportedByBackendError: If *rounding* is asked for on the SDF backend, which has no
            rounded-corner ngon.

    Examples:
        .. pythonscad-example::

            from pybosl2.flat import regular_ngon
            regular_ngon(sides=7, radius=15).linear_extrude(height=4).show()

    """
    rounding, chamfer = resolve_edge_treatment(treatment, rounding, chamfer, "regular_ngon")
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="regular_ngon")
    if current_backend() == "sdf":
        return _regular_ngon_sdf(
            sides=sides,
            radius=radius,
            diameter=diameter,
            outer_radius=outer_radius,
            outer_diameter=outer_diameter,
            inner_radius=inner_radius,
            inner_diameter=inner_diameter,
            side=side,
            rounding=rounding,
            chamfer=chamfer,
            realign=realign,
            align_tip=align_tip,
            align_side=align_side,
            anchor=anchor,
            spin=spin,
            res=res,
        )

    from pybosl2.shapes2d import regular_ngon as csg_ngon

    return cast(
        "Flat",
        csg_ngon(
            sides=sides,
            radius=radius,
            diameter=diameter,
            outer_radius=outer_radius,
            outer_diameter=outer_diameter,
            inner_radius=inner_radius,
            inner_diameter=inner_diameter,
            side=side,
            rounding=rounding,
            chamfer=chamfer,
            realign=realign,
            align_tip=align_tip,
            align_side=align_side,
            anchor=anchor,
            spin=spin,
            fn=fn,
            fa=fa,
            fs=fs,
        ),
    )


def trapezoid(
    height: float | None = None,
    width1: float | None = None,
    width2: float | None = None,
    *,
    angle: float | None = None,
    shift: float = 0,
    rounding: float | Sequence[float] = 0,
    chamfer: float | Sequence[float] = 0,
    treatment: EdgeTreatment | None = None,
    flip: bool = False,
    anchor: Anchor | Sequence[float] = CENTER,
    spin: float = 0,
    placement: Placement | None = None,
    fn: int | None = None,
    fa: float | None = None,
    fs: float | None = None,
    res: int | None = None,
) -> Flat:
    """Return a trapezoid on the active backend.

    Give exactly three of *height*, *width1*, *width2* and *angle*.

    Args:
        height: Height of the trapezoid.
        width1: Width of the bottom edge.
        width2: Width of the top edge.
        angle: Base angle in degrees.
        shift: Shift of the top edge along X.
        rounding: Corner rounding radius, or a per-corner list
            ``[X+Y+, X-Y+, X-Y-, X+Y-]``; negative rounds the other way. One positive value is
            exact on either backend; a list or a negative value is refused by name on the SDF
            backend, which has no form for either (SPEC B-9).
        chamfer: Corner chamfer length, with the same spellings and the same restriction.
        treatment: A rounding or a chamfer as one value (SPEC G-1). An edge is rounded or
            chamfered, never both, so this makes the pair unrepresentable rather than checked;
            giving it beside rounding= or chamfer= raises (SPEC G-3).
        flip: Point negative roundings and chamfers forward/back instead of left/right. It only
            has something to turn where a treatment is negative, so on the SDF backend -- where
            those are refused -- it is accepted and inert.
        anchor: Anchor point.
        spin: Z-axis rotation in degrees after anchor.
        placement: Anchor and spin as one reusable value (SPEC G-1). A placement that also sets
            orient raises here: the plane has no third axis to turn a face towards (SPEC E-5).
        fn: Fragment count for the rounded corners (CSG backend only). Omitted, the ambient
            ``use_defaults(fn=...)`` value applies; ``fn=0`` opts back out to fa/fs.
        fa: Minimum fragment angle for the rounded corners (CSG backend only). Omitted, the
            ambient ``use_defaults(fa=...)`` value applies.
        fs: Minimum fragment size for the rounded corners (CSG backend only). Omitted, the
            ambient ``use_defaults(fs=...)`` value applies.
        res: Sampling resolution (SDF backend only). Omitted, the ambient ``use_defaults(res=...)`` value applies.
            Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).

    Returns:
        A 2-D shape on whichever backend is active.

    Raises:
        ValueError: If other than three of height/width1/width2/angle are given.

    Examples:
        .. pythonscad-example::

            from pybosl2.flat import trapezoid
            trapezoid(height=10, width1=20, width2=12).linear_extrude(height=4).show()

    """
    rounding, chamfer = resolve_edge_treatment(treatment, rounding, chamfer, "trapezoid")
    anchor, spin = resolve_placement_2d(placement, anchor=anchor, spin=spin, function="trapezoid")
    if current_backend() == "sdf":
        from pybosl2.sdf.shapes2d import trapezoid2d

        return cast(
            "Flat",
            _placed_2d(
                trapezoid2d(
                    height=height,
                    width1=width1,
                    width2=width2,
                    angle=angle,
                    shift=shift,
                    rounding=rounding,
                    chamfer=chamfer,
                    flip=flip,
                    res=_resolve_res(res) or 10,
                ),
                spin,
                anchor,
            ),
        )

    from pybosl2.shapes2d import trapezoid as csg_trapezoid

    return cast(
        "Flat",
        csg_trapezoid(
            height=height,
            width1=width1,
            width2=width2,
            angle=angle,
            shift=shift,
            rounding=rounding,
            chamfer=chamfer,
            flip=flip,
            anchor=anchor,
            spin=spin,
            fn=fn,
            fa=fa,
            fs=fs,
        ),
    )
