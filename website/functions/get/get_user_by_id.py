"""get_user_by_id: one SQL function. main.py loads it with get_function("get_user_by_id")."""

from website.functions.db import run_one

# Finds a user by id (used to know who is logged in). Returns None if not found.
def get_user_by_id(id_utilisateur):
    return run_one(
        """SELECT id_utilisateur, nom, prenom, prenom || ' ' || nom AS nom_complet,
                  email, mot_de_passe_hash, role, jeton_session
           FROM utilisateur
           WHERE id_utilisateur = %s""",
        (id_utilisateur,),
    )
