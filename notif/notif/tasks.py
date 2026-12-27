import logging

import dramatiq

from notif.broker import rabbitmq_broker

logger = logging.getLogger(__name__)


# send task to queue = email
@dramatiq.actor(
    queue_name="email",
    broker=rabbitmq_broker,
    max_retries=3,
    min_backoff=2_000,
    max_backoff=30_000,
    on_retry_exhausted="record_failed_message",
)
def send_mail(event_type: str, user_id: str, email: str):
    logger.info("Proccessing email notification for=%s", email)
    logger.info("Success")


# send task to queue = email
@dramatiq.actor(
    queue_name="sms",
    broker=rabbitmq_broker,
    max_retries=3,
    min_backoff=2_000,
    max_backoff=30_000,
    on_retry_exhausted="record_failed_message",
)
def send_sms(event_type: str, user_id: str, phone: str):
    logger.info("Proccessing phone notification for=%s", phone)
    logger.info("Success")


# Dead letters


@dramatiq.actor(
    broker=rabbitmq_broker,
    queue_name="dead_letters",
)
def record_failed_message(message_data: dict, retry_info: dict):
    logger.error(
        "Notification permanently failed. Message=%s RetryInfo=%s",
        message_data,
        retry_info,
    )
