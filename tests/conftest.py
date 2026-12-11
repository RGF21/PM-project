"""Shared test helpers.

The tests need a PostgreSQL database. Give its address in TEST_DATABASE_URL, e.g.
    TEST_DATABASE_URL=postgresql://test:test@localhost:5432/grades_test python -m pytest
WARNING: the tables of that database are deleted and re-created for every test.
"""
import os

import pytest

if "TEST_DATABASE_URL" not in os.environ:
    pytest.exit("Set TEST_DATABASE_URL first (see README, section 'Running the tests').")
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]

from main import app as flask_app, get_function  # noqa: E402  (after DATABASE_URL is set)
from website.functions.db import run_change, run_one  # noqa: E402
from website.seed import ensure_admin_account, seed_demo_data  # noqa: E402

create_tables = get_function("create_tables")
find_user_by_email = get_function("find_user_by_email")


# Deletes all the tables (so each test starts with a clean database).
def drop_tables():
    run_change("DROP TABLE IF EXISTS note, inscription, evaluation, cours, "
               "professeur, etudiant, utilisateur, tentative_pc CASCADE")
    run_change("DROP TYPE IF EXISTS role_utilisateur")


# Before each test: empty database + tables + demo data. Returns the Flask app.
@pytest.fixture()
def app():
    drop_tables()
    create_tables()
    seed_demo_data()
    ensure_admin_account()
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = False    # tests do not send CSRF tokens
    return flask_app


# A fake browser used to call the pages.
@pytest.fixture()
def client(app):
    return app.test_client()


# Logs in with an e-mail and a password.
def login(client, email, password):
    return client.post("/login", data={"email": email, "password": password})


# A browser already logged in as the student Alex.
@pytest.fixture()
def as_student(client):
    login(client, "alex.student@school.lu", "Student123!")
    return client


# A browser already logged in as the professor Martin.
@pytest.fixture()
def as_prof(client):
    login(client, "prof.martin@school.lu", "Prof123!")
    return client


# A browser already logged in as the admin.
@pytest.fixture()
def as_admin(client):
    login(client, "admin@school.lu", "Admin123!")
    return client


# Id of a user from his e-mail.
def user_id(email):
    return find_user_by_email(email)["id_utilisateur"]


# Id of an evaluation from its title.
def evaluation_id(titre):
    row = run_one("SELECT id_evaluation FROM evaluation WHERE titre = %s", (titre,))
    return row["id_evaluation"]


# Reads one grade directly from the database (None if there is none).
def read_grade(id_etudiant, id_evaluation):
    return run_one("SELECT * FROM note WHERE id_etudiant = %s AND id_evaluation = %s",
                   (id_etudiant, id_evaluation))
