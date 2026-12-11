"""get_student: one SQL function. main.py loads it with get_function("get_student")."""

from website.functions.db import run_one

# Finds one student (user + student data) by id. Returns None if not found.
def get_student(id_etudiant):
    return run_one(
        """SELECT u.id_utilisateur, u.nom, u.prenom, u.prenom || ' ' || u.nom AS nom_complet,
                  u.email, e.numero_etudiant, e.classe
           FROM utilisateur u
           JOIN etudiant e ON e.id_utilisateur = u.id_utilisateur
           WHERE u.id_utilisateur = %s""",
        (id_etudiant,),
    )
