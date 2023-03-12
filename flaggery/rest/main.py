from fastapi import FastAPI

from flaggery.rest.exceptions import setup_exception_handlers
from flaggery.rest.routers import v1
from flaggery.rest.settings import Settings

config = Settings()

app = FastAPI(title="Flaggery", debug=False)
app.include_router(v1.router)

setup_exception_handlers(app)
