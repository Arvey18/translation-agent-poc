from __future__ import annotations

import base64
import os
import shutil
import subprocess
from dataclasses import dataclass
from glob import glob
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


@dataclass(frozen=True)
class BranchPrPathInput:
    local_repo_path: str
    base_branch: str = "dev"
    feature_branch: str = "chore/translation-updates"
    commit_message: str = "chore: update translation resources"
    pr_title: str = "Update translation resources"
    pr_body: str = ""
    reviewers: tuple[str, ...] = ()
    sample_limit: int = 10


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    # Force non-interactive git so automation never blocks on prompts.
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    return env


def _build_auth_config(repo_source: str) -> list[str]:
    # Inject token as temporary header (safer than embedding token in repo URL).
    token = os.getenv("GIT_HTTP_TOKEN", "").strip() or os.getenv("GITHUB_TOKEN", "").strip()
    host = os.getenv("GIT_HTTP_HOST", "").strip()
    if not host and repo_source.startswith("https://github.com/"):
        host = "github.com"
    if not token or not host:
        return []
    if not repo_source.startswith(f"https://{host}/"):
        return []
    basic = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
    return ["-c", f"http.https://{host}/.extraheader=AUTHORIZATION: basic {basic}"]


def _run_git(repo_path: Path, auth_config: list[str], *args: str) -> str:
    # Single path for git calls to keep retry/recovery messages predictable.
    cmd = ["git", *auth_config, "-C", str(repo_path), "--no-pager", *args]
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False, env=_git_env())
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        raise RuntimeError(f"git command failed ({' '.join(args)}): {stderr}")
    return completed.stdout.strip()


def _ensure_origin_remote(repo_path: Path, auth_config: list[str], repo_source: str) -> None:
    if not repo_source:
        return
    check = subprocess.run(
        ["git", *auth_config, "-C", str(repo_path), "--no-pager", "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
        check=False,
        env=_git_env(),
    )
    if check.returncode != 0:
        _run_git(repo_path, auth_config, "remote", "add", "origin", repo_source)
        return
    current = check.stdout.strip()
    if current != repo_source:
        _run_git(repo_path, auth_config, "remote", "set-url", "origin", repo_source)


def _run_gh(repo_path: Path, *args: str) -> str:
    # PR creation relies on GitHub CLI; resolve it first for cross-shell compatibility.
    gh_exe = _resolve_gh_executable()
    if not gh_exe:
        raise RuntimeError(
            "GitHub CLI (gh) not found. Install gh and ensure it is on PATH, "
            "or run from a terminal where gh is available."
        )

    cmd = [gh_exe, *args]
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False, cwd=str(repo_path), env=_gh_env())
    if completed.returncode != 0:
        stderr = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(f"gh command failed ({' '.join(args)}): {stderr}")
    return completed.stdout.strip()


def _gh_env() -> dict[str, str]:
    env = os.environ.copy()
    token = os.getenv("GITHUB_TOKEN", "").strip() or os.getenv("GIT_HTTP_TOKEN", "").strip()
    if token:
        # Make token auth explicit for gh (works without interactive login).
        env["GH_TOKEN"] = token
        env["GITHUB_TOKEN"] = token
    return env


def _resolve_gh_executable() -> str | None:
    # 1) Normal PATH lookup, 2) Copilot Desktop bundled gh fallback.
    path_gh = shutil.which("gh")
    if path_gh:
        return path_gh

    local_app_data = os.getenv("LOCALAPPDATA", "").strip()
    if local_app_data:
        pattern = os.path.join(local_app_data, "copilot-desktop-gh-*", "gh.exe")
        matches = sorted(glob(pattern), reverse=True)
        if matches:
            return matches[0]

    return None


def _resolve_git_host(repo_source: str) -> str:
    configured = os.getenv("GIT_HTTP_HOST", "").strip()
    if configured:
        return configured
    if repo_source.startswith("http://") or repo_source.startswith("https://"):
        parsed = urlparse(repo_source)
        if parsed.netloc:
            return parsed.netloc
    return "github.com"


