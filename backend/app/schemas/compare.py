"""Schemas for the comparison endpoint."""

from typing import Literal

from pydantic import BaseModel


class CompareRequest(BaseModel):
    original: str
    rewritten: str


class DiffSegment(BaseModel):
    type: Literal["equal", "delete", "insert"]
    text: str
    start: int | None = None
    end: int | None = None


class CompareResult(BaseModel):
    original: str
    rewritten: str
    segments: list[DiffSegment]
