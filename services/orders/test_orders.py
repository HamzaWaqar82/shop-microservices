"""Unit tests for the orders service. Fakes replace the database and the catalog."""
import pytest

from app import create_app
from catalog_client import CatalogError, CatalogUnavailable


class FakeStore:
    def __init__(self):
        self.orders = []
        self.broken = False

    def ping(self):
        pass

    def latest(self):
        return self.orders

    def add(self, customer, product, quantity, total):
        if self.broken:
            raise RuntimeError("database error")
        order = {"id": len(self.orders) + 1, "customer": customer,
                 "product": product, "quantity": quantity, "total": total}
        self.orders.append(order)
        return order


class FakeCatalog:
    def __init__(self):
        self.stock = 5
        self.available = True

    def reserve(self, product_id, quantity):
        if not self.available:
            raise CatalogUnavailable
        if quantity > self.stock:
            raise CatalogError("Not enough stock", 409)
        self.stock -= quantity
        return {"id": product_id, "name": "Mouse", "price": 3200}

    def release(self, product_id, quantity):
        self.stock += quantity


@pytest.fixture
def store():
    return FakeStore()


@pytest.fixture
def catalog():
    return FakeCatalog()


@pytest.fixture
def client(store, catalog):
    return create_app(store, catalog).test_client()


def order(**changes):
    return {"customer": "Sara", "product_id": 1, "quantity": 2, **changes}


def test_order_is_saved_with_the_total_price(client, catalog):
    response = client.post("/orders", json=order())
    assert response.status_code == 201
    assert response.json["total"] == 6400
    assert catalog.stock == 3
    assert client.get("/orders").json[0]["customer"] == "Sara"


def test_order_above_the_stock_is_refused(client, store):
    response = client.post("/orders", json=order(quantity=6))
    assert response.status_code == 409
    assert store.orders == []


@pytest.mark.parametrize("wrong", [
    {"customer": " "}, {"product_id": None}, {"quantity": 0}, {"quantity": "x"},
])
def test_incomplete_order_is_refused(client, catalog, wrong):
    assert client.post("/orders", json=order(**wrong)).status_code == 400
    assert catalog.stock == 5


def test_catalog_failure_gives_a_clear_error(client, catalog):
    catalog.available = False
    assert client.post("/orders", json=order()).status_code == 503


def test_stock_is_returned_when_saving_fails(client, store, catalog):
    store.broken = True
    assert client.post("/orders", json=order()).status_code == 500
    assert catalog.stock == 5