def _resolve_repo_for_gh(repo_source: str) -> str:
    host = _resolve_git_host(repo_source)
    if repo_source.startswith("http://") or repo_source.startswith("https://"):
        parsed = urlparse(repo_source)
        path = (parsed.path or "").strip("/")
        if path.endswith(".git"):
            path = path[:-4]
        if path:
            return f"{host}/{path}"
    if repo_source.startswith("git@") and ":" in repo_source:
        path = repo_source.split(":", 1)[1].strip("/")
        if path.endswith(".git"):
            path = path[:-4]
        if path:
            return f"{host}/{path}"
    return ""


def _ensure_gh_auth(repo_path: Path, host: str) -> None:
    gh_exe = _resolve_gh_executable()
    if not gh_exe:
        raise RuntimeError(
            "GitHub CLI (gh) not found. Install gh and ensure it is on PATH, "
            "or run from a terminal where gh is available."
        )

    status = subprocess.run(
        [gh_exe, "auth", "status", "--hostname", host],
        capture_output=True,
        text=True,
        check=False,
        cwd=str(repo_path),
    )
    if status.returncode == 0:
        return

    token = os.getenv("GITHUB_TOKEN", "").strip() or os.getenv("GIT_HTTP_TOKEN", "").strip()
    if not token:
        raise RuntimeError(f"gh auth is not configured for {host} and no token is available.")

    # If token is already provided via env, avoid `gh auth login` (gh rejects that combination).
    if os.getenv("GITHUB_TOKEN", "").strip() or os.getenv("GH_TOKEN", "").strip():
        return

    login = subprocess.run(
        [gh_exe, "auth", "login", "--hostname", host, "--with-token"],
        input=token,
        capture_output=True,
        text=True,
        check=False,
        cwd=str(repo_path),
    )
    if login.returncode != 0:
        stderr = login.stderr.strip() or login.stdout.strip()
        raise RuntimeError(f"gh auth login failed ({host}): {stderr}")

    setup_git = subprocess.run(
        [gh_exe, "auth", "setup-git", "--hostname", host],
        capture_output=True,
        text=True,
        check=False,
        cwd=str(repo_path),
    )
    if setup_git.returncode != 0:
        stderr = setup_git.stderr.strip() or setup_git.stdout.strip()
        raise RuntimeError(f"gh auth setup-git failed ({host}): {stderr}")


def _local_branch_exists(repo_path: Path, auth_config: list[str], branch: str) -> bool:
    check = subprocess.run(
        ["git", *auth_config, "-C", str(repo_path), "--no-pager", "show-ref", "--verify", f"refs/heads/{branch}"],
        capture_output=True,
        text=True,
        check=False,
        env=_git_env(),
    )
    return check.returncode == 0


