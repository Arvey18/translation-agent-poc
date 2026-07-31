from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

# Allow running as: python .\src\runner.py
SRC_ROOT = Path(__file__).resolve().parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from tools.git.utils.reviewers import get_default_pr_reviewers
from patterns.pattern_0a import run_pattern_0a as pattern_0a
from patterns.pattern_0b import run_pattern_0b as pattern_0b
from patterns.pattern_0c import run_pattern_0c as pattern_0c
from patterns.pattern_0d import run_pattern_0d as pattern_0d
from patterns.pattern_0e import run_pattern_0e as pattern_0e
from patterns.pattern_0f import run_pattern_0f as pattern_0f
from shared.config import load_dotenv_if_present


def run_pattern_0a() -> dict[str, Any]:
    # Read runtime settings from environment (loaded from .env in main()).
    repo_source = os.getenv("REPO_SOURCE", "").strip()
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    target_branch = os.getenv("TARGET_BRANCH", "dev").strip() or "dev"
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))

    if not repo_source:
        raise ValueError("REPO_SOURCE is required in .env for job pattern-0a.")
    if not local_repo_path:
        raise ValueError("LOCAL_REPO_PATH is required in .env for job pattern-0a.")

    return pattern_0a(
        repo_source=repo_source,
        local_repo_path=local_repo_path,
        target_branch=target_branch,
        sample_limit=sample_limit,
    )


def run_pattern_0b() -> dict[str, Any]:
    # 0B depends on a ready local repo (clone), so we run 0A first.
    read_result = run_pattern_0a()
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    source_branch = os.getenv("ANALYZE_SOURCE_BRANCH", "test").strip() or "test"
    target_branch = os.getenv("ANALYZE_TARGET_BRANCH", "dev").strip() or "dev"
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))
    detect_result = pattern_0b(
        local_repo_path=local_repo_path,
        source_branch=source_branch,
        target_branch=target_branch,
        sample_limit=sample_limit,
    )
    return {
        "ok": bool(read_result.get("ok")) and bool(detect_result.get("ok")),
        "pattern_0a": read_result,
        "pattern_0b": detect_result,
    }


def run_pattern_0c() -> dict[str, Any]:
    # 0C calls the real analyser itself now (detect + classify + branch), so no
    # separate 0B pre-check is needed here anymore.
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    source_branch = os.getenv("ANALYZE_SOURCE_BRANCH", "test").strip() or "test"
    target_branch = os.getenv("ANALYZE_TARGET_BRANCH", "dev").strip() or "dev"
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))
    pr_title = os.getenv("PR_TITLE", "").strip()
    pr_body = os.getenv("PR_BODY", "").strip()
    env_reviewers = tuple(
        r.strip() for r in os.getenv("PR_REVIEWERS", "").split(",") if r.strip()
    )
    reviewers = env_reviewers if env_reviewers else get_default_pr_reviewers()
    commit_message = os.getenv("COMMIT_MESSAGE", "").strip()
    branch_pr_result = pattern_0c(
        local_repo_path=local_repo_path,
        source_branch=source_branch,
        target_branch=target_branch,
        commit_message=commit_message,
        pr_title=pr_title,
        pr_body=pr_body,
        reviewers=reviewers,
        sample_limit=sample_limit,
    )
    return {
        "ok": bool(branch_pr_result.get("ok")),
        "pattern_0c": branch_pr_result,
    }


def run_pattern_0d() -> dict[str, Any]:
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    source_branch = os.getenv("ANALYZE_SOURCE_BRANCH", "test").strip() or "test"
    target_branch = os.getenv("ANALYZE_TARGET_BRANCH", "dev").strip() or "dev"
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))
    dry_run_result = pattern_0d(
        local_repo_path=local_repo_path,
        source_branch=source_branch,
        target_branch=target_branch,
        sample_limit=sample_limit,
    )
    return {
        "ok": bool(dry_run_result.get("ok")),
        "pattern_0d": dry_run_result,
    }


def run_pattern_0e() -> dict[str, Any]:
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    source_branch = os.getenv("ANALYZE_SOURCE_BRANCH", "test").strip() or "test"
    target_branch = os.getenv("ANALYZE_TARGET_BRANCH", "dev").strip() or "dev"
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))
    write_result = pattern_0e(
        local_repo_path=local_repo_path,
        source_branch=source_branch,
        target_branch=target_branch,
        sample_limit=sample_limit,
    )
    return {
        "ok": bool(write_result.get("ok")),
        "pattern_0e": write_result,
    }


def run_pattern_0f() -> dict[str, Any]:
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    source_branch = os.getenv("ANALYZE_SOURCE_BRANCH", "test").strip() or "test"
    target_branch = os.getenv("ANALYZE_TARGET_BRANCH", "dev").strip() or "dev"
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))
    pr_title = os.getenv("PR_TITLE", "").strip()
    pr_body = os.getenv("PR_BODY", "").strip()
    env_reviewers = tuple(
        r.strip() for r in os.getenv("PR_REVIEWERS", "").split(",") if r.strip()
    )
    reviewers = env_reviewers if env_reviewers else get_default_pr_reviewers()
    commit_message = os.getenv("COMMIT_MESSAGE", "").strip()
    delivery_result = pattern_0f(
        local_repo_path=local_repo_path,
        source_branch=source_branch,
        target_branch=target_branch,
        commit_message=commit_message,
        pr_title=pr_title,
        pr_body=pr_body,
        reviewers=reviewers,
        sample_limit=sample_limit,
    )
    return {
        "ok": bool(delivery_result.get("ok")),
        "pattern_0f": delivery_result,
    }


def main() -> None:
    # Load .env once, then dispatch selected workflow job.
    load_dotenv_if_present()
    parser = argparse.ArgumentParser(description="Translation Automation Phase 0 - pattern runner")
    parser.add_argument(
        "--job",
        default="pattern-0a",
        choices=["pattern-0a", "pattern-0b", "pattern-0c", "pattern-0d", "pattern-0e", "pattern-0f"],
    )
    args = parser.parse_args()

    if args.job == "pattern-0a":
        result = run_pattern_0a()
    elif args.job == "pattern-0b":
        result = run_pattern_0b()
    elif args.job == "pattern-0c":
        result = run_pattern_0c()
    elif args.job == "pattern-0d":
        result = run_pattern_0d()
    elif args.job == "pattern-0e":
        result = run_pattern_0e()
    else:
        result = run_pattern_0f()

    print(json.dumps(result, indent=2))
    if not result.get("ok", False):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
