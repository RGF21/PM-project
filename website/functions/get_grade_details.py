"""get_grade_details: one SQL function. main.py loads it with get_function("get_grade_details")."""

from website.functions.db import run_one

# The details of ONE grade of a student (course, evaluation, professor...).
def get_grade_details(id_etudiant, id_evaluation):
    return run_one(
        """SELECT n.valeur_note, n.commentaire,
                  e.titre, e.date, e.type, c.nom_cours,
                  u.prenom || ' ' || u.nom AS nom_professeur
           FROM note n
           JOIN evaluation e ON e.id_evaluation = n.id_evaluation
           JOIN cours c ON c.id_cours = e.id_cours
           JOIN utilisateur u ON u.id_utilisateur = c.id_professeur
           WHERE n.id_etudiant = %s AND n.id_evaluation = %s""",
        (id_etudiant, id_evaluation),
    )
