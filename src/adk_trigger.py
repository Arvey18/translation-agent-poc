"""Trigger branch_analyser_agent through ADK's real runtime.

This is the only way to exercise the actual agent-to-agent delegation (Branch
Analyser -> Translator Agent -> Git Agent for the translation-required flow, or
Branch Analyser -> Git Agent directly otherwise) - patterns/ can't do this since
they're plain Python tool composition with no LLM/ADK runtime involved at all.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from google.adk.runners import InMemoryRunner

from branch_analyser_agent.agent import root_agent
from shared.config import load_dotenv_if_present


async def main() -> None:
    load_dotenv_if_present()

    local_repo_path = os.getenv("LOCAL_REPO_PATH", "").strip()
    source_branch = os.getenv("ANALYZE_SOURCE_BRANCH", "test").strip() or "test"
    target_branch = os.getenv("ANALYZE_TARGET_BRANCH", "dev").strip() or "dev"
    sample_limit = os.getenv("SAMPLE_LIMIT", "10").strip() or "10"

    if not local_repo_path:
        raise ValueError("LOCAL_REPO_PATH is required in .env to run the ADK trigger.")

    message = (
        f"Run the translation pipeline for local_repo_path={local_repo_path}, "
        f"source_branch={source_branch}, target_branch={target_branch}, "
        f"sample_limit={sample_limit}."
    )

    runner = InMemoryRunner(agent=root_agent, app_name="branch_analyser_trigger")
    await runner.run_debug(message, verbose=True)


if __name__ == "__main__":
    asyncio.run(main())
