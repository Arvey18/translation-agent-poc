from __future__ import annotations

import os

from google.adk import Agent

from github_agent.agent import build_git_agent
from shared.config import load_dotenv_if_present
from translator_agent.tools.deterministic_locales import generate_la_values
from translator_agent.tools.generate_pr_body import generate_pr_body
from translator_agent.tools.translate_keys import translate_keys
from translator_agent.tools.write_json_keys import write_json_keys

load_dotenv_if_present()


def build_translator_agent(*, mode: str | None = None) -> Agent:
    """Build a fresh Translator Agent instance.

    An ADK agent instance can only have one parent, so every caller that needs
    Translator Agent as a sub-agent (Branch Analyser, for the translation-required
    flow) must build its own instance rather than sharing root_agent below. Pass
    mode="single_turn" when attaching this as a sub-agent, so it completes the
    translate-write-deliver task and returns a result instead of handing off the
    conversation.
    """
    return Agent(
        name="translator_agent",
        model=os.getenv("ADK_MODEL", "gemini-2.0-flash"),
        mode=mode,
        instruction=(
            "You are the Translator Agent for the translation pipeline. You will be "
            "given a local_repo_path, a scenario, a scope, and a new_keys_by_file "
            "payload shaped {file_path: {key: english_value}} - one entry per "
            "component's en.json file that has new keys needing translation.\n\n"
            "For each file in new_keys_by_file:\n"
            "1. Call translate_keys with that file's key/value pairs to get real "
            "translations for all target locales.\n"
            "2. Call generate_la_values with the same key/value pairs for the "
            "deterministic la locale - it must never go through translate_keys or any "
            "AI generation.\n"
            "3. For every locale in both results, call write_json_keys once per locale "
            "to write that locale's key/value pairs into the correct file - same "
            "directory as the source en.json file, filename <locale>.json (for example "
            "container/en.json's keys get written to container/de.json, "
            "container/fr.json, ..., container/la.json).\n\n"
            "Once every file has been translated and written successfully, call "
            "generate_pr_body with local_repo_path, scenario, scope, and the same "
            "new_keys_by_file you were given - it reads the actual written values back "
            "off disk itself, so you don't need to pass any translated content through. "
            "Then delegate to git_agent to deliver the branch (it will commit, push, "
            "and open the PR itself) - include the generate_pr_body result verbatim as "
            "the PR body to use, and do not attempt any git operations yourself. "
            "Return structured JSON results only."
        ),
        tools=[translate_keys, generate_la_values, write_json_keys, generate_pr_body],
        sub_agents=[build_git_agent(mode="single_turn")],
    )


root_agent = build_translator_agent()

__all__ = ["build_translator_agent", "root_agent"]
