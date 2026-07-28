from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git_allow_failure


def _flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    # Build dotted key paths (for example: user.profile.name) mapped to their leaf value.
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for k, v in value.items():
            next_prefix = f"{prefix}.{k}" if prefix else str(k)
            result.update(_flatten(v, next_prefix))
        return result
    return {prefix: value} if prefix else {}


def _read_json_at_ref(repo_path: Path, auth: GitAuth, ref: str, file_path: str) -> dict[str, Any] | None:
    """Return parsed JSON object at ref:file_path, or None if it doesn't exist/parse there."""
    result = run_git_allow_failure(repo_path, auth, "show", f"{ref}:{file_path}")
    if result.returncode != 0:
        return None
    try:
        parsed = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def diff_translation_file_keys(
    local_repo_path: str,
    source_ref: str,
    target_ref: str,
    file_path: str,
    auth: GitAuth | None = None,
) -> dict[str, Any]:
    """Key-level diff of one translation JSON file between two refs (new/removed/modified keys)."""
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()

    source_json = _read_json_at_ref(repo_path, auth, source_ref, file_path)
    target_json = _read_json_at_ref(repo_path, auth, target_ref, file_path)

    source_flat = _flatten(source_json) if source_json else {}
    target_flat = _flatten(target_json) if target_json else {}

    source_keys = set(source_flat)
    target_keys = set(target_flat)
    common_keys = source_keys & target_keys

    new_keys = sorted(target_keys - source_keys)
    removed_keys = sorted(source_keys - target_keys)
    modified_keys = sorted(k for k in common_keys if source_flat[k] != target_flat[k])
    unchanged_key_count = sum(1 for k in common_keys if source_flat[k] == target_flat[k])

    return {
        "ok": True,
        "file": file_path,
        "file_exists_in_source": source_json is not None,
        "file_exists_in_target": target_json is not None,
        "new_keys": new_keys,
        "new_key_values": {k: target_flat[k] for k in new_keys},
        "removed_keys": removed_keys,
        "modified_keys": modified_keys,
        "unchanged_key_count": unchanged_key_count,
    }


__all__ = ["diff_translation_file_keys"]
