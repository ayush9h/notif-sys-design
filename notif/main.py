import os
import socket

from fastapi import FastAPI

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


@app.get("/info")
async def info():
    return {
        "service": "FastAPI",
        "instance": INSTANCE_ID,
        "hostname": socket.gethostname(),
        "port": 8000,
    }
