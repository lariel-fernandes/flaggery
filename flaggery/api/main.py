from importlib.metadata import metadata

from fastapi import FastAPI

from flaggery.api.exceptions import setup_exception_handlers
from flaggery.api.routers import v1
from flaggery.api.settings import Settings

config = Settings()

meta = metadata('flaggery')

app = FastAPI(
    title=meta['name'].capitalize(),
    description=meta['summary'],
    contact=dict(
        name=f"Homepage",
        url=meta['home-page']
    ),
    license_info=dict(
        name="License: " + meta['license'],
        url="https://spdx.org/licenses/CDDL-1.1.html"
    ),
    version=meta['version'],
    debug=False
)

app.include_router(v1.router)

setup_exception_handlers(app)

# #app.openapi = get_openapi_schema(app)
#
# app.openapi_schema["info"] = {
#        "title" : "The Amazing Programming Language Info API",
#        "version" : "1.0",
#        "description" : "Learn about programming language history!",
#        "termsOfService": "http://programming-languages.com/terms/",
#        "contact": {
#            "name": "Get Help with this API",
#            "url": "http://www.programming-languages.com/help",
#            "email": "support@programming-languages.com"
#        },
#        "license": {
#            "name": "Apache 2.0",
#            "url": "https://www.apache.org/licenses/LICENSE-2.0.html"
#        },
#    }
