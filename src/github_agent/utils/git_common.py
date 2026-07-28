from __future__ import annotations

import base64
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse


@dataclass(frozen=True)
class GitAuth:
    """Auth/env context shared by every git tool call for one repo."""

    repo_source: str = ""
    extra_args: tuple[str, ...] = field(default_factory=tuple)


def build_git_auth(repo_source: str = "") -> GitAuth:
    """Resolve a token-header auth config for repo_source (or REPO_SOURCE if omitted)."""
    repo_source = repo_source or os.getenv("REPO_SOURCE", "").strip()
    token = os.getenv("GIT_HTTP_TOKEN", "").strip() or os.getenv("GITHUB_TOKEN", "").strip()
    host = os.getenv("GIT_HTTP_HOST", "").strip()
    if not host and repo_source.startswith("https://github.com/"):
        host = "github.com"
    if not token or not host or not repo_source.startswith(f"https://{host}/"):
        return GitAuth(repo_source=repo_source, extra_args=())
    basic = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
    return GitAuth(
        repo_source=repo_source,
        extra_args=("-c", f"http.https://{host}/.extraheader=AUTHORIZATION: basic {basic}"),
    )


def git_env() -> dict[str, str]:
    env = os.environ.copy()
    # Prevent interactive prompts (Git Credential Manager / terminal prompts) in agent runs.
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    return env


def run_git(repo_path: Path, auth: GitAuth, *args: str) -> str:
    """Single path for all git calls so behavior/error messages stay consistent."""
    cmd = ["git", *auth.extra_args, "-C", str(repo_path), "--no-pager", *args]
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False, env=git_env())
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        raise RuntimeError(f"git command failed ({' '.join(args)}): {stderr}")
    # rstrip only - porcelain output (e.g. status) can carry a meaningful leading
    # space as the first line's status code, which a full strip() would eat.
    return completed.stdout.rstrip()


def run_git_allow_failure(repo_path: Path, auth: GitAuth, *args: str) -> subprocess.CompletedProcess[str]:
    """Like run_git, but returns the CompletedProcess instead of raising on failure."""
    cmd = ["git", *auth.extra_args, "-C", str(repo_path), "--no-pager", *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=False, env=git_env())


def ensure_origin_remote(repo_path: Path, auth: GitAuth) -> None:
    """Auto-heal origin remote when local repo exists but remote is missing/wrong."""
    if not auth.repo_source:
        return
    existing = run_git_allow_failure(repo_path, auth, "remote", "get-url", "origin")
    if existing.returncode != 0:
        run_git(repo_path, auth, "remote", "add", "origin", auth.repo_source)
        return
    if existing.stdout.strip() != auth.repo_source:
        run_git(repo_path, auth, "remote", "set-url", "origin", auth.repo_source)


def resolve_git_host(repo_source: str) -> str:
    configured = os.getenv("GIT_HTTP_HOST", "").strip()
    if configured:
        return configured
    if repo_source.startswith("http://") or repo_source.startswith("https://"):
        parsed = urlparse(repo_source)
        if parsed.netloc:
            return parsed.netloc
    return "github.com"


def resolve_repo_for_gh(repo_source: str) -> str:
    """Turn a repo URL into the <host>/<org>/<repo> form used for both gh and the REST API."""
    host = resolve_git_host(repo_source)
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


__all__ = [
    "GitAuth",
    "build_git_auth",
    "git_env",
    "run_git",
    "run_git_allow_failure",
    "ensure_origin_remote",
    "resolve_git_host",
    "resolve_repo_for_gh",
]
