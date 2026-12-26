import os
import socket

from fastapi import FastAPI
from starlette.status import HTTP_200_OK

app = FastAPI(
    title="Notification Service",
    description="Designing scalable notification services",
    version="0.0.1",
)

INSTANCE_ID = os.getenv("INSTANCE_ID", socket.gethostname())


@app.get("/")
async def root():
    return {
        "message": "Hello from FastAPI",
        "instance": INSTANCE_ID,
        "hostname": socket.gethostname(),
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "instance": INSTANCE_ID}


@app.post("/sign_up")
async def sign_up():
    return {
        "status": HTTP_200_OK,
        "message": "Signup successful",
        "notif_event": "user.signup",
    }


@app.post("/subscribe")
async def subscribe():
    return {
        "status": HTTP_200_OK,
        "message": "Subscribe successful",
        "notif_event": "user.subscribe",
    }
