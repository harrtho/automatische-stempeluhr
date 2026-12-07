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

project = "automatische-stempeluhr"
author = "Thomas Harr"
project_copyright = f"2026, {author}"
release = distribution_version("automatische-stempeluhr")
version = release

extensions = ["sphinx.ext.intersphinx"]
exclude_patterns = ["_build"]

intersphinx_mapping = {"python": ("https://docs.python.org/3", None)}

# The site is served below a sub-path of the host
html_baseurl = "https://xdevcloud.de/automatische-stempeluhr/"
html_theme = "furo"
html_title = f"{project} {release}"
