# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

# LibFile: pybosl2/docs/_ext/pybosl2_example.py
#    Sphinx extension providing a ``.. pybosl2-example::`` directive: the directive's content is a
#    short pybosl2-using Python snippet ending in ``<obj>.show()`` (the same convention as a real
#    PythonSCAD python-mode file). At build time it is prepended with a standard preamble (repo
#    root on sys.path, common pybosl2 imports) and rendered with the *real* PythonSCAD binary, and
#    the generated docs show, side by side: the snippet's source, an interactive 3-D STL viewer,
#    and a download link to the exported STL mesh. This is the same "show the code, show
#    what it actually builds" idea as matplotlib's ``.. plot::`` and openscad-docsgen's
#    ``Example:`` blocks that the parent repo's docs/ (for the .scad files) already use.
#
#    The STL export reuses pybosl2/tests/render_stl.py's render_stl_script() -- the same subprocess
#    /skip-gracefully plumbing the test suites rely on, not a reimplementation.
#
#    Exported STLs are cached in docs/_stl/, keyed by a hash of the snippet, so unchanged examples
#    are not re-rendered. If no PythonSCAD binary is available (or a render fails, e.g. a 2-D
#    example that cannot export to STL), the directive degrades gracefully -- it emits a build
#    warning and still shows the source, just without the STL viewer, rather than failing the
#    whole ``make html``.
#
# FileGroup: pybosl2

from __future__ import annotations

import functools
import hashlib
import posixpath
import subprocess
import sys
from pathlib import Path

from docutils import nodes
from docutils.parsers.rst import Directive
from sphinx.util import logging

_DOCS_DIR = Path(__file__).resolve().parent.parent
# Exported meshes live under _extra/_stl/ so that html_extra_path=["_extra"] copies the whole
# _stl/ subdir (not just its flattened contents) to the output root, keeping the ``_stl/<hash>.stl``
# URIs the viewer and download links use valid.
_STL_DIR = _DOCS_DIR / "_extra" / "_stl"

# docs/_ext -> docs -> repo root.
_REPO_ROOT = _DOCS_DIR.parent
sys.path.insert(0, str(_REPO_ROOT / "tests"))

from render_stl import find_pythonscad_binary, render_stl_script  # noqa: E402

try:
    from stl_viewer import stl_viewer_html
except ImportError:
    from docs._ext.stl_viewer import stl_viewer_html

_logger = logging.getLogger(__name__)

# Prepended to every snippet: put the repo root on sys.path and import the common pybosl2 names, so
# examples can be terse (`s3.cuboid(...)`, `Path2D(...)`, `Bezier(...)`) and mirror how the toolkit
# is actually used.
_PREAMBLE = (
    "import sys, math, site, os, traceback\n"
    f"sys.path.insert(0, {str(_REPO_ROOT)!r})\n"
    # AppImage Python may not see system site-packages; add them explicitly
    "for p in site.getsitepackages():\n"
    "    if p not in sys.path:\n"
    "        sys.path.append(p)\n"
    # Also add user site-packages (where pip install --user puts numpy/shapely in CI)
    "usp = site.getusersitepackages()\n"
    "if os.path.isdir(usp) and usp not in sys.path:\n"
    "    sys.path.insert(0, usp)\n"
    # In CI (GitHub Actions), pythonLocation points to the host Python's root;
    # the AppImage Python may be a different installation and not see those packages.
    "host_sp = os.environ.get('pythonLocation', '')\n"
    "if host_sp:\n"
    "    for entry in os.listdir(os.path.join(host_sp, 'lib')):\n"
    "        if entry.startswith('python3.'):\n"
    "            sp = os.path.join(host_sp, 'lib', entry, 'site-packages')\n"
    "            if os.path.isdir(sp) and sp not in sys.path:\n"
    "                sys.path.insert(0, sp)\n"
    "import numpy as np\n"
    "\n"
    "try:\n"
)

_POSTAMBLE = (
    "except Exception as e:\n"
    '    print("An error occurred during model generation:")\n'
    "    # This prints the complete, standard Python error trace\n"
    "    traceback.print_exc()\n"
)


