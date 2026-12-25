"""Orders service: owns the orders and asks the catalog to reserve stock."""
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

from catalog_client import CatalogError, CatalogUnavailable


def create_app(store, catalog):
    app = Flask(__name__)
    # Adds /metrics with the number and duration of requests for Prometheus
    PrometheusMetrics(app, group_by="endpoint")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/ready")
    def ready():
        """Succeeds only when the database answers."""
        store.ping()
        return jsonify(status="ready")

    @app.get("/orders")
    def orders():
        return jsonify(store.latest())

    @app.post("/orders")
    def create_order():
        data = request.get_json(silent=True) or {}
        customer = str(data.get("customer") or "").strip()
        product_id, quantity = data.get("product_id"), data.get("quantity")
        if not customer:
            return jsonify(error="Please enter your name"), 400
        if type(product_id) is not int:
            return jsonify(error="Please choose a product"), 400
        if type(quantity) is not int or quantity < 1:
            return jsonify(error="Quantity must be a positive number"), 400

        # First take the items out of stock, then save the order
        try:
            product = catalog.reserve(product_id, quantity)
        except CatalogError as error:
            return jsonify(error=str(error)), error.status
        except CatalogUnavailable:
            return jsonify(error="The catalog is not available"), 503
        try:
            order = store.add(
                customer, product["name"], quantity, product["price"] * quantity
            )
        except Exception:
            catalog.release(product_id, quantity)
            raise
        return jsonify(order), 201

    return app
