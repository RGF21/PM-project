"""professor_owns_evaluation: checks a professor id. main.py loads it with get_function. Does not run SQL."""

# True if this professor teaches the course of this evaluation
# (the evaluation comes from get_evaluation()).
def professor_owns_evaluation(id_professeur, evaluation):
    return evaluation["id_professeur"] == id_professeur
