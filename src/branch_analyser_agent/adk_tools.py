"""ADK-facing wrapper around branch_analyser_agent.tools.analyse_and_branch.

The rich version returns full diagnostic detail (every changed file, every new/
removed/modified key) - most of it is only useful for CLI debugging (see
runner.py) and gets trimmed here. new_keys_by_file (the actual English text for
every new key) is the one exception: it stays in the response, because Branch
Analyser needs to hand it to Translator Agent when delegating for the
translation-required flow - there is no other way for that data to reach a
sub-agent than through this agent's own context.
"""

from __future__ import annotations

from typing import Any

from branch_analyser_agent.tools.analyse_and_branch import analyse_and_branch as _analyse_and_branch


def analyse_and_branch(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Detect changes, classify the scenario, and create the run branch.

    Full per-file diagnostic detail (detection, file_diffs, ai_classification) is
    available by calling branch_analyser_agent.tools.analyse_and_branch directly
    instead of this wrapper - only new_keys_by_file is kept here.
    """
    result = _analyse_and_branch(local_repo_path, source_branch, target_branch, sample_limit)
    result.pop("detection", None)
    result.pop("file_diffs", None)
    result.pop("ai_classification", None)
    return result


__all__ = ["analyse_and_branch"]
