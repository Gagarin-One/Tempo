"""Prevent request handlers and forms from leaking into the booking core."""

import ast
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).parent


class DependencyTests(TestCase):
    def test_domain_and_services_do_not_depend_on_http(self):
        for path in [
            ROOT / f"{name}.py" for name in ("slots", "models", "queries", "webhooks")
        ] + list((ROOT / "services").glob("*.py")):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [entry.name for entry in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [
                        ".".join(filter(None, [node.module, entry.name]))
                        for entry in node.names
                    ]
                else:
                    continue
                for name in names:
                    with self.subTest(
                        path=path.name, line=node.lineno, dependency=name
                    ):
                        self.assertTrue(
                            {
                                "views",
                                "http",
                                "forms",
                                "shortcuts",
                                "management",
                            }.isdisjoint(name.split("."))
                        )
