"""update_grade: one SQL function. main.py loads it with get_function("update_grade")."""

from website.functions.db import run_change

# Changes the value and the comment of an existing grade.
def update_grade(id_etudiant, id_evaluation, valeur_note, commentaire):
    run_change(
        """UPDATE note
           SET valeur_note = %s, commentaire = %s, date_saisie = now()
           WHERE id_etudiant = %s AND id_evaluation = %s""",
        (valeur_note, commentaire, id_etudiant, id_evaluation),
    )
