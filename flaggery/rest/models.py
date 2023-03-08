from typing import List

from pydantic import BaseModel


class IncreaseBucketsResponse(BaseModel):
    bucket_ids: List[int]
