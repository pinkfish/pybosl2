# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause
# DocCategory: internal

"""Exceptions for the dual-backend (CSG / SDF) solid system."""

# Exceptions for the dual-backend (CSG / SDF) solid system. pybosl2 realizes solids through either
# the exact-CSG backend (PythonSCAD, the default) or the F-Rep/signed-distance backend (libfive).
# These errors make the two failure modes of a two-backend world explicit: asking a backend for a
# feature it cannot express (:class:`UnsupportedByBackendError`), and combining solids that live on
# different backends (:class:`CrossBackendError`, which tells you how to convert).
#

from __future__ import annotations

__all__ = [
    "BackendRuntimeMissingError",
    "Bosl2Error",
    "Bosl2ValueError",
    "Bosl2NotImplementedError",
    "UnsupportedByBackendError",
    "CrossBackendError",
]


class Bosl2Error(Exception):
    """Base class for pybosl2's own errors.

    Every error the library raises derives from this (SPEC E-1), including the argument-validation
    errors -- see :class:`Bosl2ValueError` for how that coexists with E-4's requirement that bad
    input raises a :class:`ValueError`.
    """


class Bosl2ValueError(Bosl2Error, ValueError):
    """Bad input to a pybosl2 call: a ``ValueError`` *and* a :class:`Bosl2Error`.

    SPEC E-4 requires argument validation to raise ``ValueError`` -- what a Python caller expects
    for a bad argument -- and SPEC E-1 requires every library error to derive from one base so the
    family can be caught with a single ``except``. Deriving from both is what makes the two
    compatible: code that already catches ``ValueError`` is unaffected, and
    ``except Bosl2Error`` starts catching the ~570 validation sites that it previously missed.

    Raised for a bad argument value; a bad argument *type* or arity is still Python's own
    ``TypeError``.

    Examples:
        Both spellings catch it::

            from pybosl2 import Bosl2Error, cyl

            try:
                cyl(height=10, radius=5, diameter=10)
            except Bosl2Error as err:
                print(err)  # give radius or diameter, not both (radius=5, diameter=10)

    """


class Bosl2NotImplementedError(Bosl2Error, NotImplementedError):
    """A capability this port advertises but does not yet build: a ``NotImplementedError`` *and* a :class:`Bosl2Error`.

    The same reasoning as :class:`Bosl2ValueError`, for the same reason. Four public callables
    raised a bare ``NotImplementedError`` -- ``cyl(texture=...)``, ``cuboid(teardrop=...)``,
    ``CapType.CIRCLE`` and ``VNF.from_field`` with a range (both built since) -- so ``except Bosl2Error`` missed
    them, and none named an alternative, which SPEC E-2 asks of every refusal.

    A parameter that raises this is one the signature advertises and the port does not honour. It
    is a gap, not a design decision, and the message says what to do meanwhile.
    """


class UnsupportedByBackendError(Bosl2Error, AttributeError):
    """A feature the active backend cannot express.

    Also an :class:`AttributeError`, because a backend refuses most often from ``__getattr__`` and
    Python's attribute protocol is defined in terms of that type (SPEC E-6): ``hasattr()`` and
    ``getattr(obj, name, default)`` catch ``AttributeError`` and nothing else, so any other type
    turns a capability probe into a traceback and breaks ``copy``, ``pickle``, ``inspect`` and
    every REPL completion. The extra base is invisible to a refusal raised from a call.

    Raised, rather than silently producing different geometry, when a call needs something the chosen
    backend has no faithful equivalent for -- e.g. the BOSL2 attachment/anchor system on the ``"sdf"``
    backend, or a smooth-blend union on the ``"csg"`` backend.

    Args:
        feature: short name of the unsupported operation (e.g. ``"attach"``, ``"smooth_union"``).
        backend: the active backend that cannot do it (``"csg"`` / ``"sdf"``).
        hint:    optional guidance (an alternative call, or which backend does support it).

    """

    def __init__(self, feature: str, backend: str, hint: str | None = None) -> None:
        """Initialize the instance."""
        self.feature = feature
        self.backend = backend
        self.hint = hint
        msg = f"{feature!r} is not supported by the {backend!r} backend"
        if hint:
            msg += f". {hint}"
        super().__init__(msg)


