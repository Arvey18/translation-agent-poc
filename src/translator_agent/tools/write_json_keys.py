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


def _detect_indent(raw_text: str) -> int | str:
    """Best-effort detection of the source file's indent unit from its first
    indented line, so re-serializing the whole file doesn't reformat every line
    over a one-key change (a real bug found live: files written with a hardcoded
    indent=2 blew away 4-space-indented source files, turning a one-key diff into
    a few-hundred-line diff with no actual content change). Falls back to 2 spaces
    if the file has no indented lines to sniff (for example an empty object).
    """
    for line in raw_text.splitlines()[1:]:
        stripped = line.lstrip(" \t")
        if not stripped:
            continue
        leading = line[: len(line) - len(stripped)]
        if not leading:
            return 2
        return "\t" if "\t" in leading else len(leading)
    return 2


def _escapes_slashes(raw_text: str) -> bool:
    """Whether the source file escapes forward slashes inside string values (some
    JSON writers do, for example PHP's json_encode by default; Python's json
    module never does natively, so this has to be detected and reapplied by hand
    to match). If the file has no slash-containing values to sniff, leave
    slashes unescaped - Python's native default.
    """
    return "\\/" in raw_text


def write_json_keys(
    local_repo_path: str,
    file_path: str,
    key_values: dict[str, Any],
    indent: int | str | None = None,
) -> dict[str, Any]:
    """Merge dotted-path key/value pairs into an existing JSON file, preserving everything else.

    Does not create a new file - the target must already exist. Owned by Translator
    Agent (not Git Agent): this is about producing/placing translated content, not
    git mechanics.

    indent defaults to None, meaning auto-detect the source file's own indent
    style rather than forcing one - pass an explicit value to override. Also
    preserves whether the source file ended with a trailing newline.
    """
    target = Path(local_repo_path).resolve() / file_path
    if not target.exists():
        raise RuntimeError(f"file does not exist, cannot write: {file_path}")

    raw_text = target.read_text(encoding="utf-8")
    data = json.loads(raw_text)
    if not isinstance(data, dict):
        raise RuntimeError(f"file is not a JSON object: {file_path}")

    for dotted_key, value in key_values.items():
        _set_nested(data, dotted_key, value)

    resolved_indent = indent if indent is not None else _detect_indent(raw_text)
    trailing_newline = "\n" if raw_text.endswith("\n") else ""
    dumped = json.dumps(data, indent=resolved_indent, ensure_ascii=False)
    if _escapes_slashes(raw_text):
        # / never appears in JSON structural syntax, only inside string values,
        # so this plain substitution is safe regardless of what precedes it.
        dumped = dumped.replace("/", "\\/")
    target.write_text(dumped + trailing_newline, encoding="utf-8")
    return {"ok": True, "file": file_path, "keys_written": list(key_values.keys())}


__all__ = ["write_json_keys"]
