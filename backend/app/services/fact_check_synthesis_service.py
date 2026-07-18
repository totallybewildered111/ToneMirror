"""Evidence synthesis that refuses to invent conclusions without sources."""


def synthesize(evidence: list[dict]) -> dict:
    if not evidence:
        return {
            "status": "unavailable", "sources": [],
            "uncertainty": "当前系统未启用外部事实核验，不能可靠判断该命题真伪。",
        }
    return {"status": "unverifiable", "sources": evidence,
            "uncertainty": "已找到来源，但尚无足够证据形成结论。"}
