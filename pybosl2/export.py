# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause
# DocCategory: Foundational
# LibFile: pybosl2/export.py
# FileSummary: File writers -- STL, OBJ, OFF, PLY from a VNF, SVG from a 2-D outline -- with no CAD runtime.
# FileGroup: BOSL2

"""Write geometry to a file (SPEC S-53, S-54, S-55).

The way out of the library. :meth:`pybosl2.vnf.VNF.export` and
:meth:`~pybosl2._backend.Solid.export` are the calls a user makes for a solid,
:meth:`pybosl2.path2d.Path2D.export` and :meth:`pybosl2.regions.Region.export` for an outline;
this module holds the format writers behind all four.

**Three dimensions go out as a mesh, two as a drawing**, and the two halves are not
interchangeable: a 2-D outline has no thickness to mesh, so asking it for an STL refuses and names
``linear_extrude``, and a mesh has no outline to draw, so asking a solid for an SVG refuses and
names ``projection()``. Each refusal names the call that bridges the gap rather than guessing at a
height or a view direction.

SVG is the one 2-D format written here, and the reason is that it can be *checked*:
:func:`pybosl2.svg.region_from_svg` reads an SVG back into real outlines through ``svgelements``,
which is a hard dependency, so every file this writes is read back and compared in the suite. DXF
has no reader in the dependency set, and a format nobody can read back is how a broken file ships
-- which is the failure S-54's "MUST raise naming what is missing" clause exists to prevent, so it
is refused by name like 3MF and AMF rather than hand-written on faith.

Every format here is **pure data**, so it is written by pybosl2 itself with no native runtime
involved (S-54, A-2): a mesh built with nothing but numpy can be saved with nothing but numpy, and
a drawing with nothing at all. Formats that are a CAD kernel's own (3MF, AMF) are the kernel's job.

Winding follows the rest of the library: faces counter-clockwise seen from outside, so
:meth:`~pybosl2.vnf.VNF.volume` is positive for a solid. Normals are computed per face on the way
out where the format wants them.
"""

from __future__ import annotations

import struct
from typing import TYPE_CHECKING

import numpy as np

from pybosl2.exceptions import Bosl2ValueError

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from pybosl2.vnf import VNF

__all__ = ["FORMATS", "FORMATS_2D", "format_for", "format_for_2d", "write_mesh", "write_outlines"]

#: The mesh formats pybosl2 writes itself, mapped from the file suffixes that select them.
#: ``"stl"`` is binary; ``"stla"`` is the ASCII form, chosen with an explicit ``format=``.
FORMATS: dict[str, str] = {
    ".stl": "stl",
    ".obj": "obj",
    ".off": "off",
    ".ply": "ply",
}

#: The 2-D drawing formats pybosl2 writes itself, mapped from the file suffixes that select them.
#: One entry, deliberately -- see the module docstring on why DXF is not a second.
FORMATS_2D: dict[str, str] = {".svg": "svg"}

#: Formats a CAD kernel owns, or that nothing here can check. Named so the refusal can say what is
#: missing rather than writing a file a slicer will reject (SPEC S-54). ``.svg`` was in this list
#: until T147: it is plain text describing closed rings, which is no more a kernel's own format
#: than an ASCII STL is, and the library already *read* it (:mod:`pybosl2.svg`) while claiming it
#: could not write it.
_DELEGATED: dict[str, str] = {
    ".3mf": "3MF",
    ".amf": "AMF",
    ".dxf": "DXF",
}


