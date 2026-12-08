# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""A built page says which build it is, and a coloured example renders coloured (SPEC DOC-1, DOC-6).

These docs are published twice from one source: `.github/workflows/docs.yml` builds `main` into
`/dev/`, and `release-docs.yml` publishes a tagged build at the site root and under `/v<version>/`.
**Nothing on the page said which**, so a reader arriving from a search result could not tell
whether the behaviour described was released.

**The marker existed and had never once rendered.** `docs/_templates/sidebar_header.html` held a
version line and a JS banner keyed on `/dev/` appearing in the URL, and it was dead twice over:
`templates_path` was `[]`, so Sphinx never loaded the directory, and a template cannot read a
`conf.py` global anyway -- only `html_context` is in its namespace. Measured on the build: the
string `version-banner` appeared in **0 of the 156 built pages**. The file is gone; a `base.html`
override of the theme's own `announce` block carries the banner, and `html_title` carries the
quieter half in the header strip -- `pybosl2 0.8.0` on a release, `pybosl2 DEV` here.

The default channel is **dev**, not release. A build nobody labelled is somebody's working tree,
and the failure worth preventing is a dev build passing itself off as released -- so only
`release-docs.yml`, which builds from a tag, sets `PYBOSL2_DOCS_CHANNEL=release`.

**The second half of this file is the colour examples, which were grey**, and the cause is the
same kind of thing: a list of spellings written out by hand. The cached-mesh key in
`docs/_ext/pybosl2_example.py` tags a snippet as coloured so that the colour export renames only
the meshes whose output changed -- and the tag matched `.color(` and `color_this(` while `hsv`,
`hsl`, `recolor`, `highlight`, `ghost` and `rainbow` colour a shape just as much. Both examples on
`docs/foundational/color.rst` colour by `hsv()` and `rainbow()`, so neither key changed, the grey
meshes cached before the colour export were still on disk, and `_render_stl` returned them without
re-rendering. **7 of the 690 committed meshes carried a colour at all.** The cache is committed, so
CI shipped the same grey files. The spellings are read off :class:`~pybosl2.color.Colorable` now,
which means a colour method added later joins the list by existing.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CONF = DOCS / "conf.py"
BASE_TEMPLATE = DOCS / "_templates" / "base.html"
STL_CACHE = DOCS / "_extra" / "_stl"

sys.path.insert(0, str(ROOT))


def _conf(channel: str | None) -> dict[str, object]:
    """Execute `docs/conf.py` with *channel* in the environment and return its namespace.

    Args:
        channel: The ``PYBOSL2_DOCS_CHANNEL`` value, or None to leave it unset.

    Returns:
        The module namespace `conf.py` built, which is what Sphinx reads its settings from.

    """
    namespace: dict[str, object] = {"__file__": str(CONF), "__name__": "conf"}
    previous = os.environ.get("PYBOSL2_DOCS_CHANNEL")
    if channel is None:
        os.environ.pop("PYBOSL2_DOCS_CHANNEL", None)
    else:
        os.environ["PYBOSL2_DOCS_CHANNEL"] = channel
    try:
        exec(compile(CONF.read_text(), str(CONF), "exec"), namespace)
    finally:
        if previous is None:
            os.environ.pop("PYBOSL2_DOCS_CHANNEL", None)
        else:
            os.environ["PYBOSL2_DOCS_CHANNEL"] = previous
    return namespace


def test_the_release_build_names_the_version_in_its_title() -> None:
    """What a reader of the published docs should see: which release this is."""
    conf = _conf("release")
    assert conf["docs_channel"] == "release"
    assert conf["html_title"] == f"pybosl2 {conf['release']}"
    assert "DEV" not in str(conf["html_title"])


