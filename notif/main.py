import asyncio
import logging
import os
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI
from starlette.status import HTTP_202_ACCEPTED

from notif.tasks import send_mail, send_sms

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
    force=True,
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Notification Service",
    description="Designing scalable notification services",
    version="0.0.1",
)

INSTANCE_ID = os.getenv("INSTANCE_ID", socket.gethostname())


publish_pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="publish")


async def publish(actor, **kwargs):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(publish_pool, partial(actor.send, **kwargs))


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


@app.post("/sign_up", status_code=HTTP_202_ACCEPTED)
async def sign_up():
    started = perf_counter()

    message = await publish(
        send_mail,
        event_type="user.signup",
        user_id="dummy-1234",
        email="test@example.com",
    )

    elapsed_ms = (perf_counter() - started) * 1000

    logger.info(
        "RabbitMQ publish enqueue took %.2f ms; message_id=%s",
        elapsed_ms,
        message.message_id,
    )

    return {"status": "accepted", "message_id": message.message_id}


@app.post("/subscribe", status_code=HTTP_202_ACCEPTED)
async def subscribe():
    # Send event to rabbitMQ
    event_id = str(uuid4())

    _ = await publish(
        send_sms,
        event_type="user.subscribe",
        user_id="dummy-1234",
        phone="+91 999999999",
    )
    return {
        "status": HTTP_202_ACCEPTED,
        "message": "Subscribe successful",
        "event_id": event_id,
    }
