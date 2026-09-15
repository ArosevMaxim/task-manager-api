from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.exceptions import register_exception_handlers
from app.core.logging import register_request_logging, setup_logging

setup_logging()

app = FastAPI(title="Task Manager API", version="1.0.0")

register_exception_handlers(app)
register_request_logging(app)

app.include_router(api_router, prefix="/api/v1")


@app.get("/ping", tags=["health"])
async def ping() -> dict[str, str]:
    return {"status": "ok"}