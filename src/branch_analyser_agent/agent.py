from __future__ import annotations

import os

from google.adk import Agent

from branch_analyser_agent.adk_tools import analyse_and_branch
from github_agent.agent import build_git_agent
from shared.config import load_dotenv_if_present
from translator_agent.agent import build_translator_agent

load_dotenv_if_present()

root_agent = Agent(
    name="branch_analyser_agent",
    model=os.getenv("ADK_MODEL", "gemini-2.0-flash"),
    instruction=(
        "You are the Branch Analyser for the translation pipeline, and the entry point "
        "for every run - there is no separate manager agent. "
        "Call analyse_and_branch to detect changes between the source and target branches "
        "(default test -> dev), classify the scenario, and create the run branch. "
        "If scenario_detected is false, do not attempt to create a branch yourself - relay "
        "the returned message to the user as-is and stop. "
        "If scenario_detected is true and requires_translator is true, delegate to "
        "translator_agent: give it the local_repo_path, scenario, scope, and the "
        "new_keys_by_file payload, all from analyse_and_branch's result. It will "
        "translate, write the files, and deliver the branch itself via git_agent. "
        "If scenario_detected is true and requires_translator is false, there is nothing "
        "for translator_agent to do - delegate straight to git_agent instead, asking it to "
        "deliver the branch (commit, push, open the PR). "
        "Return structured JSON results only."
    ),
    sub_agents=[
        build_translator_agent(mode="single_turn"),
        build_git_agent(mode="single_turn"),
    ],
    tools=[analyse_and_branch],
)
