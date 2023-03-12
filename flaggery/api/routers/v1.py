from fastapi import APIRouter, Depends

from flaggery.core import Flaggery
from flaggery.api import models
from flaggery.api.common import admin_route
from flaggery.api.dependencies import get_flaggery
from flaggery.api.settings import Settings

config = Settings()

router = APIRouter(prefix="/v1", tags=["v1"])


@admin_route(router)
@router.put("/buckets", response_model=models.IncreaseBucketsResponse)
def increase_buckets(amount: int, flaggery: Flaggery = Depends(get_flaggery)):
    ids = flaggery.increase_buckets(amount)
    return {'bucket_ids': ids}
