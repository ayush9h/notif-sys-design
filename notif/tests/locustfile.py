from locust import FastHttpUser, between, task


class UserRoutes(FastHttpUser):
    wait_time = between(0.5, 1.5)

    @task
    def check_route(self):
        self.client.post("/sign_up")
        # self.client.post("/subscribe")
