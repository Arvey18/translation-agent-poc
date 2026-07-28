from __future__ import annotations

# Put default PR reviewers here (GitHub usernames or org/team slugs).
# DEFAULT_PR_REVIEWERS: tuple[str, ...] = ("Maurice-Drueke","Patric-Lambrecht3","Britta-Kroemker","danilo-zabala","arvey-jimenez1",) enable later
DEFAULT_PR_REVIEWERS: tuple[str, ...] = ("",)


def get_default_pr_reviewers() -> tuple[str, ...]:
    return DEFAULT_PR_REVIEWERS
