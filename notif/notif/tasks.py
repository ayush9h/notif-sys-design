import time

import dramatiq

from notif.broker import rabbitmq_broker


# send task to queue = email
@dramatiq.actor(queue_name="email", broker=rabbitmq_broker)
def send_mail(event_type: str, user_id: str, email: str):
    print(f"Proccessing email notification for:{email}")
    # simulate the prcessing time
    time.sleep(2)
    print("Success")


# send task to queue = email
@dramatiq.actor(queue_name="sms", broker=rabbitmq_broker)
def send_sms(event_type: str, user_id: str, phone: str):
    print(f"Proccessing phone notification for:{phone}")
    # simulate the prcessing time
    time.sleep(2)
    print("Success")
