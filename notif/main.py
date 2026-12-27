import os
import socket
from uuid import uuid4

from fastapi import FastAPI
from starlette.status import HTTP_200_OK

from notif.tasks import send_mail, send_sms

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
    # Send event  to RabbitMQ
    event_id = str(uuid4())

    _ = send_mail.send(
        event_type="user.signup",
        user_id="dummy-1234",
        email="test@example.com",
    )

    return {
        "status": HTTP_200_OK,
        "message": "Signup successful",
        "event_id": event_id
    }


@app.post("/subscribe")
async def subscribe():
    # Send event to rabbitMQ
    event_id = str(uuid4())

    _ = send_sms.send(
        event_type="user.subscribe",
        user_id="dummy-1234",
        phone="+91 999999999",
    )
    return {
        "status": HTTP_200_OK,
        "message": "Subscribe successful",
        "event_id": event_id,
    }
