from uuid import uuid4

from locust import FastHttpUser, between, task


class UserRoutes(FastHttpUser):
    wait_time = between(0.5, 1.5)

    @task
    def check_route(self):

        user_id = str(uuid4())
        self.client.post(
            "/v1/user/signup",
            json={"user_id": user_id, "email": "test@example.com"},
        )
        self.client.post(
            "/v1/user/subscribe",
            json={"user_id": user_id, "phone": "+91 999999999"},
        )
