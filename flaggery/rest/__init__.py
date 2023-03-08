from fastapi import FastAPI

from flaggery.coordinators import Coordinator
from flaggery.rest import routers


def create_app(coo: Coordinator, admin_mode: bool) -> FastAPI:
    _app = FastAPI(title="Flaggery Rest", debug=False)
    _app.include_router(routers.v1.get_router(coo, admin_mode))
    return _app
