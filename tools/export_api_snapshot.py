"""Export ``pulseui``'s public surface as a machine-readable naming baseline.

``pulseui`` (PyQt5, GPL-3.0-or-later) is the naming authority for its MIT /
PySide6 sibling ``pulse-widgets``: class names, method names, enum members and
module-level helpers are decided here first, then mirrored there. This script
freezes that surface into ``docs/api_snapshot.json`` so the sibling can measure
coverage against it without importing any Qt binding.

Static analysis only (``ast``), so it runs without PyQt5 installed.

Usage::

    python tools/export_api_snapshot.py            # write docs/api_snapshot.json
    python tools/export_api_snapshot.py --check    # fail if the file is stale
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import sys
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "pulseui"
OUTPUT = ROOT / "docs" / "api_snapshot.json"
SCHEMA = 1


@dataclass
class Module:
    key: str
    path: str
    names: set[str] = field(default_factory=set)
    classes: dict[str, dict] = field(default_factory=dict)
    functions: list[str] = field(default_factory=list)
    star_imports: list[str] = field(default_factory=list)
    explicit_imports: list[str] = field(default_factory=list)
    all_names: list[str] | None = None


def module_key(path: pathlib.Path) -> str:
    parts = list(path.relative_to(PACKAGE).parts)
    parts[-1] = parts[-1][:-3]
    if parts[-1] == "__init__":
        parts.pop()
    return "/".join(parts)


def resolve_target(current: str, level: int, module: str | None) -> str:
    """Resolve ``from ..x import *`` inside module ``current``."""
    base = current.split("/") if current else []
    if current:
        base = base[: len(base) - (level - 1)]
    else:
        base = []
    parts = [p for p in base if p]
    if module:
        parts.extend(module.split("."))
    return "/".join(parts)


def method_names(node: ast.ClassDef) -> list[str]:
    members: list[str] = []
    for child in node.body:
        if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
            members.append(child.name)
        elif isinstance(child, ast.Assign):
            for target in child.targets:
                if isinstance(target, ast.Name):
                    members.append(target.id)
        elif isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name):
            members.append(child.target.id)
    return sorted({m for m in members if not m.startswith("_")})


def dict_literal_keys(node: ast.AST) -> list[str] | None:
    value = getattr(node, "value", None)
    if not isinstance(value, ast.Dict):
        return None
    keys: list[str] = []
    for element in value.keys:
        if isinstance(element, ast.Constant) and isinstance(element.value, str):
            keys.append(element.value)
    return keys


def literal_all(node: ast.Assign | ast.AnnAssign, dict_keys: dict[str, list[str]]) -> list[str] | None:
    value = node.value
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
        # `__all__ = list(_EXPORTS)` / `tuple(...)` / `sorted(...)`: lazy exports
        for arg in value.args:
            if isinstance(arg, ast.Name) and arg.id in dict_keys:
                return dict_keys[arg.id]
    if not isinstance(value, ast.List | ast.Tuple):
        return None
    items: list[str] = []
    for element in value.elts:
        if isinstance(element, ast.Constant) and isinstance(element.value, str):
            items.append(element.value)
    return items


def parse_module(path: pathlib.Path) -> Module:
    key = module_key(path)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    mod = Module(key=key, path=str(path.relative_to(PACKAGE).as_posix()))

    # Some subpackage __init__ files publish names through a ``_EXPORTS`` dict
    # plus a module-level ``__getattr__`` (lazy import, to dodge package cycles).
    dict_keys: dict[str, list[str]] = {}
    lazy = False
    for node in tree.body:
        if isinstance(node, ast.Assign | ast.AnnAssign):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name):
                keys = dict_literal_keys(node)
                if keys:
                    dict_keys[target.id] = keys
        elif isinstance(node, ast.FunctionDef) and node.name == "__getattr__":
            lazy = True

    for var, keys in dict_keys.items():
        if lazy and var.startswith("_"):
            mod.names.update(keys)

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            if not node.name.startswith("_"):
                mod.names.add(node.name)
                mod.classes[node.name] = {"methods": method_names(node)}
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            if not node.name.startswith("_"):
                mod.names.add(node.name)
                mod.functions.append(node.name)
        elif isinstance(node, ast.Assign | ast.AnnAssign):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name) and target.id == "__all__":
                mod.all_names = literal_all(node, dict_keys)
            elif isinstance(target, ast.Name) and not target.id.startswith("_"):
                mod.names.add(target.id)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                continue
            target = resolve_target(key, node.level, node.module)
            if any(a.name == "*" for a in node.names):
                mod.star_imports.append(target)
            else:
                imported = [a.name for a in node.names if a.name != "*"]
                mod.explicit_imports.extend(imported)
                mod.names.update(imported)
    return mod


def exported(mod: Module, modules: dict[str, Module]) -> set[str]:
    if mod.all_names:
        return set(mod.all_names)
    return set(mod.names)


def expand_star_imports(modules: dict[str, Module]) -> None:
    changed = True
    rounds = 0
    while changed and rounds < 32:
        changed = False
        rounds += 1
        for mod in modules.values():
            for target in mod.star_imports:
                source = modules.get(target)
                if source is None:
                    continue
                for name in exported(source, modules):
                    if name not in mod.names:
                        mod.names.add(name)
                        changed = True


def build() -> dict:
    modules = {
        (key := module_key(path)): parse_module(path)
        for path in sorted(PACKAGE.rglob("*.py"))
    }
    expand_star_imports(modules)

    root = modules.get("", Module(key="", path="__init__.py"))
    root_names = sorted(exported(root, modules))
    classes = {}
    functions = {}
    for key, mod in modules.items():
        for name, info in mod.classes.items():
            entry = classes.setdefault(name, {"module": mod.path, "methods": info["methods"]})
            entry["methods"] = sorted(set(entry["methods"]) | set(info["methods"]))
        for name in mod.functions:
            functions.setdefault(name, mod.path)

    version = "unknown"
    init_file = PACKAGE / "__init__.py"
    for node in ast.parse(init_file.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "__version__":
            if isinstance(node.value, ast.Constant):
                version = node.value.value

    return {
        "schema": SCHEMA,
        "package": "pulseui",
        "version": version,
        "modules": len(modules),
        "root_names": root_names,
        "root_classes": sorted(n for n in root_names if n in classes),
        "root_functions": sorted(n for n in root_names if n in functions),
        "classes": dict(sorted(classes.items())),
        "functions": dict(sorted(functions.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(OUTPUT))
    parser.add_argument("--check", action="store_true", help="only verify the file is up to date")
    args = parser.parse_args()

    snapshot = build()
    target = pathlib.Path(args.output)
    rendered = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"

    if args.check:
        current = target.read_text(encoding="utf-8") if target.exists() else ""
        if current != rendered:
            print(f"STALE: {target} does not match the current pulseui surface")
            return 1
        print(f"up to date: {target}")
        return 0

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered, encoding="utf-8", newline="\n")
    print(
        f"wrote {target}  (pulseui {snapshot['version']}, "
        f"{snapshot['modules']} modules, {len(snapshot['root_names'])} root names, "
        f"{len(snapshot['classes'])} classes)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
