"""get_evaluation: one SQL function. main.py loads it with get_function("get_evaluation")."""

from website.functions.db import run_one

# One evaluation with its course name and the id of the professor who teaches it.
def get_evaluation(id_evaluation):
    return run_one(
        """SELECT e.id_evaluation, e.titre, e.date, e.type, e.id_cours,
                  c.nom_cours, c.id_professeur
           FROM evaluation e
           JOIN cours c ON c.id_cours = e.id_cours
           WHERE e.id_evaluation = %s""",
        (id_evaluation,),
    )
