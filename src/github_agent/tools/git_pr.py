from __future__ import annotations

import os
from typing import Any

import requests

from github_agent.utils.git_common import resolve_git_host, resolve_repo_for_gh


def _api_base_url(host: str) -> str:
    if host == "github.com":
        return "https://api.github.com"
    return f"https://{host}/api/v3"


def _owner_and_repo(repo_source: str) -> tuple[str, str]:
    full = resolve_repo_for_gh(repo_source)
    if not full:
        raise RuntimeError(f"could not resolve owner/repo from repo_source: {repo_source}")
    _, owner, repo = full.split("/", 2)
    return owner, repo


def _auth_headers() -> dict[str, str]:
    token = os.getenv("GITHUB_TOKEN", "").strip() or os.getenv("GIT_HTTP_TOKEN", "").strip()
    if not token:
        raise RuntimeError("GITHUB_TOKEN (or GIT_HTTP_TOKEN) is required to create a PR.")
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def git_create_pr(
    repo_source: str,
    base: str,
    head: str,
    title: str,
    body: str,
    reviewers: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Open a PR via the GitHub REST API directly - no gh CLI required, just GITHUB_TOKEN.

    Assumes head has already been pushed to origin (see git_push). No local repo access
    needed - this is a pure API call.
    """
    host = resolve_git_host(repo_source)
    owner, repo = _owner_and_repo(repo_source)
    api_base = _api_base_url(host)
    headers = _auth_headers()

    create_response = requests.post(
        f"{api_base}/repos/{owner}/{repo}/pulls",
        headers=headers,
        json={"title": title, "body": body, "head": head, "base": base},
        timeout=30,
    )
    if create_response.status_code >= 400:
        raise RuntimeError(f"PR creation failed ({create_response.status_code}): {create_response.text}")

    pr_data = create_response.json()
    pr_number = pr_data["number"]
    pr_url = pr_data["html_url"]

    reviewer_error = None
    if reviewers:
        reviewer_response = requests.post(
            f"{api_base}/repos/{owner}/{repo}/pulls/{pr_number}/requested_reviewers",
            headers=headers,
            json={"reviewers": list(reviewers)},
            timeout=30,
        )
        if reviewer_response.status_code >= 400:
            reviewer_error = f"reviewer request failed ({reviewer_response.status_code}): {reviewer_response.text}"

    return {
        "ok": True,
        "base": base,
        "head": head,
        "repo_for_gh": f"{host}/{owner}/{repo}",
        "reviewers": list(reviewers),
        "reviewer_error": reviewer_error,
        "url": pr_url,
        "number": pr_number,
    }


__all__ = ["git_create_pr"]
