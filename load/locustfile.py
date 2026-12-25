"""Simulated customers for the load test."""
import os
import random

from locust import HttpUser, LoadTestShape, between, task


class Customer(HttpUser):
    """Opens a page about once a second. One action in ten places an order."""
    wait_time = between(0.5, 1.5)

    def on_start(self):
        # A kept-open connection always reaches the same pod. Closing it lets
        # Kubernetes send each request to any pod, including new ones.
        self.client.headers["Connection"] = "close"

    @task(8)
    def products(self):
        self.client.get("/", name="Products page")

    @task(1)
    def orders(self):
        self.client.get("/orders", name="Orders page")

    @task(1)
    def order(self):
        form = {"customer": "Load test", "product_id": random.randint(1, 4), "quantity": 1}
        self.client.post("/orders", data=form, name="Place an order")


if os.environ.get("STEPS"):
    class Steps(LoadTestShape):
        """Raises the load in steps. STEPS="10:60,50:60" is 10 users for 60 s, then 50."""
        steps = [tuple(map(int, s.split(":"))) for s in os.environ["STEPS"].split(",")]

        def tick(self):
            end = 0
            for users, seconds in self.steps:
                end += seconds
                if self.get_run_time() < end:
                    return users, 20
            return None
