#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Tests that the README copy of a documentation example does not drift.

The README shows ``net_working_time`` too. Only the example script is run, so
the code of both functions has to be the same; their docstrings may differ.
"""

from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "docs" / "examples" / "net_working_time.py"
README = ROOT / "README.md"
PYTHON_BLOCK = re.compile(r"^```python\n(.*?)^```$", re.MULTILINE | re.DOTALL)


def code_of(source: str, name: str) -> list[str]:
    """Describe a function of some source code without its docstring.

    Args:
        source: Python source code.
        name: Name of the function.

    Returns:
        The syntax tree of every function of this name, as text.
    """
    found = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            if ast.get_docstring(node) is not None:
                del node.body[0]
            found.append(ast.dump(node))
    return found


class ReadmeRecipeTest(unittest.TestCase):
    """Compare the README with the tested example."""

    def test_net_working_time_matches_the_example(self) -> None:
        """The README holds one copy with the code of the example."""
        example = code_of(EXAMPLE.read_text(encoding="utf-8"), "net_working_time")
        readme = [
            function
            for block in PYTHON_BLOCK.findall(README.read_text(encoding="utf-8"))
            for function in code_of(block, "net_working_time")
        ]
        self.assertEqual(len(example), 1)
        self.assertEqual(readme, example)


if __name__ == "__main__":
    unittest.main()
