"""database.py - everything that talks to PostgreSQL.

We use plain SQL with psycopg. Every function does ONE small job.
Values typed by users are always passed with %s placeholders (never
glued into the SQL text), so SQL injection is not possible.
"""
import os
import time

import psycopg
from psycopg.rows import dict_row


# ---------------------------------------------------------------------------
# 1. Connection and basic helpers
# ---------------------------------------------------------------------------

# Opens a new connection to PostgreSQL. Rows come back as dictionaries.
def get_connection():
    url = os.environ.get("DATABASE_URL", "postgresql://app:changeme@localhost:5432/grades")
    return psycopg.connect(url, row_factory=dict_row)


# Runs a SELECT and returns ALL rows (a list of dictionaries).
def run_query(sql, params=()):
    with get_connection() as conn:
        return conn.execute(sql, params).fetchall()


# Runs a query and returns only the FIRST row (or None if there is no row).
def run_one(sql, params=()):
    with get_connection() as conn:
        return conn.execute(sql, params).fetchone()


# Runs an INSERT / UPDATE (nothing to return). The "with" saves the change.
def run_change(sql, params=()):
    with get_connection() as conn:
        conn.execute(sql, params)


# Waits until PostgreSQL accepts connections (used when Docker starts).
def wait_for_database():
    for attempt in range(1, 31):
        try:
            get_connection().close()
            print("Database is ready.")
            return
        except psycopg.OperationalError:
            print("Database not ready yet, trying again...")
            time.sleep(2)
    raise SystemExit("The database never became ready.")


# Creates the 7 tables by running the file schema.sql.
def create_tables():
    folder = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(folder, "schema.sql"), encoding="utf-8") as file:
        sql_text = file.read()
    run_change(sql_text)
    print("Tables are ready.")


# ---------------------------------------------------------------------------
# 2. Users
# ---------------------------------------------------------------------------

# The columns we load for a user (nom_complet = "first name + last name").
USER_COLUMNS = """
    SELECT id_utilisateur, nom, prenom, prenom || ' ' || nom AS nom_complet,
           email, mot_de_passe_hash, role
    FROM utilisateur
"""


# Finds a user by e-mail (used at login). Returns None if not found.
def find_user_by_email(email):
    return run_one(USER_COLUMNS + " WHERE email = %s", (email,))


# Finds a user by id (used to know who is logged in). Returns None if not found.
def get_user_by_id(id_utilisateur):
    return run_one(USER_COLUMNS + " WHERE id_utilisateur = %s", (id_utilisateur,))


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


# ---------------------------------------------------------------------------
# 3. Student pages: grades of one student
# ---------------------------------------------------------------------------

# All grades of ONE student, with the evaluation and the course.
def get_grades_of_student(id_etudiant):
    return run_query(
        """SELECT n.id_evaluation, n.valeur_note, n.commentaire,
                  e.titre, e.date, e.type,
                  c.id_cours, c.nom_cours, c.coefficient
           FROM note n
           JOIN evaluation e ON e.id_evaluation = n.id_evaluation
           JOIN cours c ON c.id_cours = e.id_cours
           WHERE n.id_etudiant = %s
           ORDER BY c.nom_cours, e.date, e.titre""",
        (id_etudiant,),
    )


# The details of ONE grade of a student (course, evaluation, professor...).
def get_grade_details(id_etudiant, id_evaluation):
    return run_one(
        """SELECT n.valeur_note, n.commentaire,
                  e.titre, e.date, e.type, c.nom_cours,
                  u.prenom || ' ' || u.nom AS nom_professeur
           FROM note n
           JOIN evaluation e ON e.id_evaluation = n.id_evaluation
           JOIN cours c ON c.id_cours = e.id_cours
           JOIN utilisateur u ON u.id_utilisateur = c.id_professeur
           WHERE n.id_etudiant = %s AND n.id_evaluation = %s""",
        (id_etudiant, id_evaluation),
    )


# ---------------------------------------------------------------------------
# 4. Professor pages: courses, evaluations, students
# ---------------------------------------------------------------------------

# The courses of a professor, with the number of enrolled students.
def get_courses_of_professor(id_professeur):
    return run_query(
        """SELECT c.id_cours, c.nom_cours, c.coefficient,
                  (SELECT COUNT(*) FROM inscription i WHERE i.id_cours = c.id_cours) AS nb_students
           FROM cours c
           WHERE c.id_professeur = %s
           ORDER BY c.nom_cours""",
        (id_professeur,),
    )


# The courses of a professor in which ONE given student is enrolled.
def get_courses_shared_with_student(id_professeur, id_etudiant):
    return run_query(
        """SELECT c.id_cours, c.nom_cours
           FROM cours c
           JOIN inscription i ON i.id_cours = c.id_cours
           WHERE c.id_professeur = %s AND i.id_etudiant = %s
           ORDER BY c.nom_cours""",
        (id_professeur, id_etudiant),
    )


# The evaluations of one course, with how many grades were entered.
def get_evaluations_of_course(id_cours):
    return run_query(
        """SELECT e.id_evaluation, e.titre, e.date, e.type,
                  (SELECT COUNT(*) FROM note n WHERE n.id_evaluation = e.id_evaluation) AS nb_grades
           FROM evaluation e
           WHERE e.id_cours = %s
           ORDER BY e.date""",
        (id_cours,),
    )


# All evaluations of all the courses of a professor (for the "New grade" list).
def get_evaluations_of_professor(id_professeur):
    return run_query(
        """SELECT e.id_evaluation, e.titre, e.date, c.id_cours, c.nom_cours
           FROM evaluation e
           JOIN cours c ON c.id_cours = e.id_cours
           WHERE c.id_professeur = %s
           ORDER BY c.nom_cours, e.date""",
        (id_professeur,),
    )


