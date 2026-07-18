"""Source quality policy for future search-provider integrations."""


def assess_source(source: dict) -> str:
    return "unknown" if not source.get("url") else "unreviewed"
