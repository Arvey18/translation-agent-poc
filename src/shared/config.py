from __future__ import annotations

import os
from pathlib import Path


def load_dotenv_if_present(dotenv_path: str = ".env") -> None:
    """Load KEY=VALUE pairs into os.environ if they are not already set."""
    env_file = Path(dotenv_path)
    if not env_file.exists():
        return

    # Very small .env parser: enough for this project without extra dependencies.
    for line in env_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value
