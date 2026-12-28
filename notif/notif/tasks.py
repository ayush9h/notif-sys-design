import logging
from collections.abc import Callable
from datetime import datetime, timezone

import dramatiq
from sqlalchemy import select, update

from notif.broker import rabbitmq_broker
from notif.database import Notification, SessionLocal

logger = logging.getLogger(__name__)


def send_email_provider(
    email: str,
    event_type: str,
    idempotency_key: str,
):
    logger.info("Email %s sent for=%s", event_type, email)


def send_sms_provider(
    phone: str,
    event_type: str,
    idempotency_key: str,
):
    logger.info("SMS %s sent for=%s", event_type, phone)


def deliver_once(
    notification_id: str,
    send: Callable[[], None],
):

    with SessionLocal.begin() as db:
        notification = db.execute(
            select(Notification)
            .where(Notification.notification_id == notification_id)
            .with_for_update()
        ).scalar_one()

        if notification.status == "sent":
            logger.info("Skipping already sent notification=%s", notification_id)
            return

        send()
        notification.status = "sent"
        notification.sent_at = datetime.now(timezone.utc)


# send task to queue = email
@dramatiq.actor(
    queue_name="email",
    broker=rabbitmq_broker,
    max_retries=3,
    min_backoff=2_000,
    max_backoff=30_000,
)
def send_mail(
    notification_id: str,
    event_type: str,
    user_id: str,
    email: str,
):
    deliver_once(
        notification_id,
        lambda: send_email_provider(email, event_type, idempotency_key=notification_id),
    )


# send task to queue = sms
@dramatiq.actor(
    queue_name="sms",
    broker=rabbitmq_broker,
    max_retries=3,
    min_backoff=2_000,
    max_backoff=30_000,
)
def send_sms(
    notification_id: str,
    event_type: str,
    user_id: str,
    phone: str,
):
    deliver_once(
        notification_id,
        lambda: send_sms_provider(phone, event_type, idempotency_key=notification_id),
    )
