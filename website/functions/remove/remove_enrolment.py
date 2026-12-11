"""remove_enrolment: one SQL function. main.py loads it with get_function("remove_enrolment")."""

from website.functions.db import run_change

# Removes the enrolment of a student in a course (his old grades are kept).
def remove_enrolment(id_etudiant, id_cours):
    run_change(
        "DELETE FROM inscription WHERE id_etudiant = %s AND id_cours = %s",
        (id_etudiant, id_cours),
    )