class BackendRuntimeMissingError(Bosl2Error, ModuleNotFoundError):
    """A backend's engine is not installed, raised where the engine is first needed.

    PLAN M-3 keeps both engines out of the import path: `import pybosl2` works with neither
    installed, and each is reached through a lazy handle. That is deliberate and it left a gap at
    the other end -- nothing converted the eventual failure into a library error. A caller without
    libfive could select the SDF backend, build a whole model, and meet
    ``ModuleNotFoundError: No module named 'libfive'`` from four frames down at render time, with
    no mention of pybosl2, of which backend, or of what to install (SPEC E-2, E-4). The CSG side
    said the same about `pythonscad`.

    Derives from :class:`ModuleNotFoundError` as well as :class:`Bosl2Error`, so code already
    catching the import failure keeps working and ``except Bosl2Error`` now catches it too (E-1) --
    the same pairing :class:`Bosl2ValueError` uses.
    """

    def __init__(
        self,
        module: str,
        backend: str,
        install: str,
        *,
        needed_for: str | None = None,
        shared: bool = False,
    ) -> None:
        """Build the message naming the backend, the module, and how to get it.

        Args:
            module: The missing module's import name.
            backend: Which pybosl2 backend needs it.
            install: How to install it.
            needed_for: What in this backend needs it, when the backend does not need it in
                general -- *"for glyph outlines"*. Omitted, the message says only that the
                backend needs the module, which is the usual case.
            shared: True when the *other* backend needs this module for the same thing, so
                switching is not a way out. T144 found the one case: `text()` on the SDF backend
                reads its glyph contours from PythonSCAD's font engine, so a caller without
                `pythonscad` was told to "build on the other backend with `use_backend(...)`"
                while already inside `use_backend("sdf")` -- advice that is both what they had
                already done and useless if they undid it (SPEC E-2, E-4).

        """
        purpose = f" {needed_for}" if needed_for else ""
        way_out = (
            f". Switching backends will not help: {module!r} is what supplies this on both."
            if shared
            else ", or build on the other backend with `use_backend(...)`."
        )
        super().__init__(
            f"the '{backend}' backend needs {module!r}{purpose}, which is not installed. Install "
            f"it with {install}{way_out}"
        )
        self.name = module


class CrossBackendError(Bosl2Error):
    """A boolean/transform combined solids from two different backends.

    Shapes must share a backend to be combined. Convert one first: meshing an SDF solid into a CSG
    polyhedron is exact (``sdf_solid.to_csg()``); voxel-sampling a CSG solid into an SDF is lossy and
    opt-in (``csg_solid.to_sdf(voxel_size=...)``).

    *call* names the call the caller made, so a shape handed to a **function or method** as an
    argument -- `hull(a, b)`, `path_extrude(profile)`, `edge_mask(mask=...)` -- reports under that
    name rather than under whatever inner frame first choked on it (SPEC E-1). T138 added it: until
    then only the boolean operators and `minkowski` consulted
    :func:`~pybosl2._backend.check_operand_backend`, and 29 of 38 measured ways of mixing backends
    through an argument reported something else -- 16 a raw `TypeError`/`AttributeError` from the
    native parser, 8 a catchable error naming an internal class or an inner call instead of the
    caller's, 3 a silently wrong answer, and 2 a failure deferred to render time.

    Omitting *call* keeps the original operand wording verbatim, which `pybosl2.beziers` and two
    records quote as history.

    Args:
        left:  backend of the left operand.
        right: backend of the right operand.
        call:  the call the caller made, if an argument rather than an operator crossed.

    """

    def __init__(self, left: str, right: str, call: str | None = None) -> None:
        """Initialize the instance."""
        self.left = left
        self.right = right
        self.call = call
        if call is None:
            super().__init__(
                f"cannot combine a {left!r}-backend solid with a {right!r}-backend solid -- operands "
                f"must share a backend. Bring the SDF solid into the CSG world with `.to_csg()` (an "
                f"exact mesh->polyhedron) and combine there. (Direct CSG->SDF conversion is not supported.)"
            )
            return
        # The conversion that applies depends on which way the mix goes, and only one direction is
        # offered: SDF->CSG is an exact mesh, CSG->SDF is lossy and deliberately absent (SPEC B-5),
        # so pointing at a `to_sdf()` that raises would be worse than saying to rebuild.
        fix = (
            f"mesh it into the CSG world first -- `shape.to_csg()` is exact -- and call {call}() there."
            if right == "sdf"
            else 'rebuild it inside `use_backend("sdf")`; there is no CSG->SDF conversion to '
            "take for you, because sampling a CSG solid into a field is lossy."
        )
        super().__init__(
            f"{call}(): cannot take a {right!r}-backend shape here -- every shape {call}() is given "
            f"must share the {left!r} backend it is building on. {fix}"
        )
