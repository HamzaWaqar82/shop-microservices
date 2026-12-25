"""Reads and writes orders in PostgreSQL."""
from db import connect


class OrderStore:
    def create_tables(self):
        with connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(2)")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS orders (
                       id SERIAL PRIMARY KEY,
                       customer TEXT NOT NULL,
                       product TEXT NOT NULL,
                       quantity INTEGER NOT NULL,
                       total INTEGER NOT NULL,
                       created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                   )"""
            )

    def ping(self):
        with connect() as conn:
            conn.execute("SELECT 1")

    def latest(self):
        with connect() as conn:
            return conn.execute(
                """SELECT id, customer, product, quantity, total
                   FROM orders ORDER BY id DESC LIMIT 20"""
            ).fetchall()

    def add(self, customer, product, quantity, total):
        with connect() as conn:
            return conn.execute(
                """INSERT INTO orders (customer, product, quantity, total)
                   VALUES (%s, %s, %s, %s)
                   RETURNING id, customer, product, quantity, total""",
                (customer, product, quantity, total),
            ).fetchone()
