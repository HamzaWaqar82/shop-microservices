"""Unit tests for the catalog service. A small fake replaces the database."""
import pytest

from app import create_app


class FakeStore:
    def __init__(self):
        self.items = {1: {"id": 1, "name": "Mouse", "price": 3200, "stock": 5}}

    def ping(self):
        pass

    def all(self):
        return list(self.items.values())

    def get(self, product_id):
        return self.items.get(product_id)

    def reserve(self, product_id, quantity):
        item = self.items[product_id]
        if item["stock"] < quantity:
            return None
        item["stock"] -= quantity
        return item

    def release(self, product_id, quantity):
        self.items[product_id]["stock"] += quantity


@pytest.fixture
def client():
    return create_app(FakeStore()).test_client()


def test_health(client):
    assert client.get("/health").status_code == 200


def test_products_are_listed(client):
    assert client.get("/products").json[0]["name"] == "Mouse"


def test_unknown_product_returns_404(client):
    assert client.get("/products/99").status_code == 404


def test_reserve_lowers_the_stock(client):
    response = client.post("/products/1/reserve", json={"quantity": 2})
    assert response.status_code == 200
    assert response.json["stock"] == 3


def test_reserve_more_than_the_stock_is_refused(client):
    response = client.post("/products/1/reserve", json={"quantity": 6})
    assert response.status_code == 409
    assert client.get("/products/1").json["stock"] == 5


@pytest.mark.parametrize("quantity", [0, -1, "two", None, True])
def test_wrong_quantity_is_refused(client, quantity):
    response = client.post("/products/1/reserve", json={"quantity": quantity})
    assert response.status_code == 400


def test_release_puts_the_stock_back(client):
    client.post("/products/1/reserve", json={"quantity": 2})
    client.post("/products/1/release", json={"quantity": 2})
    assert client.get("/products/1").json["stock"] == 5


def test_metrics_are_available_for_prometheus(client):
    client.get("/products")
    assert b"flask_http_request_duration_seconds" in client.get("/metrics").data
