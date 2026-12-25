"""Database connections, with the settings taken from environment variables."""
import os

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

# Opening a connection takes far longer than a query, so keep a few open and reuse them
pool = ConnectionPool(
    min_size=1,
    max_size=8,
    timeout=5,
    open=False,
    # Replace connections that broke, for example after the database restarted
    check=ConnectionPool.check_connection,
    kwargs={
        "host": os.environ.get("DB_HOST"),
        "dbname": os.environ.get("POSTGRES_DB"),
        "user": os.environ.get("POSTGRES_USER"),
        "password": os.environ.get("POSTGRES_PASSWORD"),
        "connect_timeout": 3,
        "row_factory": dict_row,
    },
)


def connect():
    """Borrow a connection from the pool for one piece of work."""
    if pool.closed:
        pool.open()
    return pool.connection()
