from fastapi import APIRouter, Depends

from flaggery.core import Flaggery
from flaggery.rest import models
from flaggery.rest.common import admin_route
from flaggery.rest.dependencies import get_flaggery
from flaggery.rest.settings import Settings

config = Settings()

router = APIRouter(prefix="/v1", tags=["v1"])


@admin_route(router)
@router.put("/buckets", tags=["admin"], response_model=models.IncreaseBucketsResponse)
def increase_buckets(amount: int, flaggery: Flaggery = Depends(get_flaggery)):
    ids = flaggery.increase_buckets(amount)
    return {'bucket_ids': ids}