def format_for(path: "Path | str", explicit: str | None = None) -> str:
    """Return the writer name for *path*, or the *explicit* override.

    Args:
        path: the destination file; its suffix selects the format.
        explicit: a format name that overrides the suffix (``"stl"``, ``"stla"``, ``"obj"``,
            ``"off"``, ``"ply"``).

    Returns:
        The writer name.

    Raises:
        Bosl2ValueError: If the format is unknown, or belongs to a CAD kernel this library does
            not carry.

    Examples:
        >>> format_for("bracket.stl")
        'stl'
        >>> format_for("bracket.stl", explicit="stla")
        'stla'

    """
    if explicit is not None:
        name = explicit.lower().lstrip(".")
        if name not in {*FORMATS.values(), "stla"}:
            raise Bosl2ValueError(
                f"export(): unknown format {explicit!r}; pybosl2 writes "
                f"{', '.join(sorted({*FORMATS.values(), 'stla'}))}."
            )
        return name

    suffix = _suffix(path)
    if suffix in FORMATS:
        return FORMATS[suffix]
    if suffix in FORMATS_2D:
        # Not "unknown" and not a kernel's: this library writes SVG, from an outline. A solid has
        # no outline until something decides a view direction, which is `projection()`'s job and
        # not an exporter's to guess (SPEC B-5 refuses it on a field backend by the same logic).
        raise Bosl2ValueError(
            f"export(): {suffix} is a 2-D drawing format and this is a mesh. Write the outline "
            f"instead -- `path.export(...)` or `region.export(...)` -- or take a 2-D view of this "
            f"solid first with `projection()`, which needs the csg backend."
        )
    if suffix in _DELEGATED:
        raise Bosl2ValueError(
            f"export(): {_DELEGATED[suffix]} is a CAD kernel's own format, not one pybosl2 writes. "
            f"Export {', '.join(sorted(FORMATS))} here and convert, or drive the PythonSCAD app."
        )
    raise Bosl2ValueError(
        f"export(): cannot tell the format from {str(path)!r} -- use one of "
        f"{', '.join(sorted(FORMATS))}, or pass format= explicitly."
    )


def _suffix(path: "Path | str") -> str:
    """Return *path*'s lower-cased suffix, or ``""`` if it has none."""
    text = str(path).lower()
    return text[text.rfind(".") :] if "." in text else ""


def format_for_2d(path: "Path | str", explicit: str | None = None) -> str:
    """Return the 2-D writer name for *path*, or the *explicit* override (SPEC S-53).

    Args:
        path: the destination file; its suffix selects the format.
        explicit: a format name that overrides the suffix (``"svg"``).

    Returns:
        The writer name.

    Raises:
        Bosl2ValueError: If the format is unknown, is a mesh format (an outline has no thickness
            to mesh), or belongs to a CAD kernel this library does not carry.

    Examples:
        >>> format_for_2d("gear.svg")
        'svg'
        >>> format_for_2d("gear.out", explicit="svg")
        'svg'

    """
    names = sorted(set(FORMATS_2D.values()))
    if explicit is not None:
        name = explicit.lower().lstrip(".")
        if name not in set(FORMATS_2D.values()):
            raise Bosl2ValueError(f"export(): unknown 2-D format {explicit!r}; pybosl2 writes {', '.join(names)}.")
        return name

    suffix = _suffix(path)
    if suffix in FORMATS_2D:
        return FORMATS_2D[suffix]
    if suffix in FORMATS:
        raise Bosl2ValueError(
            f"export(): {suffix} is a mesh format and this is a 2-D outline, which has no "
            f"thickness to mesh. Extrude it first -- `.linear_extrude(height=...)` -- and export "
            f"that, or write {', '.join(sorted(FORMATS_2D))}."
        )
    if suffix in _DELEGATED:
        raise Bosl2ValueError(
            f"export(): {_DELEGATED[suffix]} is not a format pybosl2 writes -- nothing in the "
            f"dependency set can read one back, so a file written here could not be checked. "
            f"Write {', '.join(sorted(FORMATS_2D))}, which can, or drive the PythonSCAD app."
        )
    raise Bosl2ValueError(
        f"export(): cannot tell the 2-D format from {str(path)!r} -- use one of "
        f"{', '.join(sorted(FORMATS_2D))}, or pass file_format= explicitly."
    )


def _triangles(mesh: "VNF") -> "np.ndarray":
    """Return every face as a triangle, fanning any polygon with more than three corners."""
    vertices = np.asarray(mesh.vertices, dtype=float)
    tris: list[list[int]] = []
    for face in mesh.faces:
        for i in range(1, len(face) - 1):
            tris.append([face[0], face[i], face[i + 1]])
    if not tris:
        raise Bosl2ValueError("export(): the mesh has no faces to write.")
    return np.asarray(vertices[np.asarray(tris, dtype=int)], dtype=float)


