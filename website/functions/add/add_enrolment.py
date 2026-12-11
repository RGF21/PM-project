"""add_enrolment: one SQL function. main.py loads it with get_function("add_enrolment")."""

from website.functions.db import run_change

# Enrols a student in a course (nothing happens if he is already enrolled).
def add_enrolment(id_etudiant, id_cours):
    run_change(
        """INSERT INTO inscription (id_etudiant, id_cours) VALUES (%s, %s)
           ON CONFLICT DO NOTHING""",
        (id_etudiant, id_cours),
    )
