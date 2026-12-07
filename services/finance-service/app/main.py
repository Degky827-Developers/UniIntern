from fastapi import FastAPI
from uniintern_common.errors import register_error_handlers

from .config import settings
from .routers import health

app = FastAPI(title=f"UniIntern {settings.service_name}", version="0.1.0")
register_error_handlers(app)
app.include_router(health.router)
