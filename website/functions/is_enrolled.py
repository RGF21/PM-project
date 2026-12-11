"""is_enrolled: one SQL function. main.py loads it with get_function("is_enrolled")."""

from website.functions.db import run_one

# True if the student is enrolled in the course.
def is_enrolled(id_etudiant, id_cours):
    row = run_one(
        "SELECT 1 AS found FROM inscription WHERE id_etudiant = %s AND id_cours = %s",
        (id_etudiant, id_cours),
    )
    return row is not None