def _normals(tris: "np.ndarray") -> "np.ndarray":
    """Return the unit normal of each triangle, derived from its winding."""
    edge1 = tris[:, 1] - tris[:, 0]
    edge2 = tris[:, 2] - tris[:, 0]
    normals = np.cross(edge1, edge2)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    return np.asarray(np.divide(normals, lengths, out=np.zeros_like(normals), where=lengths > 0), dtype=float)


def _write_stl_binary(mesh: "VNF", path: "Path") -> None:
    tris = _triangles(mesh)
    normals = _normals(tris)
    with path.open("wb") as handle:
        handle.write(b"pybosl2".ljust(80, b"\0"))
        handle.write(struct.pack("<I", len(tris)))
        for normal, tri in zip(normals, tris, strict=True):
            handle.write(struct.pack("<3f", *normal))
            for point in tri:
                handle.write(struct.pack("<3f", *point))
            handle.write(struct.pack("<H", 0))


def _write_stl_ascii(mesh: "VNF", path: "Path") -> None:
    tris = _triangles(mesh)
    normals = _normals(tris)
    lines = ["solid pybosl2"]
    for normal, tri in zip(normals, tris, strict=True):
        lines.append("  facet normal {:.6e} {:.6e} {:.6e}".format(*normal))
        lines.append("    outer loop")
        lines.extend("      vertex {:.6e} {:.6e} {:.6e}".format(*point) for point in tri)
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append("endsolid pybosl2\n")
    path.write_text("\n".join(lines))


def _write_obj(mesh: "VNF", path: "Path") -> None:
    lines = ["# written by pybosl2"]
    lines.extend("v {:.6f} {:.6f} {:.6f}".format(*point) for point in mesh.vertices)
    # OBJ indexes from 1
    lines.extend("f " + " ".join(str(i + 1) for i in face) for face in mesh.faces)
    path.write_text("\n".join(lines) + "\n")


def _write_off(mesh: "VNF", path: "Path") -> None:
    edges = sum(len(face) for face in mesh.faces)
    lines = ["OFF", f"{len(mesh.vertices)} {len(mesh.faces)} {edges}"]
    lines.extend("{:.6f} {:.6f} {:.6f}".format(*point) for point in mesh.vertices)
    lines.extend(f"{len(face)} " + " ".join(str(i) for i in face) for face in mesh.faces)
    path.write_text("\n".join(lines) + "\n")


def _write_ply(mesh: "VNF", path: "Path") -> None:
    lines = [
        "ply",
        "format ascii 1.0",
        "comment written by pybosl2",
        f"element vertex {len(mesh.vertices)}",
        "property float x",
        "property float y",
        "property float z",
        f"element face {len(mesh.faces)}",
        "property list uchar int vertex_index",
        "end_header",
    ]
    lines.extend("{:.6f} {:.6f} {:.6f}".format(*point) for point in mesh.vertices)
    lines.extend(f"{len(face)} " + " ".join(str(i) for i in face) for face in mesh.faces)
    path.write_text("\n".join(lines) + "\n")


_WRITERS = {
    "stl": _write_stl_binary,
    "stla": _write_stl_ascii,
    "obj": _write_obj,
    "off": _write_off,
    "ply": _write_ply,
}


def open_edges(mesh: "VNF") -> list[tuple[int, int]]:
    """Return the edges that fewer or more than two faces share.

    An empty list means the surface closes: every edge is walked once in each direction, which is
    what a slicer means by watertight.

    Args:
        mesh: the mesh to inspect.

    Returns:
        The offending vertex-index pairs, lowest-index-first, deduplicated.

    Examples:
        >>> from pybosl2 import Path2D
        >>> box = Path2D([[-5, -5], [5, -5], [5, 5], [-5, 5]], closed=True).linear_sweep(height=10)
        >>> open_edges(box.vnf)
        []

    """
    counts: dict[tuple[int, int], int] = {}
    for face in mesh.faces:
        for i, start in enumerate(face):
            end = face[(i + 1) % len(face)]
            key = (start, end) if start < end else (end, start)
            counts[key] = counts.get(key, 0) + 1
    return sorted(edge for edge, count in counts.items() if count != 2)


