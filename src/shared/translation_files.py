from __future__ import annotations

import re
from pathlib import Path

from github_agent.utils.git_common import GitAuth, run_git


TRANSLATION_HINT = re.compile(r"(translation|translations|locale|locales|i18n|lang|message)", re.IGNORECASE)
LANG_FILE = re.compile(r"^([a-z]{2}(?:-[A-Z]{2})?)\.json$")


def is_translation_json(path: str) -> bool:
    if not path.lower().endswith(".json"):
        return False
    name = Path(path).name
    if LANG_FILE.match(name):
        return True
    return bool(TRANSLATION_HINT.search(path))


def locale_of(path: str) -> str | None:
    match = LANG_FILE.match(Path(path).name)
    return match.group(1) if match else None


def list_translation_files(repo_path: Path, auth: GitAuth | None = None) -> list[str]:
    """List tracked *.json files under repo_path that look like translation files."""
    all_json = run_git(repo_path, auth or GitAuth(), "ls-files", "*.json").splitlines()
    return [p for p in all_json if is_translation_json(p)]


__all__ = ["TRANSLATION_HINT", "LANG_FILE", "is_translation_json", "locale_of", "list_translation_files"]