# One evaluation with its course name and the id of the professor who teaches it.
def get_evaluation(id_evaluation):
    return run_one(
        """SELECT e.id_evaluation, e.titre, e.date, e.type, e.id_cours,
                  c.nom_cours, c.id_professeur
           FROM evaluation e
           JOIN cours c ON c.id_cours = e.id_cours
           WHERE e.id_evaluation = %s""",
        (id_evaluation,),
    )


# True if this professor teaches the course of this evaluation
# (the evaluation comes from get_evaluation()).
def professor_owns_evaluation(id_professeur, evaluation):
    return evaluation["id_professeur"] == id_professeur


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


# For the "New grade" list: which course of the professor each student is in.
# Returns rows (id_etudiant, id_cours), one row per enrolment.
def get_enrolments_of_professor(id_professeur):
    return run_query(
        """SELECT i.id_etudiant, i.id_cours
           FROM inscription i
           JOIN cours c ON c.id_cours = i.id_cours
           WHERE c.id_professeur = %s
           ORDER BY i.id_etudiant, i.id_cours""",
        (id_professeur,),
    )


# The students enrolled in one course.
def get_students_of_course(id_cours):
    return run_query(
        """SELECT u.id_utilisateur, u.nom, u.prenom, e.numero_etudiant
           FROM utilisateur u
           JOIN etudiant e ON e.id_utilisateur = u.id_utilisateur
           JOIN inscription i ON i.id_etudiant = e.id_utilisateur
           WHERE i.id_cours = %s
           ORDER BY u.nom, u.prenom""",
        (id_cours,),
    )


# True if the student is enrolled in the course.
def is_enrolled(id_etudiant, id_cours):
    row = run_one(
        "SELECT 1 AS found FROM inscription WHERE id_etudiant = %s AND id_cours = %s",
        (id_etudiant, id_cours),
    )
    return row is not None


# ---------------------------------------------------------------------------
# 5. Grades: read, add, update
# ---------------------------------------------------------------------------

# One grade (one student + one evaluation). Returns None if it does not exist.
def get_grade(id_etudiant, id_evaluation):
    return run_one(
        "SELECT * FROM note WHERE id_etudiant = %s AND id_evaluation = %s",
        (id_etudiant, id_evaluation),
    )


# All the grades of one evaluation.
def get_grades_of_evaluation(id_evaluation):
    return run_query("SELECT * FROM note WHERE id_evaluation = %s", (id_evaluation,))


# Inserts a new grade.
def add_grade(id_etudiant, id_evaluation, valeur_note, commentaire):
    run_change(
        """INSERT INTO note (id_etudiant, id_evaluation, valeur_note, commentaire)
           VALUES (%s, %s, %s, %s)""",
        (id_etudiant, id_evaluation, valeur_note, commentaire),
    )


# Changes the value and the comment of an existing grade.
def update_grade(id_etudiant, id_evaluation, valeur_note, commentaire):
    run_change(
        """UPDATE note
           SET valeur_note = %s, commentaire = %s, date_saisie = now()
           WHERE id_etudiant = %s AND id_evaluation = %s""",
        (valeur_note, commentaire, id_etudiant, id_evaluation),
    )


# ---------------------------------------------------------------------------
# 6. Admin pages: users, courses, enrolments
# ---------------------------------------------------------------------------

# All the users (students, professors and admins), sorted by role then name.
def get_all_users():
    return run_query(
        """SELECT id_utilisateur, nom, prenom, prenom || ' ' || nom AS nom_complet,
                  email, role
           FROM utilisateur
           ORDER BY role, nom, prenom"""
    )


# All the students (for the "enrol a student" lists).
def get_all_students():
    return run_query(
        """SELECT u.id_utilisateur, u.nom, u.prenom, e.numero_etudiant
           FROM utilisateur u
           JOIN etudiant e ON e.id_utilisateur = u.id_utilisateur
           ORDER BY u.nom, u.prenom"""
    )


# All the courses with the name of their professor.
def get_all_courses():
    return run_query(
        """SELECT c.id_cours, c.nom_cours, c.coefficient,
                  u.prenom || ' ' || u.nom AS nom_professeur
           FROM cours c
           JOIN utilisateur u ON u.id_utilisateur = c.id_professeur
           ORDER BY c.nom_cours"""
    )


# One course (or None if it does not exist).
def get_course(id_cours):
    return run_one("SELECT id_cours, nom_cours FROM cours WHERE id_cours = %s", (id_cours,))


# True if a student already uses this student number.
def student_number_exists(numero_etudiant):
    row = run_one("SELECT 1 AS found FROM etudiant WHERE numero_etudiant = %s", (numero_etudiant,))
    return row is not None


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


# Creates the admin account (only a row in "utilisateur", role 'admin').
def create_admin_account(nom, prenom, email, password_hash):
    run_change(
        """INSERT INTO utilisateur (nom, prenom, email, mot_de_passe_hash, role)
           VALUES (%s, %s, %s, %s, 'admin')""",
        (nom, prenom, email, password_hash),
    )


# Enrols a student in a course (nothing happens if he is already enrolled).
def add_enrolment(id_etudiant, id_cours):
    run_change(
        """INSERT INTO inscription (id_etudiant, id_cours) VALUES (%s, %s)
           ON CONFLICT DO NOTHING""",
        (id_etudiant, id_cours),
    )


# Removes the enrolment of a student in a course (his old grades are kept).
def remove_enrolment(id_etudiant, id_cours):
    run_change(
        "DELETE FROM inscription WHERE id_etudiant = %s AND id_cours = %s",
        (id_etudiant, id_cours),
    )
