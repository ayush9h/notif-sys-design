import logging

logger = logging.getLogger(__name__)


def send_sms_provider(
    phone: str,
    event_type: str,
    idempotency_key: str,
):
    logger.info("SMS %s sent for=%s", event_type, phone)
