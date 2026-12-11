"""get_courses_of_professor: one SQL function. main.py loads it with get_function("get_courses_of_professor")."""

from website.functions.db import run_query

# The courses of a professor, with the number of enrolled students.
def get_courses_of_professor(id_professeur):
    return run_query(
        """SELECT c.id_cours, c.nom_cours, c.coefficient,
                  (SELECT COUNT(*) FROM inscription i WHERE i.id_cours = c.id_cours) AS nb_students
           FROM cours c
           WHERE c.id_professeur = %s
           ORDER BY c.nom_cours""",
        (id_professeur,),
    )
