import asyncio

from dramatiq.errors import BrokerConnectionError
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from starlette.status import (
    HTTP_202_ACCEPTED,
    HTTP_503_SERVICE_UNAVAILABLE,
)

from notif.database import DATABASE_UNAVAILABLE, create_notification
from notif.tasks import send_mail, send_sms
from notif.utils import UserEvents, publish

user_router = APIRouter(
    prefix="/user",
    tags=["signup", "subscribe"],
)


class UserSignInRequest(BaseModel):
    user_id: str
    email: str


@user_router.post("/signup")
async def signup(payload: UserSignInRequest) -> dict[str, int | str]:
    try:
        # Publishes event for user signing up in the application for the first time
        notification_id = await asyncio.to_thread(
            create_notification,
            UserEvents.SIGNUP.name,
            payload.user_id,
            "email",
            payload.email,
        )
        if notification_id:
            await publish(
                send_mail,
                notification_id=notification_id,
                event_type=UserEvents.SIGNUP.name,
                user_id=payload.user_id,
                email=payload.email,
            )

        return {
            "status": HTTP_202_ACCEPTED,
            "message": "SignUp successful",
        }
    except (
        BrokerConnectionError,
        ConnectionError,
        TimeoutError,
        *DATABASE_UNAVAILABLE,
    ) as e:
        raise HTTPException(
            HTTP_503_SERVICE_UNAVAILABLE,
            "Signup failed, try again later",
        ) from e


class UserSubscribeRequest(BaseModel):
    user_id: str
    phone: str


@user_router.post("/subscribe")
async def subscribe(payload: UserSubscribeRequest) -> dict[str, int | str]:
    try:
        # Publishes event for user subscribing to a service
        notification_id = await asyncio.to_thread(
            create_notification,
            UserEvents.SUBSCRIBE.name,
            payload.user_id,
            "sms",
            payload.phone,
        )
        if notification_id:
            await publish(
                send_sms,
                notification_id=notification_id,
                event_type=UserEvents.SUBSCRIBE.name,
                user_id=payload.user_id,
                phone=payload.phone,
            )

        return {
            "status": HTTP_202_ACCEPTED,
            "message": "Subscription successful",
        }

    except (
        BrokerConnectionError,
        ConnectionError,
        TimeoutError,
        *DATABASE_UNAVAILABLE,
    ) as e:
        raise HTTPException(
            HTTP_503_SERVICE_UNAVAILABLE,
            "Subscribing failed, try again later",
        ) from e
