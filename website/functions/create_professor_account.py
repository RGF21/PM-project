"""create_professor_account: one SQL function. main.py loads it with get_function("create_professor_account")."""

from website.functions.db import get_connection

# Creates a professor account: one row in "utilisateur" + one row in "professeur".
def create_professor_account(nom, prenom, email, password_hash, specialite):
    with get_connection() as conn:
        row = conn.execute(
            """INSERT INTO utilisateur (nom, prenom, email, mot_de_passe_hash, role)
               VALUES (%s, %s, %s, %s, 'professeur') RETURNING id_utilisateur""",
            (nom, prenom, email, password_hash),
        ).fetchone()
        conn.execute(
            "INSERT INTO professeur (id_utilisateur, specialite) VALUES (%s, %s)",
            (row["id_utilisateur"], specialite),
        )
        return row["id_utilisateur"]
