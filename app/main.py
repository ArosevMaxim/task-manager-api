from fastapi import FastAPI

from app.api.v1.router import api_router

app = FastAPI(title="Task Manager API")

app.include_router(api_router, prefix="/api/v1")


@app.get("/ping")
async def ping():
    return {"message": "pong"}
