from __future__ import annotations

import os

from google.adk import Agent

from github_agent.adk_tools import (
    git_checkout,
    git_clone,
    git_commit,
    git_create_branch,
    git_create_pr,
    git_diff,
    git_pull,
    git_push,
    git_rollback,
    git_status,
)
from github_agent.tools.read_file import read_file
from shared.config import load_dotenv_if_present

load_dotenv_if_present()


def build_git_agent(*, mode: str | None = None) -> Agent:
    """Build a fresh Git Agent instance.

    An ADK agent instance can only have one parent, so every caller that needs
    Git Agent as a sub-agent (Branch Analyser directly for the no-translation flow,
    Translator Agent after a successful write) must build its own instance rather
    than sharing root_agent below. Pass mode="single_turn" when attaching this as a
    sub-agent, so it completes the delivery task and returns a result instead of
    handing off the conversation.
    """
    return Agent(
        name="git_agent",
        model=os.getenv("ADK_MODEL", "gemini-2.0-flash"),
        mode=mode,
        instruction=(
            "You are a Git/GitHub repository operations agent. You perform repository "
            "actions only: cloning, fetching branches, checking out refs, creating "
            "branches, checking working-tree status, diffing refs, reading files, "
            "committing, pushing, opening pull requests, and rolling back a run branch "
            "on failure. "
            "You have no domain knowledge of what changed or why - that context is "
            "provided by whoever calls you (a user or an orchestrating agent). When "
            "asked to deliver a branch, use your own judgment: check status, commit if "
            "there are changes, push, then open a PR - roll back or report the issue if "
            "something goes wrong instead of guessing. Use exactly the tool(s) needed, "
            "in the correct order (for example fetch before diff, commit before push), "
            "and return structured JSON results only. Never push directly to a "
            "protected branch (dev/test/master) unless explicitly instructed to, and "
            "only use git_rollback on a dedicated run branch, never on dev/test/master."
        ),
        tools=[
            git_clone,
            git_pull,
            git_checkout,
            git_create_branch,
            git_status,
            git_diff,
            read_file,
            git_commit,
            git_push,
            git_create_pr,
            git_rollback,
        ],
    )


root_agent = build_git_agent()

__all__ = ["build_git_agent", "root_agent"]
