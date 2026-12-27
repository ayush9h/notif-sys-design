from locust import FastHttpUser, between, task


class UserRoutes(FastHttpUser):
    wait_time = between(0.5, 1.5)

    @task
    def check_route(self):
        self.client.post(
            "/v1/user/signup",
            json={"user_id": "dummy-1234", "email": "test@example.com"},
        )
        self.client.post(
            "/v1/user/subscribe",
            json={"user_id": "dummy-1234", "phone": "+91 999999999"},
        )
