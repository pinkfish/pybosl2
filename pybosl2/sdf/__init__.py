# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# The F-Rep / signed-distance (libfive) backend of pybosl2's dual-backend solid system, vendored
# from the pysolidfive engine. Shapes are symbolic SDF trees (``PyShape``) meshed via libfive's
# frep(); booleans are min/max, and rounding/chamfer/offset are native. Importing this module is
# FFI-free (libfive is a lazy handle -- see _libfive.py); libfive is only touched when a shape is
# meshed. Importing the package registers the backend under the name ``"sdf"``.
#

from __future__ import annotations

import functools
import inspect
from typing import TYPE_CHECKING, Any, Callable, cast

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from pybosl2.caps import CapSpec
    from pybosl2.path3d import Path3D
    from pybosl2.paths import PathLike

import numpy as np

from pybosl2._backend import (
    SolidBackend,
    for_backend,
    refuse_bad_dimensions,
    refuse_unhonoured,
    register_backend,
)
from pybosl2.defaults import resolve_res
from pybosl2.exceptions import Bosl2ValueError, UnsupportedByBackendError
from pybosl2.path2d import Path2D
from pybosl2.path3d import Path3D
from pybosl2.sdf import shapes3d as _s

__all__: list[str] = []


def _describes_a_convex_solid(points: "Sequence[Sequence[float]]", faces: "Sequence[Sequence[int]]") -> bool:
    """Report whether *faces* over *points* bound a convex solid.

    The SDF backend builds a polyhedron as the max of its faces' signed half-space distances,
    which can only ever describe a convex solid. For a convex input that is exact and the `faces`
    list is redundant; for anything else the hull is a different shape, so the caller has to be
    told rather than handed the hull (SPEC B-4, B-9).

    A solid is convex exactly when every vertex lies on the inner side of every face's plane.

    Args:
        points: The vertices, as ``[x, y, z]`` triples.
        faces: Vertex indices per face.

    Returns:
        True if the faces bound a convex solid, or if the input is too malformed to judge -- in
        which case the CSG backend's own validation is the right place for the complaint.

    """
    vertices = np.asarray(points, dtype=float)
    if vertices.ndim != 2 or vertices.shape[1] != 3 or len(vertices) < 4:
        return True
    span = float(np.linalg.norm(vertices.max(axis=0) - vertices.min(axis=0))) or 1.0
    tolerance = 1e-7 * span
    centroid = vertices.mean(axis=0)

    for face in faces:
        index = [int(i) for i in face]
        if len(index) < 3 or any(i < 0 or i >= len(vertices) for i in index):
            return True  # malformed: not this backend's complaint to make
        corner = vertices[index[0]]
        normal = None
        for i in range(1, len(index) - 1):
            candidate = np.cross(vertices[index[i]] - corner, vertices[index[i + 1]] - corner)
            length = float(np.linalg.norm(candidate))
            if length > tolerance:
                normal = candidate / length
                break
        if normal is None:
            continue  # a degenerate face bounds nothing
        if float(np.dot(normal, corner - centroid)) < 0:
            normal = -normal  # face planes point outwards
        if float(np.max(vertices @ normal) - float(np.dot(normal, corner))) > tolerance:
            return False  # a vertex outside this face's plane: the solid is not convex
    return True


@functools.lru_cache(maxsize=None)
def _takes_res(constructor: Callable[..., Any]) -> bool:
    """Return True if *constructor* declares a ``res`` parameter (cached per callable)."""
    try:
        return "res" in inspect.signature(constructor).parameters
    except (TypeError, ValueError):  # pragma: no cover
        # defensive: every constructor reaching this is a plain Python function in
        # pybosl2.sdf.shapes3d, so `signature()` always succeeds. It would only fire if a builtin
        # or a C callable were registered as a shape constructor.
        return False


def _as_outlines(paths: "Sequence[PathLike]") -> "list[Path2D]":
    """Normalize the backend protocol's `paths` to `Path2D` outlines.

    `Backend.linear_extrude`/`rotate_extrude` are typed `Any` and documented to carry raw point
    paths deliberately -- 2-D *geometry* is a CSG-only notion, so the seam between the two backends
    trades in points. That makes this adapter the boundary where SPEC C-7a's conversion belongs:
    once, here, rather than pushed onto every caller of `get_backend()`.
    """
    from pybosl2.paths import Path

    return [cast("Path2D", p) if isinstance(p, Path) else Path2D(p) for p in paths]