@pytest.mark.parametrize("channel", [None, "dev", "", "DEV", "nonsense"])
def test_anything_not_labelled_a_release_says_dev(channel: str | None) -> None:
    """The default leans the safe way: only an explicit `release` claims to be one.

    An unlabelled build is somebody's working tree, and a dev build wearing a version number is
    the failure that matters.
    """
    conf = _conf(channel)
    assert conf["docs_channel"] == "dev"
    assert conf["html_title"] == "pybosl2 DEV"


def test_the_template_directory_is_actually_loaded() -> None:
    """The defect itself: an override in a directory Sphinx never reads is not an override."""
    conf = _conf("dev")
    assert "_templates" in conf["templates_path"], conf["templates_path"]
    assert BASE_TEMPLATE.is_file(), f"{BASE_TEMPLATE} is what the banner lives in"


def test_the_channel_reaches_the_template_namespace() -> None:
    """The other half of why the old template could not have worked: a global is not context."""
    for channel in ("dev", "release"):
        conf = _conf(channel)
        context = conf["html_context"]
        assert isinstance(context, dict)
        assert context["docs_channel"] == channel


def test_the_banner_override_extends_the_theme_rather_than_replacing_it() -> None:
    """A `base.html` that does not inherit would throw the whole page layout away."""
    text = BASE_TEMPLATE.read_text()
    assert '{% extends "!base.html" %}' in text, "the `!` is what reaches the theme's own base.html"
    assert "{% block announce %}" in text
    # Conditional, so a release build emits nothing and the theme's `{% if self.announce() %}`
    # drops the banner element entirely rather than rendering an empty bar.
    assert 'docs_channel != "release"' in text
    assert "DEV DOCS" in text


def test_the_release_build_grows_no_empty_banner() -> None:
    """The trap in the override, which nearly shipped: whitespace is truthy.

    The theme wraps the block in `{% if self.announce() %}` and that tests the *rendered string*,
    so a block that renders a newline and some indentation on a release build still produces
    `<aside class="md-banner">` -- an empty bar across the top of every released page. Measured
    before the `{%- -%}` markers: 156 of 156 release pages carried one. The block has to render to
    exactly the empty string.
    """
    jinja2 = pytest.importorskip("jinja2", reason="docs extras not installed")
    inner = re.search(r"\{% block announce %\}(.*?)\{% endblock %\}", BASE_TEMPLATE.read_text(), re.S)
    assert inner, "no announce block to check"
    template = jinja2.Template(inner.group(1))
    assert template.render(docs_channel="release", release="0.0.0") == ""
    assert "DEV DOCS" in template.render(docs_channel="dev", release="0.0.0")


def test_the_whitespace_control_is_still_written_down() -> None:
    """The structural half, so the check survives a run without the docs extras installed."""
    text = BASE_TEMPLATE.read_text()
    assert "{% block announce %}{%- if" in text, "the block must not emit whitespace before the test"
    assert "{%- endif -%}{% endblock %}" in text, "nor after it"


def test_the_dead_template_is_gone() -> None:
    """It had never rendered, and leaving it would leave something that looks like the answer."""
    assert not (DOCS / "_templates" / "sidebar_header.html").exists()


@pytest.mark.parametrize(
    ("workflow", "expected"),
    [("docs.yml", "dev"), ("release-docs.yml", "release")],
)
def test_each_workflow_says_which_channel_it_builds(workflow: str, expected: str) -> None:
    """The dev value is the default, but a workflow that relies on a default is one edit from wrong.

    Read as text rather than parsed: `pyyaml` is not a test dependency of this project, and one
    step's `env:` block is not worth making it one.
    """
    text = (ROOT / ".github" / "workflows" / workflow).read_text()
    marker = "- name: Build HTML"
    assert text.count(marker) == 1, f"{workflow}: expected exactly one {marker!r}"
    step = text.split(marker, 1)[1]
    # The step ends where the next one begins.
    step = step.split("\n      - name:", 1)[0]
    assert f"PYBOSL2_DOCS_CHANNEL: {expected}" in step, (
        f"{workflow}'s Build HTML step does not set PYBOSL2_DOCS_CHANNEL={expected}:\n{step}"
    )


