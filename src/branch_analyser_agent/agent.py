from __future__ import annotations

import os

from google.adk import Agent

from branch_analyser_agent.tools.git_diff import analyze_branch_diff


branch_analyser_agent = Agent(
    name="branch_analyser_agent",
    model=os.getenv("ADK_MODEL", "gemini-2.0-flash"),
    instruction=(
        "You manage pre-analysis branch checks for the translation orchestrator. "
        "Use analyze_branch_diff and return structured JSON only."
    ),
    tools=[analyze_branch_diff],
)
