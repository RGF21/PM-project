"""get_all_courses: one SQL function. main.py loads it with get_function("get_all_courses")."""

from website.functions.db import run_query

# All the courses with the name of their professor.
def get_all_courses():
    return run_query(
        """SELECT c.id_cours, c.nom_cours, c.coefficient,
                  u.prenom || ' ' || u.nom AS nom_professeur
           FROM cours c
           JOIN utilisateur u ON u.id_utilisateur = c.id_professeur
           ORDER BY c.nom_cours"""
    )
