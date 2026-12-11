"""get_all_users: one SQL function. main.py loads it with get_function("get_all_users")."""

from website.functions.db import run_query

# All the users (students, professors and admins), sorted by role then name.
def get_all_users():
    return run_query(
        """SELECT id_utilisateur, nom, prenom, prenom || ' ' || nom AS nom_complet,
                  email, role
           FROM utilisateur
           ORDER BY role, nom, prenom"""
    )
