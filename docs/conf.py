#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Sphinx configuration of the documentation."""

from __future__ import annotations

from importlib.metadata import version as distribution_version

from docutils import nodes
from sphinx.addnodes import pending_xref
from sphinx.application import Sphinx
from sphinx.environment import BuildEnvironment

import stempeluhr

project = "automatische-stempeluhr"
author = "Thomas Harr"
project_copyright = f"2026, {author}"
release = distribution_version("automatische-stempeluhr")
version = release

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.intersphinx",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]
exclude_patterns = ["_build"]

autodoc_member_order = "bysource"
# Show the alias name instead of the mapping type behind it
autodoc_type_aliases = {"RawRecord": "stempeluhr.RawRecord"}

napoleon_google_docstring = True
napoleon_numpy_docstring = False

python_use_unqualified_type_names = True

intersphinx_mapping = {"python": ("https://docs.python.org/3", None)}

# The site is served below a sub-path of the host
html_baseurl = "https://xdevcloud.de/automatische-stempeluhr/"
html_theme = "furo"
html_title = f"{project} {release}"


def _resolve_public_name(
    app: Sphinx,
    env: BuildEnvironment,
    node: pending_xref,
    contnode: nodes.TextElement,
) -> nodes.reference | None:
    """Link a type annotation to the public name of a class.

    Annotations name classes bare or by their private module, but the reference
    documents every class as ``stempeluhr.<name>``. The link shows only the
    name.
    """
    target = node["reftarget"]
    name = target.rsplit(".", 1)[-1]
    is_ours = target == name or target.startswith("stempeluhr.")
    if node.get("refdomain") != "py" or not is_ours or name not in stempeluhr.__all__:
        return None
    return env.get_domain("py").resolve_xref(
        env,
        node["refdoc"],
        app.builder,
        "class",
        f"stempeluhr.{name}",
        node,
        nodes.Text(name),
    )


def _clean_signature(
    app: Sphinx,
    what: str,
    name: str,
    obj: object,
    options: object,
    signature: str | None,
    return_annotation: str | None,
) -> tuple[str, str | None] | None:
    """Repair what autodoc cannot render in a signature.

    The ``<factory>`` default of dataclasses is no valid Python, so Sphinx would
    split the annotations at every comma. A type alias inside another type is
    shown as the internal placeholder of ``autodoc_type_aliases``. The private
    ``TypeVar`` returned by the enum ``from_raw`` methods is replaced by the
    enum itself.
    """
    if signature is None:
        return None
    if return_annotation is not None and return_annotation.endswith("_E"):
        return_annotation = f"~{name.rsplit('.', 1)[0]}"
    signature = signature.replace("<factory>", "...")
    for alias in autodoc_type_aliases.values():
        signature = signature.replace(f"TypeAliasForwardRef('{alias}')", f"~{alias}")
    return signature, return_annotation


def setup(app: Sphinx) -> None:
    """Register the hooks of this configuration."""
    app.connect("autodoc-process-signature", _clean_signature)
    app.connect("missing-reference", _resolve_public_name)
