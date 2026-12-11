"""get_evaluations_of_professor: one SQL function. main.py loads it with get_function("get_evaluations_of_professor")."""

from website.functions.db import run_query

# All evaluations of all the courses of a professor (for the "New grade" list).
def get_evaluations_of_professor(id_professeur):
    return run_query(
        """SELECT e.id_evaluation, e.titre, e.date, c.id_cours, c.nom_cours
           FROM evaluation e
           JOIN cours c ON c.id_cours = e.id_cours
           WHERE c.id_professeur = %s
           ORDER BY c.nom_cours, e.date""",
        (id_professeur,),
    )