@functools.cache
def colour_spellings() -> tuple[str, ...]:
    """Return every way an example can set a colour, read off the colour API itself.

    The cached-mesh key (see `_render_stl`) has to change for a snippet whose *output* changed,
    which for the colour export means exactly the snippets that set a colour. **Listing the
    spellings by hand is what went wrong:** the list held `.color(` and `color_this(` while
    `hsv`, `hsl`, `recolor`, `highlight`, `ghost` and `rainbow` colour a shape just as much. Both
    examples on `docs/foundational/color.rst` colour by `hsv()` and `rainbow()`, so neither key
    changed, the grey meshes cached before the colour export were already on disk, and the page
    shipped them -- 7 of the 690 committed meshes carried a colour at all. Reading the names off
    :class:`~pybosl2.color.Colorable` means a colour method added later joins this list by
    existing rather than by somebody remembering.

    Returns:
        The call fragments to look for in a snippet, as they appear in source: ``".hsv("``,
        ``"rainbow("`` and so on.

    """
    from pybosl2 import color as colour_module
    from pybosl2.color import Colorable

    methods = {f".{name}(" for name, member in vars(Colorable).items() if not name.startswith("_") and callable(member)}
    functions = {f"{name}(" for name in ("rainbow", "rainbow_colors") if callable(getattr(colour_module, name, None))}
    return tuple(sorted(methods | functions))


class Bosl2ExampleDirective(Directive):
    """``.. pythonscad-example::`` -- render a pybosl2 snippet to an interactive STL viewer. See module docstring."""

    has_content = True

    def run(self) -> list[nodes.Node]:
        code_str = "\n".join(self.content)
        lines = code_str.splitlines()
        indented_str = "\n".join(f"    {line}" if line else "" for line in lines)

        script = _PREAMBLE + indented_str + "\n" + _POSTAMBLE

        out: list[nodes.Node] = []
        code_node = nodes.literal_block(code_str, code_str)
        code_node["language"] = "python"
        out.append(code_node)

        # Show interactive 3-D STL viewer; if no STL (e.g. 2-D object), show source only.
        stl_rel_path = self._render_stl(script, code_str)
        if stl_rel_path is not None:
            env = getattr(self.state.document.settings, "env", None)
            doc_dir = posixpath.dirname(env.docname) if env and hasattr(env, "docname") else ""
            stl_uri = posixpath.relpath(stl_rel_path, doc_dir) if doc_dir else stl_rel_path
            out.append(nodes.raw("", stl_viewer_html(stl_uri), format="html"))
            para = nodes.paragraph()
            para += nodes.reference("", "⬇ Download STL mesh", refuri=stl_uri)
            out.append(para)
        return out

    def _render_stl(self, script: str, code: str) -> str | None:
        # The cache key has to change for a snippet whose *output* changed, and only for those.
        # The colour export (`prefer_color` below) is byte-for-byte identical to the old plain
        # one for anything that never sets a colour -- verified in
        # tests/test_colored_stl_export.py -- so tagging every snippet would rename all 690
        # cached meshes for unchanged content. Tagging only the ones that set a colour renames
        # exactly the ones that now render differently.
        tag = "stl-color" if any(spelling in code for spelling in colour_spellings()) else "stl"
        digest = hashlib.sha256(f"{tag}\n{code}".encode()).hexdigest()[:16]
        out_stl = _STL_DIR / f"{digest}.stl"
        if out_stl.is_file():
            return f"_stl/{out_stl.name}"
        if find_pythonscad_binary() is None:
            _logger.info("pybosl2-example: no PythonSCAD binary found, skipping STL render")
            return None
        _STL_DIR.mkdir(exist_ok=True)
        try:
            # `prefer_color` exports via 3MF and rewrites it as a colour STL, so an example
            # that sets `.color()` renders in that colour instead of the viewer's default. It
            # falls back to the plain export on its own, so nothing here has to handle that.
            result = render_stl_script(script, out_stl, timeout=300.0, export_format="binstl", prefer_color=True)
        except subprocess.TimeoutExpired:
            _logger.warning(f"pybosl2-example: STL export timed out after 300s for:\n{code[:200]}")
            return None
        except Exception as exc:
            _logger.error(f"pybosl2-example: unexpected error rendering STL: {exc}\ncode:\n{code[:300]}")
            return None
        if not result.ok:
            _logger.warning(
                f"pybosl2-example STL render FAILED: {result.error}\n"
                f"--- code ---\n{code}\n"
                f"--- stderr ---\n{result.stderr}\n"
                f"---"
            )
            return None
        return f"_stl/{out_stl.name}"


def setup(app) -> dict:
    # Registered as ``pythonscad-example`` to match the name the pybosl2 docstrings (and pysolidfive's
    # docs) already use; ``pybosl2-example`` is kept as an alias.
    app.add_directive("pythonscad-example", Bosl2ExampleDirective)
    app.add_directive("pybosl2-example", Bosl2ExampleDirective)
    return {"version": "0.1", "parallel_read_safe": True, "parallel_write_safe": True}