def _is_vnf(mesh: object) -> bool:
    """Return True if *mesh* is a VNF, importing it lazily to keep this module CAD-runtime free."""
    from pybosl2.vnf import VNF

    return isinstance(mesh, VNF)


def check_exportable(mesh: "VNF") -> None:
    """Raise if *mesh* is not a solid a slicer would accept (SPEC S-55).

    A mesh that is open or wound inside-out is a bug the caller wants to hear about here, not from
    their slicer an hour later: an inverted mesh exports cleanly on its own and then *adds*
    material wherever it is used to cut.

    Args:
        mesh: the mesh about to be written.

    Raises:
        Bosl2ValueError: If the mesh is empty, has open edges, or is wound inside out.

    """
    from pybosl2.vnf import VNF

    if not isinstance(mesh, VNF):
        # A shape is the natural thing to reach for here, because `Shape.export()` takes one.
        # Meshing it implicitly is the one thing this must not do: deciding when a field becomes
        # a mesh is the caller's call, not the exporter's (SPEC T3). So say what to call instead.
        raise Bosl2ValueError(
            f"export(): expected a VNF mesh, got {type(mesh).__name__}. Call `shape.export(path)` "
            f"to write a shape directly, or `shape.vnf()` to mesh it yourself first -- this "
            f"function will not mesh for you, because when a shape is meshed is your decision."
        )
    if not mesh.vertices or not mesh.faces:
        raise Bosl2ValueError("export(): the mesh is empty -- there is nothing to write.")
    holes = open_edges(mesh)
    if holes:
        raise Bosl2ValueError(
            f"export(): the mesh is not watertight -- {len(holes)} edge(s) are not shared by exactly "
            f"two faces, starting at {holes[0]}. Pass check=False to write it anyway (an open "
            f"surface is legal in STL, but no slicer will print it)."
        )
    if mesh.volume() < 0:
        raise Bosl2ValueError(
            "export(): the mesh is wound inside out (negative volume), so it would add material "
            "wherever it was used to cut. Fix the winding with VNF.reverse(), or pass check=False."
        )


