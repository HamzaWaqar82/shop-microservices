"""Unit tests for the web service. Fake answers replace the other services."""
import pytest
import requests

import app as web


class Answer:
    def __init__(self, data, status_code=200):
        self.data, self.status_code = data, status_code

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


@pytest.fixture
def client():
    return web.app.test_client()


def test_home_page_shows_the_products(client, monkeypatch):
    products = [{"id": 1, "name": "Mouse", "price": 3200, "stock": 5}]
    monkeypatch.setattr(web.requests, "get", lambda *a, **k: Answer(products))
    page = client.get("/")
    assert page.status_code == 200
    assert b"Mouse" in page.data


def test_order_is_sent_to_the_orders_service(client, monkeypatch):
    sent = {}

    def post(url, json, timeout):
        sent.update(json, url=url)
        return Answer({"id": 7}, 201)

    monkeypatch.setattr(web.requests, "post", post)
    form = {"customer": "Sara", "product_id": "1", "quantity": "2"}
    page = client.post("/orders", data=form)
    assert page.location == "/orders?placed=7"
    assert sent == {"customer": "Sara", "product_id": 1, "quantity": 2,
                    "url": "http://orders:5002/orders"}


def test_refused_order_shows_the_reason(client, monkeypatch):
    refused = Answer({"error": "Not enough stock"}, 409)
    monkeypatch.setattr(web.requests, "post", lambda *a, **k: refused)
    monkeypatch.setattr(web.requests, "get", lambda *a, **k: Answer([]))
    page = client.post("/orders", data={}, follow_redirects=True)
    assert b"Not enough stock" in page.data


def test_unavailable_service_gives_an_error_page(client, monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError

    monkeypatch.setattr(web.requests, "get", fail)
    page = client.get("/")
    assert page.status_code == 503
    assert b"Please try again soon" in page.data


def test_health_reports_the_version(client):
    assert client.get("/health").json == {"status": "ok", "version": "dev"}
