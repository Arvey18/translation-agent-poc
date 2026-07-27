from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TRANSLATION_HINT = re.compile(r"(translation|translations|locale|locales|i18n|lang|message)", re.IGNORECASE)
LANG_FILE = re.compile(r"^([a-z]{2}(?:-[A-Z]{2})?)\.json$")


@dataclass(frozen=True)
class DetectClassifyInput:
    local_repo_path: str
    sample_limit: int = 5


def _run_git(repo_path: Path, *args: str) -> str:
    cmd = ["git", "-C", str(repo_path), "--no-pager", *args]
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        raise RuntimeError(f"git command failed ({' '.join(args)}): {stderr}")
    return completed.stdout.strip()


def _is_translation_json(path: str) -> bool:
    if not path.lower().endswith(".json"):
        return False
    name = Path(path).name
    if LANG_FILE.match(name):
        return True
    return bool(TRANSLATION_HINT.search(path))


def _flatten_keys(value: Any, prefix: str = "") -> set[str]:
    # Build dotted key paths (for example: user.profile.name) for key-count metrics.
    if isinstance(value, dict):
        keys: set[str] = set()
        for k, v in value.items():
            next_prefix = f"{prefix}.{k}" if prefix else str(k)
            keys |= _flatten_keys(v, next_prefix)
        return keys
    return {prefix} if prefix else set()


def _contains_nested_dict(value: Any) -> bool:
    # Detect whether the JSON structure is nested or flat.
    if not isinstance(value, dict):
        return False
    for child in value.values():
        if isinstance(child, dict):
            return True
        if _contains_nested_dict(child):
            return True
    return False


def detect_and_classify(payload: DetectClassifyInput) -> dict[str, Any]:
    # Pattern 0B: deterministic JSON validation/classification (no AI/model needed).
    repo_path = Path(payload.local_repo_path).resolve()
    if not (repo_path / ".git").exists():
        raise RuntimeError(f"local_repo_path is not a git repository: {repo_path}")

    tracked_json = _run_git(repo_path, "ls-files", "*.json").splitlines()
    translation_files = [p for p in tracked_json if _is_translation_json(p)]

    valid_files: list[dict[str, Any]] = []
    invalid_files: list[dict[str, Any]] = []
    non_object_files: list[dict[str, Any]] = []
    flat_count = 0
    nested_count = 0
    locale_codes: set[str] = set()

    for rel_path in translation_files:
        file_path = repo_path / rel_path
        try:
            raw = file_path.read_text(encoding="utf-8")
            parsed = json.loads(raw)
        except Exception as exc:
            invalid_files.append({"file": rel_path, "reason": str(exc)})
            continue

        if not isinstance(parsed, dict):
            non_object_files.append({"file": rel_path, "type": type(parsed).__name__})
            continue

        nested = _contains_nested_dict(parsed)
        if nested:
            nested_count += 1
        else:
            flat_count += 1

        name = Path(rel_path).name
        locale_match = LANG_FILE.match(name)
        locale = locale_match.group(1) if locale_match else None
        if locale:
            locale_codes.add(locale)

        valid_files.append(
            {
                "file": rel_path,
                "key_count": len(_flatten_keys(parsed)),
                "nested": nested,
                "locale": locale,
            }
        )

    # Use max key count as a simple "reference richness" signal for downstream checks.
    reference_keys_count = max((item["key_count"] for item in valid_files), default=0)
    has_invalid = bool(invalid_files or non_object_files)
    if flat_count and nested_count:
        structure = "mixed"
    elif nested_count:
        structure = "nested"
    else:
        structure = "flat"

    quality = "valid" if not has_invalid else "needs_cleanup"
    if not valid_files:
        quality = "no_valid_translation_json"

    return {
        "ok": True,
        "file_count": len(translation_files),
        "valid_json_count": len(valid_files),
        "invalid_json_count": len(invalid_files),
        "non_object_json_count": len(non_object_files),
        "structure": structure,
        "quality": quality,
        "reference_max_key_count": reference_keys_count,
        "locale_count": len(locale_codes),
        "locales_sample": sorted(locale_codes)[: max(1, payload.sample_limit)],
        "sample_files": [item["file"] for item in valid_files[: max(1, payload.sample_limit)]],
        "invalid_files_sample": invalid_files[: max(1, payload.sample_limit)],
        "non_object_files_sample": non_object_files[: max(1, payload.sample_limit)],
    }
