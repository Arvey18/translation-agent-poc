from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _get_nested(data: Any, dotted_key: str) -> str | None:
    # Inverse of write_json_keys._set_nested's dotted-path convention.
    cursor = data
    for part in dotted_key.split("."):
        if not isinstance(cursor, dict) or part not in cursor:
            return None
        cursor = cursor[part]
    return cursor if isinstance(cursor, str) else None


def _escape_table_cell(value: str) -> str:
    # | delimits markdown table columns and a raw newline breaks the row -
    # neither is safe to pass through unescaped.
    return value.replace("|", "\\|").replace("\r\n", " ").replace("\n", " ")


def render_pr_body(
    scenario: str,
    scope: str,
    new_key_count: int,
    changed_file_count: int,
    translated_content: dict[str, dict[str, dict[str, str]]] | None = None,
    content_note: str = "Automated translation update.",
) -> str:
    """Build the PR body markdown: a scenario/scope summary plus a complete
    Key | Locale | Value table for every locale actually translated - not a
    sample. Pure formatting, no file access - the one place this markdown is
    actually built. generate_pr_body below is the only caller in practice
    (both the pattern layer and the real ADK flow go through it), but this
    stays a separate function so tests or other callers can render from an
    already-known translated_content without re-reading files.
    """
    content_block = ""
    if translated_content:
        sections = []
        for file, locales in translated_content.items():
            rows = [
                f"| `{key}` | `{locale}` | {_escape_table_cell(value)} |"
                for locale, key_values in locales.items()
                for key, value in key_values.items()
            ]
            table = "| Key | Locale | Value |\n| --- | --- | --- |\n" + "\n".join(rows)
            sections.append(f"**{file}**\n\n{table}")
        content_block = "\n\n## Translations\n\n" + "\n\n".join(sections)

    return (
        "## Summary\n"
        f"- scenario: `{scenario}` (scope: `{scope}`)\n"
        f"- {new_key_count} new key(s), {changed_file_count} file(s) changed"
        f"{content_block}\n\n"
        "## Validation\n"
        f"- {content_note}"
    )


def generate_pr_body(
    local_repo_path: str,
    scenario: str,
    scope: str,
    new_keys_by_file: dict[str, dict[str, str]],
    content_note: str = "Real translated content, delivered automatically.",
) -> str:
    """Build the PR body by reading each new key's current value straight off
    disk, for every locale file that already exists alongside the source
    en.json - the ground truth for what's actually about to be committed.

    Deliberately reads from disk rather than taking the translated content as
    a parameter: passing the full nested {locale: {key: value}} structure
    through an LLM tool call risks the model mangling or dropping locales
    when reconstructing it, and re-translating to get it fresh would mean a
    second real API call that could drift from what write_json_keys actually
    wrote. Reading the files back is cheap and always consistent with what
    will be committed. changed_file_count is derived the same way, from how
    many locale files were actually found and read - not a separate argument
    the caller has to track and pass in accurately.

    Locales are discovered dynamically from whatever *.json files already sit
    next to each source en.json, not a hardcoded list - if a locale doesn't
    have a file there, it's skipped rather than assumed.
    """
    repo_root = Path(local_repo_path).resolve()
    translated_content: dict[str, dict[str, dict[str, str]]] = {}

    for en_file, new_keys in new_keys_by_file.items():
        component_dir = (repo_root / en_file).parent
        locales: dict[str, dict[str, str]] = {}
        for locale_file in sorted(component_dir.glob("*.json")):
            try:
                data = json.loads(locale_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            values = {key: value for key in new_keys if (value := _get_nested(data, key)) is not None}
            if values:
                locales[locale_file.stem] = values
        translated_content[en_file] = locales

    new_key_count = sum(len(keys) for keys in new_keys_by_file.values())
    changed_file_count = sum(len(locales) for locales in translated_content.values())
    return render_pr_body(
        scenario=scenario,
        scope=scope,
        new_key_count=new_key_count,
        changed_file_count=changed_file_count,
        translated_content=translated_content,
        content_note=content_note,
    )


__all__ = ["render_pr_body", "generate_pr_body"]
