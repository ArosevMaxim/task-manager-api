from fastapi import FastAPI

app = FastAPI(title="Task Manager API")

@app.get("/ping")
async def ping():
    return {"message": "pong"}