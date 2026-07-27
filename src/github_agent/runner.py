from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

# Allow running as: python .\src\github_agent\runner.py
SRC_ROOT = Path(__file__).resolve().parents[1]
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from branch_analyser_agent.manager import run_branch_analysis_job
from github_agent.config import load_dotenv_if_present
from github_agent.tools.branch_pr_path import BranchPrPathInput, prepare_branch_pr_path
from github_agent.tools.git_access_read import git_access_read_tool
from github_agent.tools.translation_detect_classify import DetectClassifyInput, detect_and_classify
from github_agent.utils.branch_naming import format_feature_branch
from github_agent.utils.reviewers import get_default_pr_reviewers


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

    return git_access_read_tool(
        repo_source=repo_source,
        local_repo_path=local_repo_path,
        target_branch=target_branch,
        sample_limit=sample_limit,
    )


def run_pattern_0b() -> dict[str, Any]:
    # 0B depends on a ready local repo, so we run 0A first.
    read_result = run_pattern_0a()
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))
    classify_result = detect_and_classify(
        DetectClassifyInput(local_repo_path=local_repo_path, sample_limit=sample_limit)
    )
    return {
        "ok": True,
        "pattern_0a": read_result,
        "pattern_0b": classify_result,
    }


def run_pattern_0c() -> dict[str, Any]:
    # 0C intentionally does not call 0A/0B to avoid changing working state unexpectedly.
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    base_branch = os.getenv("PR_BASE_BRANCH", "dev").strip() or "dev"
    feature_branch = os.getenv("FEATURE_BRANCH", "").strip()
    feature_scenario = os.getenv("FEATURE_SCENARIO", "new keys").strip() or "new keys"
    feature_scope = os.getenv("FEATURE_SCOPE", "container").strip() or "container"
    if not feature_branch:
        feature_branch = format_feature_branch(feature_scenario, feature_scope)
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))
    pr_title = os.getenv("PR_TITLE", f"Translations: {feature_scenario} ({feature_scope})")
    pr_body = os.getenv("PR_BODY", "").strip()
    env_reviewers = tuple(
        r.strip() for r in os.getenv("PR_REVIEWERS", "").split(",") if r.strip()
    )
    reviewers = env_reviewers if env_reviewers else get_default_pr_reviewers()
    commit_message = os.getenv("COMMIT_MESSAGE", f"chore(translations): {feature_scenario} - {feature_scope}")
    branch_pr_result = prepare_branch_pr_path(
        BranchPrPathInput(
            local_repo_path=local_repo_path,
            base_branch=base_branch,
            feature_branch=feature_branch,
            commit_message=commit_message,
            pr_title=pr_title,
            pr_body=pr_body,
            reviewers=reviewers,
            sample_limit=sample_limit,
        )
    )
    return {
        "ok": True,
        "pattern_0c": branch_pr_result,
    }


def run_branch_analysis() -> dict[str, Any]:
    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    source_branch = os.getenv("ANALYZE_SOURCE_BRANCH", "test").strip() or "test"
    target_branch = os.getenv("ANALYZE_TARGET_BRANCH", "dev").strip() or "dev"
    sample_limit = int(os.getenv("SAMPLE_LIMIT", "5"))
    return run_branch_analysis_job(
        local_repo_path=local_repo_path,
        source_branch=source_branch,
        target_branch=target_branch,
        sample_limit=sample_limit,
        ensure_repo_ready=run_pattern_0a,
    )


def main() -> None:
    # Load .env once, then dispatch selected workflow job.
    load_dotenv_if_present()
    parser = argparse.ArgumentParser(description="GitHub Agent local runner")
    parser.add_argument(
        "--job",
        default="pattern-0a",
        choices=["pattern-0a", "pattern-0b", "pattern-0c", "branch-analysis"],
    )
    args = parser.parse_args()

    if args.job == "pattern-0a":
        result = run_pattern_0a()
    elif args.job == "pattern-0b":
        result = run_pattern_0b()
    elif args.job == "pattern-0c":
        result = run_pattern_0c()
    else:
        result = run_branch_analysis()

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