def prepare_branch_pr_path(payload: BranchPrPathInput) -> dict[str, Any]:
    # Pattern 0C: prepare branch and (when changes exist) auto commit/push/create PR.
    repo_path = Path(payload.local_repo_path).resolve()
    if not (repo_path / ".git").exists():
        raise RuntimeError(f"local_repo_path is not a git repository: {repo_path}")

    repo_source = os.getenv("REPO_SOURCE", "").strip()
    host = _resolve_git_host(repo_source)
    repo_for_gh = _resolve_repo_for_gh(repo_source)
    auth_config = _build_auth_config(repo_source)
    _ensure_origin_remote(repo_path, auth_config, repo_source)

    _run_git(repo_path, auth_config, "fetch", "origin", payload.base_branch)
    # Reuse branch if it already exists to avoid resetting prior local work.
    if _local_branch_exists(repo_path, auth_config, payload.feature_branch):
        _run_git(repo_path, auth_config, "checkout", payload.feature_branch)
    else:
        _run_git(repo_path, auth_config, "checkout", "-b", payload.feature_branch, f"origin/{payload.base_branch}")

    status_lines = _run_git(repo_path, auth_config, "status", "--porcelain").splitlines()
    changed_files = [line[3:] for line in status_lines if len(line) >= 4]
    branch = _run_git(repo_path, auth_config, "rev-parse", "--abbrev-ref", "HEAD")

    has_changes = bool(changed_files)
    generated_pr_body = payload.pr_body
    if not generated_pr_body:
        sample = changed_files[: max(1, payload.sample_limit)]
        sample_lines = "\n".join([f"- {f}" for f in sample]) if sample else "- none"
        remaining = max(0, len(changed_files) - len(sample))
        remaining_line = f"\n- ...and {remaining} more file(s)" if remaining else ""
        generated_pr_body = (
            "## Summary\n"
            "- automated translation update\n"
            f"- files changed: {len(changed_files)}\n\n"
            "## Changed files (sample)\n"
            f"{sample_lines}{remaining_line}\n\n"
            "## Validation\n"
            "- Pattern 0C automation executed"
        )

    pr_url = None
    executed_actions: list[str] = []
    recovery_instructions: list[str] = []
    auto_pr_error = None

    if has_changes:
        try:
            # Safety visibility: status first, then standard add/commit/push/PR sequence.
            _run_git(repo_path, auth_config, "status")
            executed_actions.append("git status")
            _run_git(repo_path, auth_config, "add", "-A")
            executed_actions.append("git add -A")
            _run_git(repo_path, auth_config, "commit", "-m", payload.commit_message)
            executed_actions.append("git commit")
            _run_git(repo_path, auth_config, "push", "-u", "origin", payload.feature_branch)
            executed_actions.append("git push -u origin <branch>")
            _ensure_gh_auth(repo_path, host)
            executed_actions.append("gh auth bootstrap")
            pr_args = [
                "pr",
                "create",
                "--base",
                payload.base_branch,
                "--head",
                payload.feature_branch,
                "--title",
                payload.pr_title,
                "--body",
                generated_pr_body,
            ]
            if repo_for_gh:
                pr_args = ["pr", "create", "--repo", repo_for_gh, *pr_args[2:]]
            for reviewer in payload.reviewers:
                pr_args.extend(["--reviewer", reviewer])
            pr_create_output = _run_gh(repo_path, *pr_args)
            executed_actions.append("gh pr create")
            pr_url = pr_create_output.strip().splitlines()[-1] if pr_create_output.strip() else None
        except RuntimeError as exc:
            auto_pr_error = str(exc)
            pr_cmd = (
                f'gh pr create --repo {repo_for_gh} --base {payload.base_branch} --head {payload.feature_branch} '
                f'--title "{payload.pr_title}" --body "{generated_pr_body}"'
            ) if repo_for_gh else (
                f'gh pr create --base {payload.base_branch} --head {payload.feature_branch} '
                f'--title "{payload.pr_title}" --body "{generated_pr_body}"'
            )
            if payload.reviewers:
                reviewers_flags = " ".join([f"--reviewer {r}" for r in payload.reviewers])
                pr_cmd = f"{pr_cmd} {reviewers_flags}"
            recovery_instructions = [
                f'git -C "{repo_path}" status',
                f'git -C "{repo_path}" log --oneline -n 3',
                f'git -C "{repo_path}" push -u origin {payload.feature_branch}',
                pr_cmd,
            ]

    return {
        "ok": auto_pr_error is None,
        "branch": branch,
        "base_branch": payload.base_branch,
        "has_changes": has_changes,
        "changed_file_count": len(changed_files),
        "changed_files_sample": changed_files[: max(1, payload.sample_limit)],
        "create_pr_executed": has_changes and auto_pr_error is None,
        "executed_actions": executed_actions,
        "create_pr_error": auto_pr_error,
        "recovery_instructions": recovery_instructions,
        "pr_draft": {
            "title": payload.pr_title,
            "body": generated_pr_body,
            "head": payload.feature_branch,
            "base": payload.base_branch,
            "url": pr_url,
            "reviewers": list(payload.reviewers),
        },
        "next_steps": (
            [
                "No changes to commit yet.",
                "Modify files, commit, push, then create PR.",
            ]
            if not has_changes
            else [
                f"git -C \"{repo_path}\" add .",
                f"git -C \"{repo_path}\" commit -m \"{payload.commit_message}\"",
                f"git -C \"{repo_path}\" push -u origin {payload.feature_branch}",
                (
                    f"gh pr create --repo {repo_for_gh} --base {payload.base_branch} --head {payload.feature_branch} "
                    f"--title \"{payload.pr_title}\" --body \"{generated_pr_body}\""
                ) if repo_for_gh else (
                    f"gh pr create --base {payload.base_branch} --head {payload.feature_branch} "
                    f"--title \"{payload.pr_title}\" --body \"{generated_pr_body}\""
                ),
            ]
        ),
    }
