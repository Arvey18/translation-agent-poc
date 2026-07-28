from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from branch_analyser_agent.tools.analyse_and_branch import analyse_and_branch
from github_agent.tools.git_commit import git_commit
from github_agent.tools.git_pr import git_create_pr
from github_agent.tools.git_push import git_push
from github_agent.tools.git_status import git_status
from github_agent.utils.git_common import build_git_auth, resolve_repo_for_gh
from patterns.pattern_0c import _recovery_instructions
from patterns.pattern_0e import generate_and_write_translations
from translator_agent.tools.generate_pr_body import generate_pr_body


def run_pattern_0f(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    commit_message: str = "",
    pr_title: str = "",
    pr_body: str = "",
    reviewers: tuple[str, ...] = (),
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Pattern 0F: the real end-to-end delivery path with no AI orchestration involved.
    Runs the real analyser (detect/classify/create branch, same as 0C/0E), writes real
    translated content into each component's existing locale files (same as 0E), then
    commits, pushes, and opens a real PR (same as 0C) - the first pattern where the
    delivered PR actually contains real translated content instead of a placeholder.
    """
    repo_path = Path(local_repo_path).resolve()

    analysis = analyse_and_branch(local_repo_path, source_branch, target_branch, sample_limit)

    if not analysis.get("branch_created"):
        return {
            "ok": analysis.get("ok", True),
            "branch_created": False,
            "analysis": analysis,
            "message": analysis.get("message", "No branch was created."),
        }

    branch = analysis["branch"]
    scenario = analysis.get("scenario", "unknown")
    scope = analysis.get("scope", "unknown")

    write_result = generate_and_write_translations(local_repo_path, source_branch, target_branch, sample_limit)
    if not write_result["ok"]:
        return {
            "ok": False,
            "branch_created": True,
            "branch": branch,
            "scenario": scenario,
            "scope": scope,
            "written": write_result["written"],
            "message": write_result["message"],
        }

    written = write_result["written"]
    written_file_count = write_result["written_file_count"]

    repo_source = os.getenv("REPO_SOURCE", "").strip()
    auth = build_git_auth(repo_source)
    repo_for_gh = resolve_repo_for_gh(repo_source)

    status = git_status(local_repo_path, auth, sample_limit)
    has_changes = status["has_changes"]

    resolved_commit_message = commit_message or f"chore(translations): {scenario} - {scope}"
    resolved_pr_title = pr_title or f"Translations: {scenario} ({scope})"
    generated_pr_body = pr_body or generate_pr_body(
        local_repo_path=local_repo_path,
        scenario=scenario,
        scope=scope,
        new_keys_by_file=analysis.get("new_keys_by_file", {}),
        content_note="Real translated content, delivered automatically by Pattern 0F.",
    )

    pr_url = None
    executed_actions: list[str] = [f"write {written_file_count} locale file(s)", "git status"]
    recovery_instructions: list[str] = []
    auto_pr_error = None

    if has_changes:
        try:
            commit_result = git_commit(local_repo_path, resolved_commit_message, auth)
            executed_actions.extend(["git add -A", "git commit"])
            if not commit_result["committed"]:
                raise RuntimeError(f"commit step produced nothing to commit: {commit_result.get('reason')}")

            git_push(local_repo_path, branch, auth)
            executed_actions.append("git push -u origin <branch>")

            pr_result = git_create_pr(
                repo_source,
                target_branch,
                branch,
                resolved_pr_title,
                generated_pr_body,
                reviewers,
            )
            executed_actions.append("create PR (GitHub REST API)")
            pr_url = pr_result["url"]
        except RuntimeError as exc:
            auto_pr_error = str(exc)
            recovery_instructions = _recovery_instructions(
                repo_path, branch, target_branch, repo_for_gh, resolved_pr_title, generated_pr_body, reviewers
            )

    return {
        "ok": auto_pr_error is None,
        "branch_created": True,
        "branch": branch,
        "base_branch": target_branch,
        "scenario": scenario,
        "scope": scope,
        "written": written,
        "written_file_count": written_file_count,
        "has_changes": has_changes,
        "changed_file_count": status["changed_file_count"],
        "changed_files_sample": status["changed_files_sample"],
        "create_pr_executed": has_changes and auto_pr_error is None,
        "executed_actions": executed_actions,
        "create_pr_error": auto_pr_error,
        "recovery_instructions": recovery_instructions,
        "pr_draft": {
            "title": resolved_pr_title,
            "body": generated_pr_body,
            "head": branch,
            "base": target_branch,
            "url": pr_url,
            "reviewers": list(reviewers),
        },
    }


__all__ = ["run_pattern_0f"]
