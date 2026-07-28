"""ADK-facing wrappers around github_agent.tools.*.

The atomic tools take a GitAuth object for composability across a sequence of
Python calls (see patterns/*). An LLM tool-call has no business constructing
that internal auth plumbing itself, so these wrappers drop it from the exposed
signature and resolve it from the environment instead - the same shape as any
other agent's tool-calling contract (plain, JSON-schema-friendly arguments).
"""

from __future__ import annotations

from typing import Any

from github_agent.tools.git_branch import git_create_branch as _git_create_branch
from github_agent.tools.git_checkout import git_checkout as _git_checkout
from github_agent.tools.git_clone import git_clone as _git_clone
from github_agent.tools.git_commit import git_commit as _git_commit
from github_agent.utils.git_common import build_git_auth
from github_agent.tools.git_diff import git_diff as _git_diff
from github_agent.tools.git_pr import git_create_pr as _git_create_pr
from github_agent.tools.git_pull import git_pull as _git_pull
from github_agent.tools.git_push import git_push as _git_push
from github_agent.tools.git_rollback import git_rollback as _git_rollback
from github_agent.tools.git_status import git_status as _git_status


def git_clone(repo_source: str, local_repo_path: str) -> dict[str, Any]:
    """Clone repo_source into local_repo_path if it isn't already a git repo there."""
    return _git_clone(repo_source, local_repo_path, build_git_auth(repo_source))


def git_pull(local_repo_path: str, branch: str, remote: str = "origin") -> dict[str, Any]:
    """Fetch branch from remote (fetch-only, no merge)."""
    return _git_pull(local_repo_path, branch, build_git_auth(), remote)


def git_checkout(local_repo_path: str, ref: str, detach: bool = False) -> dict[str, Any]:
    """Check out an existing branch or ref (optionally detached)."""
    return _git_checkout(local_repo_path, ref, build_git_auth(), detach)


def git_create_branch(local_repo_path: str, branch_name: str, base_ref: str) -> dict[str, Any]:
    """Create branch_name from base_ref, or check it out if it already exists locally."""
    return _git_create_branch(local_repo_path, branch_name, base_ref, build_git_auth())


def git_status(local_repo_path: str, sample_limit: int = 10) -> dict[str, Any]:
    """Report current branch and working-tree change state."""
    return _git_status(local_repo_path, build_git_auth(), sample_limit)


def git_diff(local_repo_path: str, ref_a: str, ref_b: str, sample_limit: int = 10) -> dict[str, Any]:
    """Diff two refs (for example origin/test..origin/dev): changed file count/sample + shortstat.

    Returns a sample, not the full file list, to keep tool-call responses small for
    the model. Internal Python callers that need every path (see
    branch_analyser_agent/tools/detect_changes.py) import github_agent.tools.git_diff
    directly instead of going through this wrapper.
    """
    result = _git_diff(local_repo_path, ref_a, ref_b, build_git_auth(), sample_limit)
    result.pop("changed_files", None)
    return result


def git_commit(local_repo_path: str, message: str, add_all: bool = True) -> dict[str, Any]:
    """Stage changes and commit. No-ops if nothing is staged to commit."""
    return _git_commit(local_repo_path, message, build_git_auth(), add_all)


def git_push(local_repo_path: str, branch: str, remote: str = "origin", set_upstream: bool = True) -> dict[str, Any]:
    """Push branch to remote."""
    return _git_push(local_repo_path, branch, build_git_auth(), remote, set_upstream)


def git_create_pr(
    repo_source: str,
    base: str,
    head: str,
    title: str,
    body: str,
    reviewers: list[str] | None = None,
) -> dict[str, Any]:
    """Open a PR via the GitHub REST API. Assumes head has already been pushed (see git_push)."""
    return _git_create_pr(repo_source, base, head, title, body, tuple(reviewers or ()))


def git_rollback(local_repo_path: str, target_commit: str) -> dict[str, Any]:
    """Hard-reset the current branch to target_commit. Refuses to run on a protected branch."""
    return _git_rollback(local_repo_path, target_commit, build_git_auth())


__all__ = [
    "git_clone",
    "git_pull",
    "git_checkout",
    "git_create_branch",
    "git_status",
    "git_diff",
    "git_commit",
    "git_push",
    "git_create_pr",
    "git_rollback",
]
