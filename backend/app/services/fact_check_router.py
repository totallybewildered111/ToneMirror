"""Route verifiable claims to an external checker when one is available."""

from app.services.fact_check_search_service import search_claim
from app.services.fact_check_synthesis_service import synthesize


async def check_claim(claim: str) -> dict:
    return synthesize(await search_claim(claim))
