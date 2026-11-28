"""The layer rule of ADR-0010, checked by parsing the source with `ast`.

domain and application must not import UI, OS or I/O modules, nor the infrastructure
or ui layers, and must not call the built-in open(). This catches the common
mistakes, not every way to reach the file system, so code review still matters.
"""

import ast
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "focustimer"
FORBIDDEN = {"tkinter", "winsound", "ctypes", "os", "pathlib", "tempfile", "io", "shutil",
             "focustimer.infrastructure", "focustimer.ui"}
PURE_LAYERS = ("domain", "application")


def module_name(path: Path) -> str:
    parts = path.relative_to(PACKAGE.parent).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def imported_modules(tree: ast.AST, module: str, is_package: bool):
    """Absolute names of every module imported in the tree, with their line numbers."""
    package = module if is_package else module.rpartition(".")[0]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, node.lineno
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[:len(base) - (node.level - 1)]
                name = ".".join(base + ([node.module] if node.module else []))
            else:
                name = node.module
            yield name, node.lineno
            for alias in node.names:  # from focustimer import ui
                yield f"{name}.{alias.name}", node.lineno


def is_forbidden(name: str) -> bool:
    return any(name == f or name.startswith(f + ".") for f in FORBIDDEN)


def violations(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = []
    for name, line in imported_modules(tree, module_name(path), path.name == "__init__.py"):
        if is_forbidden(name):
            found.append(f"line {line}: imports {name}")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
            found.append(f"line {node.lineno}: calls open()")
    return found


class LayerTests(unittest.TestCase):
    def test_domain_and_application_have_no_ui_os_or_io(self):
        files = [p for layer in PURE_LAYERS for p in sorted((PACKAGE / layer).glob("*.py"))]
        self.assertGreater(len(files), 5)
        for path in files:
            with self.subTest(module=module_name(path)):
                self.assertEqual(violations(path), [])

    def test_the_check_finds_forbidden_imports_and_open(self):
        source = ("import os.path\nfrom pathlib import Path\nfrom ..infrastructure import paths\n"
                  "from focustimer import ui\nopen('x')\n")
        tree = ast.parse(source)
        names = [n for n, _ in imported_modules(tree, "focustimer.domain.x", False)]
        self.assertEqual([n for n in names if is_forbidden(n)],
                         ["os.path", "pathlib", "pathlib.Path", "focustimer.infrastructure",
                          "focustimer.infrastructure.paths", "focustimer.ui"])
        self.assertFalse(is_forbidden("osmosis"))
        self.assertFalse(is_forbidden("focustimer.domain.settings"))


if __name__ == "__main__":
    unittest.main()
