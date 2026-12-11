"""get_evaluations_of_course: one SQL function. main.py loads it with get_function("get_evaluations_of_course")."""

from website.functions.db import run_query

# The evaluations of one course, with how many grades were entered.
def get_evaluations_of_course(id_cours):
    return run_query(
        """SELECT e.id_evaluation, e.titre, e.date, e.type,
                  (SELECT COUNT(*) FROM note n WHERE n.id_evaluation = e.id_evaluation) AS nb_grades
           FROM evaluation e
           WHERE e.id_cours = %s
           ORDER BY e.date""",
        (id_cours,),
    )
