"""get_courses_shared_with_student: one SQL function. main.py loads it with get_function("get_courses_shared_with_student")."""

from website.functions.db import run_query

# The courses of a professor in which ONE given student is enrolled.
def get_courses_shared_with_student(id_professeur, id_etudiant):
    return run_query(
        """SELECT c.id_cours, c.nom_cours
           FROM cours c
           JOIN inscription i ON i.id_cours = c.id_cours
           WHERE c.id_professeur = %s AND i.id_etudiant = %s
           ORDER BY c.nom_cours""",
        (id_professeur, id_etudiant),
    )
