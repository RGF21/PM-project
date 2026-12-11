"""get_grades_of_student: one SQL function. main.py loads it with get_function("get_grades_of_student")."""

from website.functions.db import run_query

# All grades of ONE student, with the evaluation and the course.
def get_grades_of_student(id_etudiant):
    return run_query(
        """SELECT n.id_evaluation, n.valeur_note, n.commentaire,
                  e.titre, e.date, e.type,
                  c.id_cours, c.nom_cours, c.coefficient
           FROM note n
           JOIN evaluation e ON e.id_evaluation = n.id_evaluation
           JOIN cours c ON c.id_cours = e.id_cours
           WHERE n.id_etudiant = %s
           ORDER BY c.nom_cours, e.date, e.titre""",
        (id_etudiant,),
    )
