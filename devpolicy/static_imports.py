"""Shared AST import extraction, migrated from legacy architecture inspector."""
import ast
from pathlib import Path
from typing import Iterator

def module_name(path: Path, root: Path) -> str:
    parts = path.relative_to(root).with_suffix('').parts
    return '.'.join(parts[:-1] if parts[-1] == '__init__' else parts)



def imports(
    tree: ast.AST, module: str, package: bool, known: set[str]
) -> Iterator[tuple[int, str]]:
    """Resolve static imports, including relative and from-package imports."""
    parent = module.split('.') if package else module.split('.')[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                if node.level > len(parent):
                    yield node.lineno, '<invalid relative import>'
                    continue
                prefix = parent[:len(parent) - node.level + 1]
                base = '.'.join(prefix + ([node.module] if node.module else []))
            else:
                base = node.module or ''
            targets = [f'{base}.{alias.name}' for alias in node.names]
            if not all(target in known for target in targets):
                yield node.lineno, base
            for target in targets:
                if target in known:
                    yield node.lineno, target


