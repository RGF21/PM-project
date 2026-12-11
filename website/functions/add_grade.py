"""add_grade: one SQL function. main.py loads it with get_function("add_grade")."""

from website.functions.db import run_change

# Inserts a new grade.
def add_grade(id_etudiant, id_evaluation, valeur_note, commentaire):
    run_change(
        """INSERT INTO note (id_etudiant, id_evaluation, valeur_note, commentaire)
           VALUES (%s, %s, %s, %s)""",
        (id_etudiant, id_evaluation, valeur_note, commentaire),
    )
