from importlib import metadata

from fastapi import APIRouter, FastAPI
from fastapi.openapi.utils import get_openapi
from merge_args import merge_args
from starlette.routing import Route

from flaggery.api.exceptions import NotAdmin
from flaggery.api.settings import Settings

config = Settings()


def admin_route(router: APIRouter):

    def handle_not_admin(*_, **__):
        raise NotAdmin("Request unacceptable. Server is not on admin mode.")

    def decorator(_):
        if not config.admin_mode:
            original: Route = router.routes[-1]
            original.endpoint = merge_args(original.endpoint)(handle_not_admin)

    return decorator


def get_openapi_schema(app: FastAPI):

    # if app.openapi_schema:
    #     return app.openapi_schema

    app.openapi_schema = get_openapi(
        title="Flaggery",
        version=metadata.version('flaggery'),
        description="Feature flag management framework for serving rollouts, ab-tests and feature groups.",
        routes=app.routes,
    )

    return app.openapi_schema
