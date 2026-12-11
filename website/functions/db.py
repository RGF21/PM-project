"""db.py - the PostgreSQL helpers shared by every SQL function.

Only four functions live here: get_connection, run_query, run_one, run_change.
Each real SQL function is its own file in a subfolder (add, edit, remove, get, setup).
main.py loads those files with get_function(). It does not load this file.
Values typed by users are always passed with %s placeholders (never
glued into the SQL text), so SQL injection is not possible.
"""
import os

import psycopg
from psycopg.rows import dict_row


# Opens a new connection to PostgreSQL. Rows come back as dictionaries.
def get_connection():
    url = os.environ.get("DATABASE_URL", "postgresql://app:changeme@localhost:5432/grades")
    return psycopg.connect(url, row_factory=dict_row)


# Runs a SELECT and returns ALL rows (a list of dictionaries).
def run_query(sql, params=()):
    with get_connection() as conn:
        return conn.execute(sql, params).fetchall()


# Runs a query and returns only the FIRST row (or None if there is no row).
def run_one(sql, params=()):
    with get_connection() as conn:
        return conn.execute(sql, params).fetchone()


# Runs an INSERT / UPDATE (nothing to return). The "with" saves the change.
def run_change(sql, params=()):
    with get_connection() as conn:
        conn.execute(sql, params)
