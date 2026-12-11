"""find_user_by_email: one SQL function. main.py loads it with get_function("find_user_by_email")."""

from website.functions.db import run_one

# Finds a user by e-mail (used at login). Returns None if not found.
def find_user_by_email(email):
    return run_one(
        """SELECT id_utilisateur, nom, prenom, prenom || ' ' || nom AS nom_complet,
                  email, mot_de_passe_hash, role, jeton_session
           FROM utilisateur
           WHERE email = %s""",
        (email,),
    )
