import os

import dramatiq
from dramatiq.brokers.rabbitmq import RabbitmqBroker

RABBITMQ_URL = os.getenv("RABBIT_URL", "amqp://guest:guest1234@rabbitmq:5672")
rabbitmq_broker = RabbitmqBroker(url=RABBITMQ_URL, confirm_delivery=True)
dramatiq.set_broker(rabbitmq_broker)
