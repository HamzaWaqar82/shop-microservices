"""Catalog service: owns the products and their stock."""
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics


def create_app(store):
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

    @app.get("/products")
    def products():
        return jsonify(store.all())

    @app.get("/products/<int:product_id>")
    def product(product_id):
        found = store.get(product_id)
        if found is None:
            return jsonify(error="Product not found"), 404
        return jsonify(found)

    @app.post("/products/<int:product_id>/reserve")
    def reserve(product_id):
        """Take items out of stock. The orders service calls this."""
        quantity = (request.get_json(silent=True) or {}).get("quantity")
        if type(quantity) is not int or quantity < 1:
            return jsonify(error="Quantity must be a positive number"), 400
        if store.get(product_id) is None:
            return jsonify(error="Product not found"), 404
        reserved = store.reserve(product_id, quantity)
        if reserved is None:
            return jsonify(error="Not enough stock"), 409
        return jsonify(reserved)

    @app.post("/products/<int:product_id>/release")
    def release(product_id):
        """Put items back when an order could not be saved."""
        quantity = (request.get_json(silent=True) or {}).get("quantity")
        if type(quantity) is not int or quantity < 1:
            return jsonify(error="Quantity must be a positive number"), 400
        store.release(product_id, quantity)
        return jsonify(status="released")

    return app
