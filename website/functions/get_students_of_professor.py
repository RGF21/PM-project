"""get_students_of_professor: one SQL function. main.py loads it with get_function("get_students_of_professor")."""

from website.functions.db import run_query

# The students enrolled in at least one course of the professor.
# "search" can be empty: then we return all of them.
def get_students_of_professor(id_professeur, search=""):
    sql = """SELECT u.id_utilisateur, u.nom, u.prenom, u.email,
                    e.numero_etudiant, e.classe
             FROM utilisateur u
             JOIN etudiant e ON e.id_utilisateur = u.id_utilisateur
             WHERE u.id_utilisateur IN (
                 SELECT i.id_etudiant
                 FROM inscription i
                 JOIN cours c ON c.id_cours = i.id_cours
                 WHERE c.id_professeur = %s)"""
    params = [id_professeur]
    if search != "":
        sql += """ AND (u.nom ILIKE %s OR u.prenom ILIKE %s OR u.email ILIKE %s
                        OR e.numero_etudiant ILIKE %s OR e.classe ILIKE %s)"""
        params += ["%" + search + "%"] * 5
    sql += " ORDER BY u.nom, u.prenom"
    return run_query(sql, params)
