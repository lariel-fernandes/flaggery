from datetime import date
from typing import List, Dict

from pydantic import BaseModel, Field


class IncreaseBucketsResponse(BaseModel):
    bucket_ids: List[int]


class AbTestGroup(BaseModel):
    name: str
    variants: Dict[str, str] = Field(default_factory=lambda: dict())
    proportion: float


class AddAbTestRequest(BaseModel):
    test_name: str
    start: date
    end: date
    groups: List[AbTestGroup]