# --- the colour examples -------------------------------------------------------------------


def _spellings() -> tuple[str, ...]:
    """Return the colour-call fragments the cached-mesh key looks for.

    The Sphinx extension pulls in docutils, which the lean `.[test]` job does not install, so the
    import is guarded the way `test_docs_links.py` guards its own.
    """
    pytest.importorskip("docutils", reason="docs extras not installed")
    from docs._ext.pybosl2_example import colour_spellings

    return colour_spellings()


def test_every_way_to_set_a_colour_counts_as_setting_one() -> None:
    """Derived from `Colorable`, so the next colour method joins the list by existing."""
    from pybosl2.color import Colorable

    spellings = _spellings()
    missing = [
        name
        for name, member in vars(Colorable).items()
        if not name.startswith("_") and callable(member) and f".{name}(" not in spellings
    ]
    assert not missing, f"these colour methods would not mark an example as coloured: {missing}"
    assert "rainbow(" in spellings, "rainbow() colours a list of parts and is not a method"


@pytest.mark.parametrize(
    "snippet",
    [
        "cuboid([20, 20, 4]).hsv(40, 0.8, 0.95).show()",
        "reduce(lambda a, b: a | b, rainbow(parts)).show()",
        "cuboid([1, 1, 1]).recolor('red').show()",
        "cuboid([1, 1, 1]).highlight().show()",
        "cuboid([1, 1, 1]).ghost().show()",
        "cuboid([1, 1, 1]).hsl(10, 0.5, 0.5).show()",
        "cuboid([1, 1, 1]).color('red').show()",
    ],
)
def test_a_coloured_snippet_is_recognised_whatever_it_colours_with(snippet: str) -> None:
    """The regression: the two examples on the colour page use the two spellings that were missed."""
    assert any(spelling in snippet for spelling in _spellings()), snippet


@pytest.mark.parametrize(
    "snippet",
    [
        "cuboid([20, 20, 4]).show()",
        "cyl(height=10, radius=4).up(3).show()",
        "# a comment mentioning colour and color in prose\ncuboid([1, 1, 1]).show()",
    ],
)
def test_a_plain_snippet_is_not_recognised_as_coloured(snippet: str) -> None:
    """The control. Tagging everything would rename all 690 cached meshes for unchanged content."""
    assert not any(spelling in snippet for spelling in _spellings()), snippet


def test_the_colour_examples_ship_a_coloured_mesh() -> None:
    """End to end, on the committed cache: the page's own examples are no longer grey.

    The cache is committed, so this is a check on what the docs actually publish rather than on
    what a build would do if it ran. Every example on the colour page sets a colour, so every
    mesh those examples resolve to has to carry the Materialise `COLOR=` header that
    `_static/stl_viewer.js` reads through `STLLoader`'s `hasColors`.
    """
    import hashlib

    page = (DOCS / "foundational" / "color.rst").read_text()
    blocks = re.findall(r"\.\. pythonscad-example::\n\n((?:[ \t]+.*\n|\n)+)", page)
    assert blocks, "the colour page has no examples, so this test proves nothing"
    missing: list[str] = []
    for block in blocks:
        lines = block.rstrip("\n").split("\n")
        while lines and not lines[-1].strip():
            lines.pop()
        indent = min(len(line) - len(line.lstrip()) for line in lines if line.strip())
        code = "\n".join(line[indent:] if line.strip() else "" for line in lines)
        assert any(spelling in code for spelling in _spellings()), code
        digest = hashlib.sha256(f"stl-color\n{code}".encode()).hexdigest()[:16]
        mesh = STL_CACHE / f"{digest}.stl"
        if not mesh.is_file():
            missing.append(f"{digest}.stl not rendered")
        elif b"COLOR=" not in mesh.read_bytes()[:80]:
            missing.append(f"{digest}.stl has no COLOR= header")
    assert not missing, f"the colour page's meshes are not coloured: {missing}"
