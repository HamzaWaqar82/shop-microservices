"""Web service: the pages people use. It gets its data from the other services."""
import os
import signal
import sys

import requests
from flask import Flask, jsonify, redirect, render_template, request, url_for
from prometheus_flask_exporter import PrometheusMetrics
from waitress import serve

CATALOG_URL = os.environ.get("CATALOG_URL", "http://catalog:5001")
ORDERS_URL = os.environ.get("ORDERS_URL", "http://orders:5002")
VERSION = os.environ.get("APP_VERSION", "dev")

app = Flask(__name__)
# Adds /metrics with the number and duration of requests for Prometheus
PrometheusMetrics(app, group_by="endpoint")


@app.context_processor
def shared_values():
    return {"version": VERSION}


@app.errorhandler(requests.RequestException)
def service_unavailable(error):
    app.logger.error("Service call failed: %s", error)
    return render_template("error.html"), 503


@app.get("/health")
def health():
    return jsonify(status="ok", version=VERSION)


@app.get("/")
def home():
    response = requests.get(f"{CATALOG_URL}/products", timeout=5)
    response.raise_for_status()
    return render_template(
        "home.html", products=response.json(), error=request.args.get("error")
    )


@app.get("/orders")
def orders():
    response = requests.get(f"{ORDERS_URL}/orders", timeout=5)
    response.raise_for_status()
    return render_template(
        "orders.html", orders=response.json(), placed=request.args.get("placed")
    )


@app.post("/orders")
def place_order():
    order = {
        "customer": request.form.get("customer", ""),
        "product_id": request.form.get("product_id", type=int),
        "quantity": request.form.get("quantity", type=int),
    }
    response = requests.post(f"{ORDERS_URL}/orders", json=order, timeout=10)
    if response.status_code in (400, 404, 409):
        return redirect(url_for("home", error=response.json()["error"]))
    response.raise_for_status()
    return redirect(url_for("orders", placed=response.json()["id"]))


if __name__ == "__main__":
    # Kubernetes sends SIGTERM to stop a pod: exit cleanly when it arrives
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print("Web service listening on port 5000", flush=True)
    serve(app, host="0.0.0.0", port=5000, threads=8)
