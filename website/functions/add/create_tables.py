"""create_tables: one SQL function. main.py loads it with get_function("create_tables")."""

import os

from website.functions.db import run_change

# Creates the 7 tables (+ the login lock table) by running the file schema.sql.
def create_tables():
    # This file is in website/functions/add/. schema.sql is in website/.
    website_folder = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with open(os.path.join(website_folder, "schema.sql"), encoding="utf-8") as file:
        sql_text = file.read()
    run_change(sql_text)
    print("Tables are ready.")
