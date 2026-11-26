import pytest

from app import create_app, db
from app.models import Evaluation, Utilisateur
from app.seed import seed_demo_data


@pytest.fixture()
def app():
    app = create_app("config.TestingConfig")
    with app.app_context():
        db.create_all()
        seed_demo_data()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, email, password):
    return client.post("/login", data={"email": email, "password": password})


@pytest.fixture()
def as_student(client):
    login(client, "alex.student@school.lu", "Student123!")
    return client


@pytest.fixture()
def as_prof(client):
    login(client, "prof.martin@school.lu", "Prof123!")
    return client


def user_id(email):
    return db.session.execute(db.select(Utilisateur).filter_by(email=email)).scalar_one().id_utilisateur


def evaluation_id(titre):
    return db.session.execute(db.select(Evaluation).filter_by(titre=titre)).scalar_one().id_evaluation
