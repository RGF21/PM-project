"""get_all_students: one SQL function. main.py loads it with get_function("get_all_students")."""

from website.functions.db import run_query

# All the students (for the "enrol a student" lists).
def get_all_students():
    return run_query(
        """SELECT u.id_utilisateur, u.nom, u.prenom, e.numero_etudiant
           FROM utilisateur u
           JOIN etudiant e ON e.id_utilisateur = u.id_utilisateur
           ORDER BY u.nom, u.prenom"""
    )
