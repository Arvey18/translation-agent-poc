from __future__ import annotations

from pathlib import Path
from typing import Any


def read_file(local_repo_path: str, file_path: str) -> dict[str, Any]:
    """Read a file's raw text content from the local working tree.

    Returns raw text, not parsed - Git Agent stays domain-agnostic and doesn't
    assume JSON or any other format. Callers that need structured data parse the
    content themselves.
    """
    target = Path(local_repo_path).resolve() / file_path
    if not target.exists():
        return {"ok": True, "file": file_path, "exists": False, "content": None}
    content = target.read_text(encoding="utf-8")
    return {"ok": True, "file": file_path, "exists": True, "content": content}


__all__ = ["read_file"]
