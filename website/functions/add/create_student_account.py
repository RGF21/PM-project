"""create_student_account: one SQL function. main.py loads it with get_function("create_student_account")."""

from website.functions.db import get_connection

# Creates a student account: one row in "utilisateur" + one row in "etudiant".
# Both rows are saved together (same connection = same transaction).
def create_student_account(nom, prenom, email, password_hash, numero_etudiant, classe):
    with get_connection() as conn:
        row = conn.execute(
            """INSERT INTO utilisateur (nom, prenom, email, mot_de_passe_hash, role)
               VALUES (%s, %s, %s, %s, 'etudiant') RETURNING id_utilisateur""",
            (nom, prenom, email, password_hash),
        ).fetchone()
        conn.execute(
            "INSERT INTO etudiant (id_utilisateur, numero_etudiant, classe) VALUES (%s, %s, %s)",
            (row["id_utilisateur"], numero_etudiant, classe),
        )
        return row["id_utilisateur"]
