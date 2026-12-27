import os
import socket

from fastapi import FastAPI

from notif.api.user import user_router

app = FastAPI(
    title="Notification Service",
    description="Designing scalable notification services",
    version="0.0.1",
)

INSTANCE_ID: str = os.getenv("INSTANCE_ID", str(socket.gethostname()))


@app.get("/health")
async def health():
    return {"status": "healthy", "instance": INSTANCE_ID}

app.include_router(user_router, prefix="/v1")
