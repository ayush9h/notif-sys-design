import os
import socket

from fastapi import FastAPI, HTTPException

from notif.api.user import user_router
from notif.database import DATABASE_UNAVAILABLE, database_stats, pool_stats

app = FastAPI(
    title="Notification Service",
    description="Designing scalable notification services",
    version="0.0.1",
)

INSTANCE_ID: str = os.getenv("INSTANCE_ID", str(socket.gethostname()))


@app.get("/health")
async def health():
    return {"status": "healthy", "instance": INSTANCE_ID}


@app.get("/health/db")
def database_health():
    pool = pool_stats()
    try:
        return {"instance": INSTANCE_ID, "pool": pool, **database_stats()}
    except DATABASE_UNAVAILABLE as e:
        raise HTTPException(503, {"instance": INSTANCE_ID, "pool": pool}) from e


app.include_router(user_router, prefix="/v1")
