"""create_admin_account: one SQL function. main.py loads it with get_function("create_admin_account")."""

from website.functions.db import run_change

# Creates the admin account (only a row in "utilisateur", role 'admin').
def create_admin_account(nom, prenom, email, password_hash):
    run_change(
        """INSERT INTO utilisateur (nom, prenom, email, mot_de_passe_hash, role)
           VALUES (%s, %s, %s, %s, 'admin')""",
        (nom, prenom, email, password_hash),
    )
