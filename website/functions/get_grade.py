"""get_grade: one SQL function. main.py loads it with get_function("get_grade")."""

from website.functions.db import run_one

# One grade (one student + one evaluation). Returns None if it does not exist.
def get_grade(id_etudiant, id_evaluation):
    return run_one(
        "SELECT * FROM note WHERE id_etudiant = %s AND id_evaluation = %s",
        (id_etudiant, id_evaluation),
    )
