import logging

logger = logging.getLogger(__name__)


def send_email_provider(
    email: str,
    event_type: str,
    idempotency_key: str,
):
    logger.info("Email %s sent for=%s", event_type, email)
