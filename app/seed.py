"""Demo data + CLI commands.

    flask --app wsgi seed        # idempotent: does nothing if demo data already exists
    flask --app wsgi init-db     # create tables without migrations (dev/sqlite only)
"""
from datetime import date
from decimal import Decimal

import click

from . import db
from .models import (
    ROLE_ETUDIANT,
    ROLE_PROFESSEUR,
    Cours,
    Etudiant,
    Evaluation,
    Inscription,
    Note,
    Professeur,
    Utilisateur,
)
from .security import hash_password

PROF_PASSWORD = "Prof123!"
STUDENT_PASSWORD = "Student123!"

PROFESSORS = [
    # email, nom, prenom, specialite
    ("prof.martin@school.lu", "Martin", "Claire", "Computer science"),
    ("prof.dupont@school.lu", "Dupont", "Marc", "Mathematics"),
]
STUDENTS = [
    # email, nom, prenom, numero, classe
    ("alex.student@school.lu", "Weber", "Alex", "E2025001", "BTS-CC1"),
    ("emma.student@school.lu", "Schmit", "Emma", "E2025002", "BTS-CC1"),
    ("lucas.student@school.lu", "Muller", "Lucas", "E2025003", "BTS-CC1"),
    ("sofia.student@school.lu", "Rossi", "Sofia", "E2025004", "BTS-CC1"),
]
COURSES = [
    # nom_cours, coefficient, professor email
    ("Python Programming", "3.00", "prof.martin@school.lu"),
    ("Databases", "2.00", "prof.martin@school.lu"),
    ("Mathematics", "2.00", "prof.dupont@school.lu"),
]
EVALUATIONS = [
    # titre, date, type, course
    ("TP1 - Flask basics", date(2026, 10, 6), "Practical", "Python Programming"),
    ("Midterm exam", date(2026, 11, 3), "Exam", "Python Programming"),
    ("MCD/MLD project", date(2026, 10, 20), "Project", "Databases"),
    ("SQL quiz", date(2026, 11, 10), "Quiz", "Databases"),
    ("Test 1 - Algebra", date(2026, 10, 13), "Test", "Mathematics"),
]
INSCRIPTIONS = {
    "alex.student@school.lu": ["Python Programming", "Databases", "Mathematics"],
    "emma.student@school.lu": ["Python Programming", "Databases", "Mathematics"],
    "lucas.student@school.lu": ["Python Programming", "Mathematics"],
    # Sofia is enrolled but has no grades yet -> shows the empty state (US04)
    "sofia.student@school.lu": ["Python Programming", "Databases"],
}
GRADES = [
    # student, evaluation, value, comment
    ("alex.student@school.lu", "TP1 - Flask basics", "15.50", "Good structure, add more comments."),
    ("alex.student@school.lu", "Midterm exam", "13.00", None),
    ("alex.student@school.lu", "MCD/MLD project", "17.00", "Very clear cardinalities."),
    ("alex.student@school.lu", "Test 1 - Algebra", "11.50", "Review matrix multiplication."),
    ("emma.student@school.lu", "TP1 - Flask basics", "18.00", "Excellent work."),
    ("emma.student@school.lu", "MCD/MLD project", "14.00", None),
    ("emma.student@school.lu", "SQL quiz", "16.50", None),
    ("emma.student@school.lu", "Test 1 - Algebra", "9.50", "Needs more practice."),
    ("lucas.student@school.lu", "TP1 - Flask basics", "12.00", None),
    ("lucas.student@school.lu", "Test 1 - Algebra", "14.00", "Good progress."),
]


def seed_demo_data() -> bool:
    """Insert demo data. Returns False (and does nothing) if it already exists."""
    exists = db.session.execute(
        db.select(Utilisateur.id_utilisateur).filter_by(email=PROFESSORS[0][0])
    ).first()
    if exists:
        return False

    prof_hash = hash_password(PROF_PASSWORD)
    student_hash = hash_password(STUDENT_PASSWORD)
    users = {}

    for email, nom, prenom, specialite in PROFESSORS:
        u = Utilisateur(nom=nom, prenom=prenom, email=email,
                        mot_de_passe_hash=prof_hash, role=ROLE_PROFESSEUR)
        u.professeur = Professeur(specialite=specialite)
        db.session.add(u)
        users[email] = u
    for email, nom, prenom, numero, classe in STUDENTS:
        u = Utilisateur(nom=nom, prenom=prenom, email=email,
                        mot_de_passe_hash=student_hash, role=ROLE_ETUDIANT)
        u.etudiant = Etudiant(numero_etudiant=numero, classe=classe)
        db.session.add(u)
        users[email] = u
    db.session.flush()

    courses = {}
    for nom_cours, coef, prof_email in COURSES:
        c = Cours(nom_cours=nom_cours, coefficient=Decimal(coef),
                  id_professeur=users[prof_email].id_utilisateur)
        db.session.add(c)
        courses[nom_cours] = c
    db.session.flush()

    evaluations = {}
    for titre, d, typ, nom_cours in EVALUATIONS:
        e = Evaluation(titre=titre, date=d, type=typ, id_cours=courses[nom_cours].id_cours)
        db.session.add(e)
        evaluations[titre] = e
    db.session.flush()

    for email, course_names in INSCRIPTIONS.items():
        for nom_cours in course_names:
            db.session.add(Inscription(id_etudiant=users[email].id_utilisateur,
                                       id_cours=courses[nom_cours].id_cours))
    for email, titre, value, comment in GRADES:
        db.session.add(Note(id_etudiant=users[email].id_utilisateur,
                            id_evaluation=evaluations[titre].id_evaluation,
                            valeur_note=Decimal(value), commentaire=comment))
    db.session.commit()
    return True


def register_cli(app):
    @app.cli.command("seed")
    def seed_command():
        """Insert demo data (idempotent)."""
        if not app.config.get("SEED_DEMO_DATA", True):
            click.echo("SEED_DEMO_DATA is off - skipping demo data.")
            return
        if seed_demo_data():
            click.echo("Demo data inserted.")
        else:
            click.echo("Demo data already present - nothing to do.")

    @app.cli.command("init-db")
    def init_db_command():
        """Create all tables directly (without Alembic). For local dev only."""
        db.create_all()
        click.echo("Tables created.")