def write_mesh(mesh: "VNF", path: "Path", *, file_format: str | None = None, check: bool = True) -> "Path":
    """Write *mesh* to *path* (SPEC S-53).

    Args:
        mesh: the mesh to write.
        path: the destination; its suffix picks the format unless *format* says otherwise.
        file_format: explicit format name, overriding the suffix. Spelled with the ``file_``
            prefix because ``format`` is a Python builtin.
        check: validate watertightness and winding first (SPEC S-55). ``False`` for a surface that
            is open on purpose.

    Returns:
        The path written, so the call can be chained or logged.

    Raises:
        Bosl2ValueError: If the format is unknown, or *check* is on and the mesh is not a solid.

    """
    name = format_for(path, file_format)
    if check:
        check_exportable(mesh)
    elif not _is_vnf(mesh):
        # `check=False` waives the *watertightness* checks, not the type -- without this the
        # wrong argument reached a writer and failed on a backend attribute instead.
        raise Bosl2ValueError(
            f"export(): expected a VNF mesh, got {type(mesh).__name__}. Call `shape.export(path)` "
            f"to write a shape directly, or `shape.vnf()` to mesh it yourself first."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    _WRITERS[name](mesh, path)
    return path


# -- Two dimensions: a drawing rather than a mesh (SPEC S-53, S-54) ----------------------------


def _number(value: float) -> str:
    """Format one coordinate: ten significant digits, no exponent noise, no negative zero."""
    if value == 0:
        return "0"
    return f"{value:.10g}"


def _check_rings(rings: "Sequence[Sequence[Sequence[float]]]") -> list[list[tuple[float, float]]]:
    """Return *rings* as plain float pairs, refusing anything that is not a drawable outline.

    Args:
        rings: one list of ``[x, y]`` points per closed outline.

    Returns:
        The same rings as ``(x, y)`` tuples.

    Raises:
        Bosl2ValueError: If there are no rings, a ring has fewer than three points, a point is
            not two finite numbers, or the whole drawing is flat.

    """
    cleaned: list[list[tuple[float, float]]] = []
    for index, ring in enumerate(rings):
        if len(ring) < 3:
            raise Bosl2ValueError(
                f"export(): outline {index} has {len(ring)} point(s); a ring needs at least three to enclose an area."
            )
        points: list[tuple[float, float]] = []
        for point in ring:
            if len(point) != 2 or not all(np.isfinite(float(c)) for c in point):
                raise Bosl2ValueError(
                    f"export(): outline {index} has the point {list(point)!r}; a 2-D drawing is "
                    f"written from finite [x, y] pairs. A 3-D path has no drawing -- project it "
                    f"first, or export a mesh."
                )
            points.append((float(point[0]), float(point[1])))
        cleaned.append(points)
    if not cleaned:
        raise Bosl2ValueError("export(): there are no outlines to write.")
    xs = [x for ring in cleaned for x, _y in ring]
    ys = [y for ring in cleaned for _x, y in ring]
    if max(xs) - min(xs) <= 0 or max(ys) - min(ys) <= 0:
        raise Bosl2ValueError(
            f"export(): the outline is flat -- it measures "
            f"{max(xs) - min(xs):g} x {max(ys) - min(ys):g}, so there is no area to draw."
        )
    return cleaned


def _write_svg(rings: list[list[tuple[float, float]]], path: "Path") -> None:
    """Write *rings* as one even-odd ``<path>``: 1 user unit = 1 mm, Y flipped to SVG's axis."""
    xs = [x for ring in rings for x, _y in ring]
    ys = [y for ring in rings for _x, y in ring]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    width, height = max_x - min_x, max_y - min_y
    # EVERY RING IN ONE ELEMENT, because `fill-rule` decides nesting WITHIN an element only: two
    # separate <path>s that nest are two shapes painted over each other, not a plate and its hole.
    # That is the same rule `pybosl2.svg` reads back by (`svg_element_groups`), from the other end.
    drawing = " ".join("M " + " L ".join(f"{_number(x)},{_number(-y)}" for x, y in ring) + " Z" for ring in rings)
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1"\n'
        f'     width="{_number(width)}mm" height="{_number(height)}mm"\n'
        f'     viewBox="{_number(min_x)} {_number(-max_y)} {_number(width)} {_number(height)}">\n'
        f'  <path d="{drawing}" fill-rule="evenodd" fill="#000000" stroke="none"/>\n'
        "</svg>\n"
    )


_WRITERS_2D = {"svg": _write_svg}


def write_outlines(
    rings: "Sequence[Sequence[Sequence[float]]]",
    path: "Path",
    *,
    file_format: str | None = None,
) -> "Path":
    """Write closed 2-D outlines to a drawing file (SPEC S-53, S-54).

    The 2-D half of the way out. What is written is what
    :meth:`~pybosl2.path2d.Path2D.polygon` would build: every ring is closed implicitly, and
    nesting is resolved by the even-odd rule, so an outline inside another is a hole. The file is
    in millimetres -- ``width``/``height`` carry the unit and one user unit is one mm, which is
    what a laser cutter or CAM tool reads a drawing's size from.

    Args:
        rings: one list of ``[x, y]`` points per closed outline.
        path: the destination; its suffix picks the format unless *file_format* says otherwise.
        file_format: explicit format name, overriding the suffix (``"svg"``).

    Returns:
        The path written, so the call can be chained or logged.

    Raises:
        Bosl2ValueError: If the format is unknown or is a mesh format, or the outlines are not
            drawable (empty, fewer than three points, non-finite, or flat).

    Examples:
        >>> import tempfile, pathlib
        >>> out = pathlib.Path(tempfile.mkdtemp()) / "square.svg"
        >>> written = write_outlines([[[0, 0], [10, 0], [10, 5], [0, 5]]], out)
        >>> "viewBox" in written.read_text()
        True

    """
    name = format_for_2d(path, file_format)
    drawable = _check_rings(rings)
    path.parent.mkdir(parents=True, exist_ok=True)
    _WRITERS_2D[name](drawable, path)
    return path
