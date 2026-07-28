from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

from branch_analyser_agent.tools.analyse_and_branch import analyse_and_branch
from github_agent.tools.git_commit import git_commit
from github_agent.tools.git_pr import git_create_pr
from github_agent.tools.git_push import git_push
from github_agent.tools.git_status import git_status
from github_agent.utils.git_common import build_git_auth, resolve_repo_for_gh


def _generate_pr_body(changed_file_count: int, changed_files_sample: list[str]) -> str:
    sample_lines = "\n".join([f"- {f}" for f in changed_files_sample]) if changed_files_sample else "- none"
    remaining = max(0, changed_file_count - len(changed_files_sample))
    remaining_line = f"\n- ...and {remaining} more file(s)" if remaining else ""
    return (
        "## Summary\n"
        "- automated translation update\n"
        f"- files changed: {changed_file_count}\n\n"
        "## Changed files (sample)\n"
        f"{sample_lines}{remaining_line}\n\n"
        "## Validation\n"
        "- Pattern 0C automation executed"
    )


def _manual_pr_curl(repo_for_gh: str, base_branch: str, feature_branch: str, pr_title: str, pr_body: str) -> str:
    api_repo = "/".join(repo_for_gh.split("/")[1:]) if repo_for_gh else "<owner>/<repo>"
    escaped_body = pr_body.replace('"', '\\"').replace("\n", "\\n")
    return (
        f'curl -X POST -H "Authorization: Bearer $GITHUB_TOKEN" -H "Accept: application/vnd.github+json" '
        f'https://api.github.com/repos/{api_repo}/pulls '
        f'-d \'{{"title":"{pr_title}","body":"{escaped_body}","head":"{feature_branch}","base":"{base_branch}"}}\''
    )


def _recovery_instructions(
    repo_path: Path,
    feature_branch: str,
    base_branch: str,
    repo_for_gh: str,
    pr_title: str,
    pr_body: str,
    reviewers: tuple[str, ...],
) -> list[str]:
    steps = [
        f'git -C "{repo_path}" status',
        f'git -C "{repo_path}" log --oneline -n 3',
        f'git -C "{repo_path}" push -u origin {feature_branch}',
        _manual_pr_curl(repo_for_gh, base_branch, feature_branch, pr_title, pr_body),
    ]
    if reviewers:
        steps.append(
            f"Then request reviewers separately: POST /repos/{repo_for_gh.split('/', 1)[-1] if repo_for_gh else '<owner>/<repo>'}"
            f"/pulls/<pr_number>/requested_reviewers with body {{\"reviewers\": {list(reviewers)}}}"
        )
    return steps


def _write_marker(repo_path: Path, branch: str) -> str:
    """Write a trivial placeholder file so there's something real to commit.

    No Translator Agent exists yet, so there's no real translated content to write -
    this proves the git delivery mechanism works on a properly detected/created branch.
    """
    marker_path = repo_path / ".ai-translations-marker.txt"
    marker_path.write_text(
        f"Pattern 0C smoke test marker\nbranch: {branch}\ntimestamp: {datetime.now().isoformat()}\n",
        encoding="utf-8",
    )
    return marker_path.name


def run_pattern_0c(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    commit_message: str = "",
    pr_title: str = "",
    pr_body: str = "",
    reviewers: tuple[str, ...] = (),
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Pattern 0C: run the real analyser (detect/classify/create branch), then write
    a marker file, commit, push, and open a PR - proving the delivery mechanism works
    on a properly detected branch. No real translation content yet (no Translator
    Agent), so the marker stands in for it.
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

    repo_source = os.getenv("REPO_SOURCE", "").strip()
    auth = build_git_auth(repo_source)
    repo_for_gh = resolve_repo_for_gh(repo_source)

    marker_file = _write_marker(repo_path, branch)

    status = git_status(local_repo_path, auth, sample_limit)
    has_changes = status["has_changes"]

    resolved_commit_message = commit_message or f"chore(translations): {scenario} - {scope}"
    resolved_pr_title = pr_title or f"Translations: {scenario} ({scope})"
    generated_pr_body = pr_body or _generate_pr_body(status["changed_file_count"], status["changed_files_sample"])

    pr_url = None
    executed_actions: list[str] = [f"write marker ({marker_file})", "git status"]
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


__all__ = ["run_pattern_0c"]
