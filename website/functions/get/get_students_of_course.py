"""get_students_of_course: one SQL function. main.py loads it with get_function("get_students_of_course")."""

from website.functions.db import run_query

# The students enrolled in one course.
def get_students_of_course(id_cours):
    return run_query(
        """SELECT u.id_utilisateur, u.nom, u.prenom, e.numero_etudiant
           FROM utilisateur u
           JOIN etudiant e ON e.id_utilisateur = u.id_utilisateur
           JOIN inscription i ON i.id_etudiant = e.id_utilisateur
           WHERE i.id_cours = %s
           ORDER BY u.nom, u.prenom""",
        (id_cours,),
    )
