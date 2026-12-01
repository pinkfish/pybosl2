# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause
# DocCategory: internal

"""The delegating half of the part contract: :class:`Buildable` and :class:`Buildable2D`.

Every part resolves its inputs into a frozen spec, exposes its derived dimensions as properties,
and builds geometry lazily under a ``shape`` property (SPEC C-14). What a caller then *does* with
that shape -- display it, save it, measure it -- is identical for all 53 of them, so it lives here
once rather than being written out per class (PLAN O-1c: a mixin is inherited or it is deleted).

A part only has to provide ``shape``; the rest follows.

**Three parts are flat**, and they take :class:`Buildable2D` instead: `SpurGear2d`, `Rack2d` and
`TorxMask2d` build an outline, not a solid. They had no delegating surface at all until T147 --
each spelled out its own ``show`` and had no ``export`` or ``bounds``, which is the per-class
drift the mixin above exists to prevent, left in place because what a flat part's ``export``
should write was undecided. It writes a 2-D drawing (SPEC S-53, S-54): a mesh needs a thickness
that an outline does not have, so asking one for an STL refuses and names ``linear_extrude``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import os
    from pathlib import Path as FilePath

    from pybosl2._backend import Solid
    from pybosl2.bounds import Bounds2D, Bounds3D
    from pybosl2.path2d import Path2D
    from pybosl2.regions import Region
    from pybosl2.vnf import VNF


class Buildable:
    """Display, measure and save whatever a part's ``shape`` property builds.

    Mixed into every part class so a caller never has to reach inside one to do the obvious thing
    (SPEC S-51): ``Screw("M6", length=20).export("screw.stl")`` rather than
    ``Screw("M6", length=20).shape.export(...)``.
    """

    @property
    def shape(self) -> "Solid":  # pragma: no cover - every part overrides this
        """The built geometry. Each part supplies its own (SPEC C-14)."""
        raise NotImplementedError

    def show(self) -> "Solid":
        """Hand this part's shape to the renderer, and return it.

        Returns:
            The shape, so the call can be chained or assigned (SPEC S-49).

        Examples:
            .. pythonscad-example::

                from pybosl2.parts import Screw

                Screw("M6", length=20).show()

        """
        self.shape.show()
        return self.shape

    def export(
        self, path: "str | os.PathLike[str]", *, file_format: str | None = None, check: bool = True
    ) -> "FilePath":
        """Write this part to a mesh file (SPEC S-53, S-51).

        Args:
            path: destination file; its suffix picks the format (``.stl``, ``.obj``, ``.off``,
                ``.ply``).
            file_format: explicit format name, overriding the suffix.
            check: refuse to write a mesh that is open or wound inside out (SPEC S-55).

        Returns:
            The path written.

        Raises:
            Bosl2ValueError: If the format is unknown, or the mesh fails the *check*.

        Examples:
            .. pythonscad-example::

                from pybosl2.parts import Screw

                screw = Screw("M6", length=20)
                screw.export("m6x20.stl")
                screw.show()

        """
        return self.shape.export(path, file_format=file_format, check=check)

    def bounds(self) -> "Bounds3D":
        """Measure this part's shape without reaching inside it (SPEC S-2b).

        Returns:
            The :class:`~pybosl2.bounds.Bounds3D` box of the built geometry. Note that a part's
            ``size`` is its *nominal* anchor box and need not match (SPEC S-2a).

        Examples:
            .. pythonscad-example::

                from pybosl2.parts import Screw

                screw = Screw("M6", length=20)
                print(screw.bounds().height)
                screw.show()

        """
        return self.shape.bounds()

    def vnf(self) -> "VNF":
        """Return this part's shape as a mesh (SPEC C-8, S-19a, S-51).

        The fourth thing a caller does with a part, and the one that was missing. ``show``,
        ``export`` and ``bounds`` were all here; ``vnf`` was not, so ``part.vnf()`` raised
        `AttributeError` on all 48 parts that mix this in while ``part.shape.vnf()`` worked -- the reach inside that
        S-51 exists to remove, on the one call that measures rather than displays. `export` already
        meshes internally to validate what it writes, so nothing about meshing a part was new.

        It surfaced through the visual catalogue (T144): 92 of its 93 expressions end in ``.shape``
        and the one that does not -- ``hex_mask(size=3, l=10)``, where `hex_mask` is an alias for
        the *class* -- was the only variant the mesh reference could not measure.

        Returns:
            The :class:`~pybosl2.vnf.VNF` of the built geometry, faces wound counter-clockwise
            seen from outside.

        Examples:
            .. pythonscad-example::

                from pybosl2.parts import Screw

                screw = Screw("M6", length=20)
                print(round(screw.vnf().volume()))
                screw.show()

        """
        return self.shape.vnf()


class Buildable2D:
    """Display, measure and save whatever a part's flat ``shape`` property builds.

    The outline counterpart of :class:`Buildable`, for the three parts whose ``shape`` is a
    :class:`~pybosl2.path2d.Path2D` rather than a solid. Three of the four delegating calls carry
    over with their meaning intact (SPEC S-51); the fourth, ``vnf``, is deliberately absent,
    because an outline has no mesh until a caller gives it a height. Extruding it and asking the
    result -- ``part.shape.polygon().linear_extrude(height=10).vnf()`` -- is that decision, and
    making it here would be a mesh invented out of a thickness nobody chose.

    A part supplies ``shape``, and may override :meth:`region` when its drawing is more than that
    one ring: `SpurGear2d` does, because its bore is a second ring and a gear cut without its
    bore is the wrong part.
    """

    @property
    def shape(self) -> "Path2D":  # pragma: no cover - every part overrides this
        """The built outline. Each part supplies its own (SPEC C-14)."""
        raise NotImplementedError

    def region(self) -> "Region":
        """Return this part as a drawing: every ring it has, the outline alone unless a part says more.

        Returns:
            The :class:`~pybosl2.regions.Region` that :meth:`show`, :meth:`export` and
            :meth:`bounds` all work from, so a part with a hole in it keeps the hole in all three.

        """
        from pybosl2.regions import Region

        return Region([self.shape])

    def show(self) -> "Path2D":
        """Hand this part's drawing to the renderer, and return its outline.

        An outline has nothing to render on its own, so what is displayed is the 2-D geometry of
        :meth:`region` -- which is CSG-only, as 2-D geometry is, even though the outline itself is
        not.

        Returns:
            The outline, so the call can be chained or assigned (SPEC S-49).

        Examples:
            .. pythonscad-example::

                from pybosl2.parts import TorxMask2d

                TorxMask2d(size=30).show()

        """
        self.region().geometry().show()
        return self.shape

    def export(self, path: "str | os.PathLike[str]", *, file_format: str | None = None) -> "FilePath":
        """Write this part to a 2-D drawing file (SPEC S-53, S-51).

        Args:
            path: destination file; its suffix picks the format (``.svg``).
            file_format: explicit format name, overriding the suffix.

        Returns:
            The path written.

        Raises:
            Bosl2ValueError: If the format is unknown, or is a mesh format -- an outline has no
                thickness, and the message names ``linear_extrude`` rather than inventing one.

        Examples:
            .. pythonscad-example::

                from pybosl2.parts import SpurGear2d

                gear = SpurGear2d(mod=5, teeth=30, shaft_diam=10)
                gear.export("gear.svg")
                gear.show()

        """
        return self.region().export(path, file_format=file_format)

    def bounds(self) -> "Bounds2D":
        """Measure this part's drawing without reaching inside it (SPEC S-2b, S-51).

        Returns:
            The :class:`~pybosl2.bounds.Bounds2D` box of the outline. A flat part has no
            ``Bounds3D``: there is no third extent to report, and reporting one as zero would be
            an answer to a question nobody asked.

        Examples:
            .. pythonscad-example::

                from pybosl2.parts import Rack2d

                rack = Rack2d(mod=2, teeth=20, height=10)
                print(rack.bounds().width)
                rack.show()

        """
        return self.region().bounds()
