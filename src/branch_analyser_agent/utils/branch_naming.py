from __future__ import annotations

import re
from datetime import datetime


def _slugify(value: str) -> str:
    # Convert free text into a git-safe slug.
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "default"


def format_feature_branch(scenario: str, scope: str, now: datetime | None = None) -> str:
    """Format branch as ai-translations/<yyyyMMdd-HHmmss>-<scenario>-<scope>.

    Second precision (not minute) so two runs starting in the same minute don't collide.
    """
    dt = now or datetime.now()
    return f"ai-translations/{dt.strftime('%Y%m%d-%H%M%S')}-{_slugify(scenario)}-{_slugify(scope)}"
