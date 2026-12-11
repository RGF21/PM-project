"""wait_for_database: one SQL function. main.py loads it with get_function("wait_for_database")."""

import time

import psycopg

from website.functions.db import get_connection

# Waits until PostgreSQL accepts connections (used when Docker starts).
def wait_for_database():
    for attempt in range(1, 31):
        try:
            get_connection().close()
            print("Database is ready.")
            return
        except psycopg.OperationalError:
            print("Database not ready yet, trying again...")
            time.sleep(2)
    raise SystemExit("The database never became ready.")
