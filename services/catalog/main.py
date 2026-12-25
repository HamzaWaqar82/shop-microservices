"""Starts the catalog service."""
import signal
import sys
import time

import psycopg
from waitress import serve

from app import create_app
from db import pool
from store import ProductStore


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
    products = ProductStore()
    wait_for_database(products)
    print("Catalog service listening on port 5001", flush=True)
    try:
        serve(create_app(products), host="0.0.0.0", port=5001, threads=8)
    finally:
        pool.close()
