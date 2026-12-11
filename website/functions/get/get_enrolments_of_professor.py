"""get_enrolments_of_professor: one SQL function. main.py loads it with get_function("get_enrolments_of_professor")."""

from website.functions.db import run_query

# For the "New grade" list: which course of the professor each student is in.
# Returns rows (id_etudiant, id_cours), one row per enrolment.
def get_enrolments_of_professor(id_professeur):
    return run_query(
        """SELECT i.id_etudiant, i.id_cours
           FROM inscription i
           JOIN cours c ON c.id_cours = i.id_cours
           WHERE c.id_professeur = %s
           ORDER BY i.id_etudiant, i.id_cours""",
        (id_professeur,),
    )