class SdfBackend:
    """The libfive/SDF realize backend. Each primitive returns a ``PyShape`` (``backend == "sdf"``)."""

    name = "sdf"

    #: Parameters this backend spells differently from the BOSL2 names the facade uses.
    #: This backend's own spelling for a façade parameter it names differently (SPEC PAR-4,
    #: PLAN B-P2). The difference belongs here and nowhere else: a name the table does not carry
    #: reaches `refuse_unhonoured` and comes back as "the sdf backend cannot do this", which is
    #: false when the backend can do it and merely calls it something else. `tube`'s eight per-end
    #: spellings were exactly that until T39 -- `tube(outer_radius1=8)` built on CSG and refused
    #: on SDF, whose `outer_r1` is the same option.
    _OWN_NAMES = {
        "sides": "num_sides",
        "outer_radius1": "outer_r1",
        "outer_radius2": "outer_r2",
        "outer_diameter1": "od1",
        "outer_diameter2": "od2",
        "inner_radius1": "ir1",
        "inner_radius2": "ir2",
        "inner_diameter1": "id1",
        "inner_diameter2": "id2",
    }

    #: The same, for the 2-D constructors, which disagree with the CSG names in two more places.
    #: Kept apart from the 3-D table rather than merged into it because `sides` and `tips` both
    #: mean `num_sides` on this backend -- `regular_ngon`'s and `star`'s spellings of one
    #: parameter -- so the union would not invert, and the 3-D table's inverse is relied on
    #: (`tests/test_option_parity.py`). Per shape, each name still maps one way only.
    _OWN_NAMES_2D = {
        "path": "paths",
        "tips": "num_sides",
    }

    def constructor(self, shape: str, /) -> Callable[..., _s.PyShape]:
        """Return the pybosl2.sdf.shapes3d constructor for *shape*.

        Args:
            shape: BOSL2 shape name, e.g. ``"cuboid"``.

        Returns:
            The SDF constructor that builds it.

        Raises:
            ValueError: If pybosl2.sdf.shapes3d has no such constructor.
        """
        fn = getattr(_s, shape, None)
        if not callable(fn):
            raise Bosl2ValueError(f"the sdf backend has no shape constructor {shape!r}")
        return cast("Callable[..., _s.PyShape]", fn)

    def constructor_2d(self, shape: str, /) -> "Callable[..., Any]":
        """Return the pybosl2.sdf.shapes2d constructor for the 2-D *shape*.

        The 2-D field constructors carry a ``2d`` suffix -- `rect2d`, `star2d` -- because they
        live in the same namespace as their 3-D twins. That suffix is the whole of the routing,
        and stating it here is what lets the parity instruments ask the 2-D question at all
        (T158).

        Args:
            shape: BOSL2 shape name as `pybosl2.flat` spells it, e.g. ``"rect"``.

        Returns:
            The SDF constructor that builds it.

        Raises:
            ValueError: If pybosl2.sdf.shapes2d has no such constructor.

        """
        from pybosl2.sdf import shapes2d as _s2

        fn = getattr(_s2, f"{shape}2d", None)
        if not callable(fn):
            raise Bosl2ValueError(f"the sdf backend has no 2-D shape constructor {shape!r}")
        return cast("Callable[..., Any]", fn)

    def construct(self, shape: str, arguments: Mapping[str, Any]) -> _s.PyShape:
        """Build the named shape via the vendored SDF constructors (pybosl2.sdf.shapes3d).

        A caller who said nothing about sampling resolution gets the ambient one
        (:func:`pybosl2.defaults.use_defaults`), but only for constructors that actually take a
        ``res`` -- the rest never see an argument they have no notion of.

        Args:
            shape: Name of the shape to build.
            arguments: The arguments to build it with.

        """
        fn = self.constructor(shape)
        refuse_unhonoured(shape, arguments, fn, "sdf", self._OWN_NAMES)
        refuse_bad_dimensions(shape, arguments)
        named = {self._OWN_NAMES.get(name, name): value for name, value in arguments.items()}
        named = for_backend(fn, named)
        if "res" not in named and _takes_res(fn):
            ambient = resolve_res()
            if ambient is not None:
                named["res"] = ambient
        return fn(**named)

    def polyhedron(
        self,
        points: "Sequence[Sequence[float]]",
        faces: "Sequence[Sequence[int]] | None" = None,
        convexity: int | None = None,
    ) -> _s.PyShape:
        """Return `points` as an SDF, built from its face half-spaces.

        This form can only describe a **convex** solid, so a `faces` list that bounds anything else
        is refused rather than quietly replaced by the hull: the hull of an L-shaped prism fills
        the notch, reports the same bounding box, and nothing downstream notices (SPEC B-4, B-9).


        Args:
            points: The vertices of the mesh.
            faces: The faces, as indices into *points*.
            convexity: Convexity hint for the renderer.
        Raises:
            UnsupportedByBackendError: If *faces* bound a non-convex solid.

        """
        _ = convexity  # a preview hint for the CSG renderer; it does not shape a distance field
        if faces is not None and not _describes_a_convex_solid(points, faces):
            raise UnsupportedByBackendError(
                "polyhedron(faces=)",
                "sdf",
                hint=(
                    "these faces bound a non-convex solid, and an SDF polyhedron is the "
                    "intersection of its face half-spaces, which is always convex -- building it "
                    "here would silently fill the concavities. Build it inside "
                    '`with use_backend("csg")` and bring it over with .to_csg(), or compose the '
                    "shape from SDF primitives and booleans."
                ),
            )
        return _s.convex_polyhedron(Path3D(points))

    def rotate_extrude(self, paths: "Sequence[PathLike]", angle: float, arguments: Mapping[str, Any]) -> _s.PyShape:
        """Revolve *paths* about the Z axis via :func:`~pybosl2.sdf.shapes3d.rotate_extrude`.

        The CSG-only rendering options (``convexity``, ``fn``/``fa``/``fs``) describe tessellation
        and are ignored here, as B-9's carve-out allows; there are no facets in a field.

        Args:
            paths: The paths to draw.
            angle: The angle in degrees.
            arguments: The arguments to build it with.

        """
        options = dict(arguments)
        res = int(options.pop("res", 10) or 10)
        for name in ("convexity", "fn", "fa", "fs"):
            options.pop(name, None)
        return _s.rotate_extrude(_as_outlines(paths), angle=angle, res=res)

    def linear_extrude(self, paths: "Sequence[PathLike]", height: float, arguments: Mapping[str, Any]) -> _s.PyShape:
        """Extrude *paths* into an SDF prism via :func:`~pybosl2.sdf.shapes3d.polygon_prism`.

        *paths* is one outline or a list of DISJOINT outlines -- the SDF prism is the min (union)
        of their fields, so it cannot express holes; a region with holes has no SDF equivalent
        here. The rim treatments (*rounding_top* / *rounding_bottom*) are the SDF backend's own
        extra, the same ones ``offset_sweep`` gives on the CSG side. The native ``linear_extrude``
        options that shear the profile as it rises (``twist``/``scale``/``slices``) have no
        polygon_prism equivalent and are rejected rather than silently ignored.

        Args:
            paths: The paths to draw.
            height: Height of the extrusion.
            arguments: The arguments to build it with.

        """
        from pybosl2.exceptions import UnsupportedByBackendError

        options = dict(arguments)
        center = bool(options.pop("center", False))
        rounding_top = float(options.pop("rounding_top", 0))
        rounding_bottom = float(options.pop("rounding_bottom", 0))
        res = int(options.pop("res", 10))
        # `convexity` is a preview hint for the CSG renderer and `fn`/`fa`/`fs` describe
        # tessellation; a field has neither, so they are accepted and ignored (SPEC B-9's
        # carve-out) rather than refused. Refusing `convexity` was keeping a plain spur gear off
        # this backend over a rendering hint.
        for name in ("convexity", "fa", "fn", "fs"):
            options.pop(name, None)
        # `slices` is how finely the native extruder steps a twist -- a tessellation choice, which
        # a field does not have, so it falls under SPEC B-9's carve-out. `scale` tapers the profile
        # as it rises and is refused by name; `twist` turns it, which T142 found a field *can*
        # express exactly, and is handled below.
        options.pop("slices", None)
        twist = options.pop("twist", None) or 0.0
        if options.pop("scale", None) not in (None, 0, 1, False):
            raise UnsupportedByBackendError(
                "linear_extrude(scale=)",
                "sdf",
                hint="polygon_prism() extrudes a constant cross-section and a tapered one is a "
                "different surface, not a render hint; build it on the csg backend, or use "
                "pybosl2.solid.regular_prism(radius1=, radius2=) for a tapered prism.",
            )
        if twist:
            if rounding_top or rounding_bottom:
                raise UnsupportedByBackendError(
                    "linear_extrude(twist=, rounding_top=/rounding_bottom=)",
                    "sdf",
                    hint="a rim roundover is offset along the wall's own normal, and a twisted "
                    "wall's normal is not the outline's; extrude the twist and round it after, or "
                    "build the shape on the csg backend.",
                )
            if options:
                raise Bosl2ValueError(f"linear_extrude(): the sdf backend has no {sorted(options)} option(s).")
            return _s.twisted_polygon_prism(_as_outlines(paths), height, float(twist), center=center, res=res)
        if options:
            raise Bosl2ValueError(f"linear_extrude(): the sdf backend has no {sorted(options)} option(s).")
        shape = _s.polygon_prism(
            _as_outlines(paths),
            height,
            rounding_top=rounding_top,
            rounding_bottom=rounding_bottom,
            res=res,
        )
        # polygon_prism sits on z=0; center= lowers it onto the origin like the native extruder.
        return shape.translate([0.0, 0.0, -height / 2.0]) if center else shape

    # -- n-ary CSG (min/max on the fields) -----------------------------------------------------
    def union(self, solids: Any) -> _s.PyShape:
        return _s.PyShape.union(*solids)

    def difference(self, solids: Any) -> _s.PyShape:
        return _s.PyShape.difference(*solids)

    def stroke(
        self,
        path: Path3D,
        width: float = 1,
        closed: bool | None = None,
        endcap1: CapSpec | None = None,
        endcap2: CapSpec | None = None,
    ) -> _s.PyShape:
        """3-D stroke via the SDF backend's own cylinder/sphere primitives.

        Args:
            path: The path to draw.
            width: Width of the drawn line.
            closed: Join the last point back to the first.
            endcap1: Treatment for the start of the line.
            endcap2: Treatment for the end.
        """
        return _s.stroke_3d(path, width=width, closed=closed, endcap1=endcap1, endcap2=endcap2)

    def intersection(self, solids: Any) -> _s.PyShape:
        return _s.PyShape.intersection(*solids)


register_backend("sdf", cast("SolidBackend", SdfBackend()))
