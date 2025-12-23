from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4


@dataclass(frozen=True)
class StoragePaths:
    root: Path
    uploads: Path
    generated: Path


def get_storage_paths(base_dir: Path) -> StoragePaths:
    root = base_dir
    uploads = root / "uploads"
    generated = root / "generated"
    uploads.mkdir(parents=True, exist_ok=True)
    generated.mkdir(parents=True, exist_ok=True)
    return StoragePaths(root=root, uploads=uploads, generated=generated)


def new_id() -> str:
    return uuid4().hex

