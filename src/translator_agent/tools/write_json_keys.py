from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _set_nested(data: dict[str, Any], dotted_key: str, value: Any) -> None:
    # Same dotted-path convention used everywhere else in this codebase
    # (translation_files/key_diff flatten the same way in reverse).
    parts = dotted_key.split(".")
    cursor = data
    for part in parts[:-1]:
        if not isinstance(cursor.get(part), dict):
            cursor[part] = {}
        cursor = cursor[part]
    cursor[parts[-1]] = value


def write_json_keys(
    local_repo_path: str,
    file_path: str,
    key_values: dict[str, Any],
    indent: int = 2,
) -> dict[str, Any]:
    """Merge dotted-path key/value pairs into an existing JSON file, preserving everything else.

    Does not create a new file - the target must already exist. Owned by Translator
    Agent (not Git Agent): this is about producing/placing translated content, not
    git mechanics.
    """
    target = Path(local_repo_path).resolve() / file_path
    if not target.exists():
        raise RuntimeError(f"file does not exist, cannot write: {file_path}")

    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError(f"file is not a JSON object: {file_path}")

    for dotted_key, value in key_values.items():
        _set_nested(data, dotted_key, value)

    target.write_text(json.dumps(data, indent=indent, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"ok": True, "file": file_path, "keys_written": list(key_values.keys())}


__all__ = ["write_json_keys"]
