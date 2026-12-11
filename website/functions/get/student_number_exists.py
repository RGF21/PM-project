"""student_number_exists: one SQL function. main.py loads it with get_function("student_number_exists")."""

from website.functions.db import run_one

# True if a student already uses this student number.
def student_number_exists(numero_etudiant):
    row = run_one("SELECT 1 AS found FROM etudiant WHERE numero_etudiant = %s", (numero_etudiant,))
    return row is not None
