"""Reads and writes products in PostgreSQL."""
from db import connect

PRODUCTS = [
    ("Mechanical keyboard", 8500, 5000),
    ("Wireless mouse", 3200, 5000),
    ("USB-C hub", 4600, 5000),
    ("Laptop stand", 2900, 5000),
    ("Webcam", 6400, 3),
]


class ProductStore:
    def create_tables(self):
        with connect() as conn:
            # The lock stops two pods from filling the table at the same time
            conn.execute("SELECT pg_advisory_xact_lock(1)")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS products (
                       id SERIAL PRIMARY KEY,
                       name TEXT NOT NULL,
                       price INTEGER NOT NULL,
                       stock INTEGER NOT NULL CHECK (stock >= 0)
                   )"""
            )
            count = conn.execute("SELECT count(*) AS n FROM products").fetchone()
            if count["n"] == 0:
                for item in PRODUCTS:
                    conn.execute(
                        "INSERT INTO products (name, price, stock) VALUES (%s, %s, %s)",
                        item,
                    )

    def ping(self):
        with connect() as conn:
            conn.execute("SELECT 1")

    def all(self):
        with connect() as conn:
            return conn.execute(
                "SELECT id, name, price, stock FROM products ORDER BY id"
            ).fetchall()

    def get(self, product_id):
        with connect() as conn:
            return conn.execute(
                "SELECT id, name, price, stock FROM products WHERE id = %s",
                (product_id,),
            ).fetchone()

    def reserve(self, product_id, quantity):
        """One statement checks and lowers the stock, so it can never go below 0."""
        with connect() as conn:
            return conn.execute(
                """UPDATE products SET stock = stock - %s
                   WHERE id = %s AND stock >= %s
                   RETURNING id, name, price, stock""",
                (quantity, product_id, quantity),
            ).fetchone()

    def release(self, product_id, quantity):
        with connect() as conn:
            conn.execute(
                "UPDATE products SET stock = stock + %s WHERE id = %s",
                (quantity, product_id),
            )
