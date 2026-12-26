from locust import HttpUser, task


class UserRoutes(HttpUser):
    @task
    def check_route(self):
        self.client.get("/")
        self.client.get("/info")
