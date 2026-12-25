"""Starts the orders service."""
import os
import signal
import sys
import time

import psycopg
from waitress import serve

from app import create_app
from catalog_client import CatalogClient
from db import pool
from store import OrderStore


def wait_for_database(store):
    """The database may start after this service, so try for one minute."""
    for _ in range(30):
        try:
            store.create_tables()
            return
        except psycopg.OperationalError as error:
            print(f"Database not ready: {error}", flush=True)
            time.sleep(2)
    sys.exit("Could not reach the database")


if __name__ == "__main__":
    # Kubernetes sends SIGTERM to stop a pod: exit cleanly when it arrives
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    orders = OrderStore()
    wait_for_database(orders)
    client = CatalogClient(os.environ["CATALOG_URL"])
    print("Orders service listening on port 5002", flush=True)
    try:
        serve(create_app(orders, client), host="0.0.0.0", port=5002, threads=8)
    finally:
        pool.close()
