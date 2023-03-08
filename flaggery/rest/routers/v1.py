from fastapi import APIRouter

from flaggery.coordinators import Coordinator
from flaggery.rest import models


def get_router(coo: Coordinator, admin_mode: bool):
    router = APIRouter(prefix="/v1", tags=["v1"])
    if admin_mode:
        setup_admin_routes(router, coo)
    setup_common_routes(router, coo)
    return router


def setup_common_routes(router: APIRouter, coo: Coordinator):
    pass


def setup_admin_routes(router: APIRouter, coo: Coordinator):
    @router.put("/buckets", tags=["maintenance"], response_model=models.IncreaseBucketsResponse)
    def increase_buckets(amount: int):
        ids = coo.increase_buckets(n=amount)
        return {'bucket_ids': ids}
