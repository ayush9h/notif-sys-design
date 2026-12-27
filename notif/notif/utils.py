import asyncio
from enum import Enum, auto

from dramatiq.errors import BrokerConnectionError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    wait_random,
)


# static definitions for application events
class UserEvents(Enum):
    SIGNUP = auto()
    SUBSCRIBE = auto()


# Retry mechanism for publishing events to Rabbit Queue
@retry(
    retry=retry_if_exception_type(
        (
            BrokerConnectionError,
            ConnectionError,
            TimeoutError,
            OSError,
        )
    ),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=5) + wait_random(0, 0.2),
    reraise=True,
)
async def publish(actor, **kwargs):
    """
    Sends the event to the respective queue for further processing
    """
    return await asyncio.to_thread(actor.send, **kwargs)
