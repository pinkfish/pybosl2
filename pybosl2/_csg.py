# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# The exact-CSG (PythonSCAD) backend of pybosl2's dual-backend solid system -- the default. Each
# primitive returns a Bosl2Solid (``backend == "csg"``); booleans are the native CSG operators.
# Importing this module registers the backend under the name ``"csg"``. It only pulls in
# pybosl2.shapes3d (itself FFI-free); the native runtime is touched lazily when geometry renders.
#

from __future__ import annotations

import functools
import operator
from typing import TYPE_CHECKING, Any, Callable, cast

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from pybosl2.caps import CapSpec
    from pybosl2.path3d import Path3D
    from pybosl2.paths import PathLike

from pybosl2._backend import (
    for_backend,
    refuse_bad_dimensions,
    refuse_unhonoured,
    register_backend,
)
from pybosl2._native import native
from pybosl2.exceptions import Bosl2ValueError

_polygon = native("polygon")


class CsgBackend:
    """The exact-CSG realize backend (PythonSCAD). Primitives delegate to pybosl2.shapes3d."""

    name = "csg"

    def constructor(self, shape: str, /) -> Callable[..., Any]:
        """Return the pybosl2.shapes3d constructor for *shape*.

        Args:
            shape: BOSL2 shape name, e.g. ``"cuboid"``.

        Returns:
            The CSG constructor that builds it.

        Raises:
            ValueError: If pybosl2.shapes3d has no such constructor.

        """
        import pybosl2.shapes3d as _m

        fn = getattr(_m, shape, None)
        if not callable(fn):
            raise Bosl2ValueError(f"the csg backend has no shape constructor {shape!r}")
        return cast("Callable[..., Any]", fn)

    def constructor_2d(self, shape: str, /) -> Callable[..., Any]:
        """Return the pybosl2.shapes2d constructor for the 2-D *shape*.

        Args:
            shape: BOSL2 shape name as `pybosl2.flat` spells it, e.g. ``"rect"``.

        Returns:
            The CSG constructor that builds it.

        Raises:
            ValueError: If pybosl2.shapes2d has no such constructor.

        """
        import pybosl2.shapes2d as _m

        fn = getattr(_m, shape, None)
        if not callable(fn):
            raise Bosl2ValueError(f"the csg backend has no 2-D shape constructor {shape!r}")
        return cast("Callable[..., Any]", fn)

    def construct(self, shape: str, arguments: Mapping[str, Any]) -> Any:
        """Build the named shape via pybosl2.shapes3d (the CSG constructors).

        Takes only the arguments this constructor declares, so the façade can forward every
        default it owns without a constructor choking on an option it has no notion of (B-3).

        Args:
            shape: Name of the shape to build.
            arguments: The arguments to build it with.

        """
        constructor = self.constructor(shape)
        refuse_unhonoured(shape, arguments, constructor, "csg")
        refuse_bad_dimensions(shape, arguments)
        return constructor(**for_backend(constructor, arguments))

    def polyhedron(
        self,
        points: "Sequence[Sequence[float]]",
        faces: "Sequence[Sequence[int]] | None" = None,
        convexity: int | None = None,
    ) -> Any:
        from pybosl2._native import native
        from pybosl2.shapes3d import Bosl2Solid

        if convexity is None:
            return Bosl2Solid(native("polyhedron")(points, faces))
        return Bosl2Solid(native("polyhedron")(points, faces, convexity=convexity))

    def rotate_extrude(self, paths: "Sequence[PathLike]", angle: float, arguments: Mapping[str, Any]) -> Any:
        """Revolve *paths* about the Z axis with the native ``rotate_extrude()``.

        Args:
            paths: The paths to draw.
            angle: The angle in degrees.
            arguments: The arguments to build it with.

        """
        from pybosl2._helpers import unwrap
        from pybosl2._native import native
        from pybosl2.defaults import resolve_facets
        from pybosl2.shapes3d import Bosl2Solid

        # Dropping the `None`s is necessary but not sufficient: it lets the renderer resolve the
        # facet count instead of being overridden by a `None`, but the renderer cannot see an
        # ambient `use_defaults(fn=...)` block -- and `given_arguments` has already removed the
        # keys by the time this runs, so there is nothing here to notice is missing. A revolved
        # profile came out at the renderer's own default, **19 facets under fn=16, fn=64 and
        # fn=128 alike**, against 16, 64 and 128 when the same value was passed at the call, while
        # `Path2D.rotate_extrude`'s own docstring promised that "omitted, the ambient
        # use_defaults(fn=...) value applies". Resolved unconditionally, because the absence of a
        # key is exactly the case that needs it (SPEC R-4, PLAN R-P3).
        resolved = dict(arguments)
        resolved["fn"], resolved["fa"], resolved["fs"] = resolve_facets(
            resolved.get("fn"), resolved.get("fa"), resolved.get("fs")
        )
        options = {name: value for name, value in resolved.items() if value is not None}
        # `paths` is a sequence of outlines, and each outline is a sequence of points. Coercing
        # every point to a float pair up front is what makes that readable to the checker as well
        # as to a reader -- the shape of the data is the loop, not an isinstance test on the way in.
        outlines = [[[float(v) for v in point] for point in outline] for outline in paths]
        profile = native("polygon")(outlines[0])
        for extra in outlines[1:]:
            profile = profile | native("polygon")(extra)
        # `angle` goes by keyword: the native rejects a float positionally ("error during
        # parsing") while accepting one as `angle=`.
        return Bosl2Solid(unwrap(profile.rotate_extrude(angle=float(angle), **options)))

    def linear_extrude(self, paths: "Sequence[PathLike]", height: float, arguments: Mapping[str, Any]) -> Any:
        """Extrude *paths* into an exact-CSG solid: the first outline, the rest cut out as holes.

        Goes through the native ``linear_extrude()`` and accepts every native option
        (``center``/``twist``/``scale``/``slices``/...).

        Args:
            paths: The paths to draw.
            height: Height of the extrusion.
            arguments: The arguments to build it with.

        """
        from pybosl2.shapes2d import Bosl2Shape2D
        from pybosl2.shapes3d import Bosl2Solid

        # plain floats: the native polygon()/FFI boundary rejects numpy scalars
        outlines = [[[float(p[0]), float(p[1])] for p in path] for path in paths]
        if not (outlines):
            raise Bosl2ValueError("linear_extrude(): needs at least one outline.")
        shape = Bosl2Shape2D(_polygon(outlines[0]))
        for hole in outlines[1:]:
            shape = shape - Bosl2Shape2D(_polygon(hole))
        solid = shape.linear_extrude(height, **arguments)
        return solid if isinstance(solid, Bosl2Solid) else Bosl2Solid(solid)

    def union(self, solids: Any) -> Any:
        return functools.reduce(operator.or_, solids)

    def difference(self, solids: Any) -> Any:
        return functools.reduce(operator.sub, solids)

    def intersection(self, solids: Any) -> Any:
        return functools.reduce(operator.and_, solids)

    def stroke(
        self,
        path: Path3D,
        width: float = 1,
        closed: bool | None = None,
        endcap1: CapSpec | None = None,
        endcap2: CapSpec | None = None,
    ) -> Any:
        """3-D tube along *path* via the CSG stroke_3d.

        Args:
            path: The path to draw.
            width: Width of the drawn line.
            closed: Join the last point back to the first.
            endcap1: Treatment for the start of the line.
            endcap2: Treatment for the end.

        """
        from pybosl2._stroke3d import stroke_3d

        return stroke_3d(path, width=width, closed=closed, endcap1=endcap1, endcap2=endcap2)


register_backend("csg", CsgBackend())
