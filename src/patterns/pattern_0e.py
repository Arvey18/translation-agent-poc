from __future__ import annotations

from pathlib import Path
from typing import Any

from branch_analyser_agent.tools.analyse_and_branch import analyse_and_branch, classify_new_keys
from github_agent.tools.git_rollback import git_rollback
from translator_agent.tools.deterministic_locales import generate_la_values
from translator_agent.tools.translate_keys import translate_keys
from translator_agent.tools.write_json_keys import write_json_keys


def _locale_file_path(en_file_path: str, locale: str) -> str:
    """container/en.json -> container/{locale}.json (same directory, source filename swapped)."""
    path = Path(en_file_path)
    parent = path.parent
    return f"{locale}.json" if str(parent) == "." else str(parent / f"{locale}.json")


def generate_and_write_translations(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Generate real translations for the detected new keys and write them into each
    component's existing per-locale files (46 real locales + la) on the current
    branch. Deterministic pattern-layer helper (no LLM/ADK involved) - calls
    translate_keys/generate_la_values/write_json_keys (Translator Agent's tools)
    directly, the same way the real agent flow does, just without an LLM deciding
    the sequence. Shared by Pattern 0E (write-only) and Pattern 0F (write + deliver).

    Re-runs classify_new_keys internally rather than taking new_keys_by_file as a
    parameter - there's no LLM in this path to hand data between calls anyway, and
    re-classifying costs one extra cheap git fetch+diff, not another translation call.
    Call this only after analyse_and_branch has already created the run branch -
    re-classification is read-only and does not touch branches itself.

    Resets the working tree to HEAD first: git checkout carries forward uncommitted
    changes that don't conflict with the new branch's tracked content, so without
    this a previous, never-committed run against this same local_repo_path could
    leak stale writes into this run.
    """
    classification = classify_new_keys(local_repo_path, source_branch, target_branch, sample_limit)

    if not classification["scenario_detected"]:
        return {
            "ok": classification["ok"],
            "written": {},
            "written_file_count": 0,
            "message": classification["message"],
        }

    git_rollback(local_repo_path, "HEAD")

    written: dict[str, list[str]] = {}
    try:
        for en_file, new_keys in classification["new_keys_by_file"].items():
            translated = translate_keys(new_keys)
            translated["la"] = generate_la_values(new_keys)

            files_written = []
            for locale, key_values in translated.items():
                locale_file = _locale_file_path(en_file, locale)
                write_json_keys(local_repo_path, locale_file, key_values)
                files_written.append(locale_file)
            written[en_file] = files_written
    except Exception as exc:
        return {
            "ok": False,
            "written": written,
            "written_file_count": sum(len(files) for files in written.values()),
            "message": f"Translation write step failed partway through: {exc}",
        }

    written_file_count = sum(len(files) for files in written.values())

    return {
        "ok": True,
        "written": written,
        "written_file_count": written_file_count,
        "message": (
            f"Wrote {classification['new_key_count']} key(s) across {written_file_count} "
            f"locale file(s) - nothing committed, pushed, or opened as a PR."
        ),
    }


def run_pattern_0e(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Pattern 0E: same real analyser as 0C (detect, classify, create branch), then
    generates real translations and writes them into each component's existing
    per-locale files on the created branch - no commit, no push, no PR. Proves the
    write-to-repo mechanism against real branch/file state; the working tree is left
    dirty for manual inspection.
    """
    analysis = analyse_and_branch(local_repo_path, source_branch, target_branch, sample_limit)

    if not analysis.get("branch_created"):
        return {
            "ok": analysis.get("ok", True),
            "branch_created": False,
            "analysis": analysis,
            "message": analysis.get("message", "No branch was created."),
        }

    write_result = generate_and_write_translations(local_repo_path, source_branch, target_branch, sample_limit)

    return {
        "ok": write_result["ok"],
        "branch_created": True,
        "branch": analysis["branch"],
        "scenario": analysis["scenario"],
        "scope": analysis["scope"],
        "new_key_count": analysis["new_key_count"],
        "written": write_result["written"],
        "written_file_count": write_result["written_file_count"],
        "message": write_result["message"],
    }


__all__ = ["run_pattern_0e", "generate_and_write_translations"]
