from __future__ import annotations

from typing import Any, Callable

from branch_analyser_agent.tools.git_diff import BranchDiffAnalyzeInput, analyze_branch_diff


def run_branch_analysis_job(
    *,
    local_repo_path: str,
    source_branch: str,
    target_branch: str,
    sample_limit: int,
    ensure_repo_ready: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    read_result = ensure_repo_ready()
    analyze_result = analyze_branch_diff(
        BranchDiffAnalyzeInput(
            local_repo_path=local_repo_path,
            source_branch=source_branch,
            target_branch=target_branch,
            sample_limit=sample_limit,
        )
    )
    return {
        "ok": True,
        "pattern_0a": read_result,
        "branch_analysis": analyze_result,
    }
