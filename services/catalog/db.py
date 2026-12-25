"""Database connection, with the settings taken from environment variables."""
import os

import psycopg
from psycopg.rows import dict_row


def connect():
    """Open a new connection for one piece of work."""
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=3,
        row_factory=dict_row,
    )
