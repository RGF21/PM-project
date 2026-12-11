"""get_grades_of_evaluation: one SQL function. main.py loads it with get_function("get_grades_of_evaluation")."""

from website.functions.db import run_query

# All the grades of one evaluation.
def get_grades_of_evaluation(id_evaluation):
    return run_query("SELECT * FROM note WHERE id_evaluation = %s", (id_evaluation,))
