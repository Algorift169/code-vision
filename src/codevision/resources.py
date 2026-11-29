from __future__ import annotations

import os
from pathlib import Path


def resource_root() -> Path:
    configured = os.environ.get("CODEVISION_RESOURCE_ROOT")
    if configured:
        root = Path(configured).expanduser().resolve()
        if root.is_dir():
            return root

    package_root = Path(__file__).resolve().parent
    candidates = (
        package_root.parent.parent / "resources",
        package_root / "resources",
        Path.cwd() / "resources",
    )
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    return candidates[0].resolve()


def resource_path(*parts: str) -> Path:
    return resource_root().joinpath(*parts)


__all__ = ["resource_root", "resource_path"]
