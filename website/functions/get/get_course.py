"""get_course: one SQL function. main.py loads it with get_function("get_course")."""

from website.functions.db import run_one

# One course (or None if it does not exist).
def get_course(id_cours):
    return run_one("SELECT id_cours, nom_cours FROM cours WHERE id_cours = %s", (id_cours,))
