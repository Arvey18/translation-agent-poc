from __future__ import annotations

import os

from google.adk import Agent

from github_agent.tools.branch_pr_path import prepare_branch_pr_path
from github_agent.tools.git_access_read import git_access_read_tool
from github_agent.tools.translation_detect_classify import detect_and_classify


root_agent = Agent(
    name="github_translation_agent",
    model=os.getenv("ADK_MODEL", "gemini-2.0-flash"),
    instruction=(
        "You are a GitHub translation operations agent. "
        "Use git_access_read_tool for Pattern 0A, detect_and_classify for Pattern 0B, "
        "and prepare_branch_pr_path for Pattern 0C. "
        "Return structured JSON results only."
    ),
    tools=[git_access_read_tool, detect_and_classify, prepare_branch_pr_path],
)
