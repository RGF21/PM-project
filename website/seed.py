"""seed.py - puts the demo data (accounts, courses, grades) in the database.

Run by entrypoint.sh at start-up:   python -m website.seed
It does nothing if the demo data is already there.
The admin account is checked separately, so it is also added to an
older database that already has the demo data.
"""
import os
from datetime import date

from main import get_function
from website.auth import ROLE_PROFESSOR, ROLE_STUDENT, hash_password
from website.functions.db import run_change, run_one

# SQL functions loaded by name. main.py looks in website/functions/add, get, and the other folders.
add_grade = get_function("add_grade")
create_admin_account = get_function("create_admin_account")
find_user_by_email = get_function("find_user_by_email")

PROF_PASSWORD = "Prof123!"
STUDENT_PASSWORD = "Student123!"

# The demo admin: email, nom, prenom, password
ADMIN = ("admin@school.lu", "GMS", "Admin", "Admin123!")

PROFESSORS = [
    # email, nom, prenom, specialite
    ("prof.martin@school.lu", "Martin", "Claire", "Computer science"),
    ("prof.dupont@school.lu", "Dupont", "Marc", "Mathematics"),
]
STUDENTS = [
    # email, nom, prenom, numero, classe
    ("alex.student@school.lu", "Weber", "Alex", "E2025001", "BTS-CC1"),
    ("emma.student@school.lu", "Schmit", "Emma", "E2025002", "BTS-CC1"),
    ("lucas.student@school.lu", "Muller", "Lucas", "E2025003", "BTS-CC1"),
    ("sofia.student@school.lu", "Rossi", "Sofia", "E2025004", "BTS-CC1"),
]
COURSES = [
    # nom_cours, coefficient, professor email
    ("Python Programming", "3.00", "prof.martin@school.lu"),
    ("Databases", "2.00", "prof.martin@school.lu"),
    ("Mathematics", "2.00", "prof.dupont@school.lu"),
]
EVALUATIONS = [
    # titre, date, type, course
    ("TP1 - Flask basics", date(2026, 10, 6), "Practical", "Python Programming"),
    ("Midterm exam", date(2026, 11, 3), "Exam", "Python Programming"),
    ("MCD/MLD project", date(2026, 10, 20), "Project", "Databases"),
    ("SQL quiz", date(2026, 11, 10), "Quiz", "Databases"),
    ("Test 1 - Algebra", date(2026, 10, 13), "Test", "Mathematics"),
]
ENROLMENTS = {
    "alex.student@school.lu": ["Python Programming", "Databases", "Mathematics"],
    "emma.student@school.lu": ["Python Programming", "Databases", "Mathematics"],
    "lucas.student@school.lu": ["Python Programming", "Mathematics"],
    # Sofia is enrolled but has no grades yet -> shows the "no grades" message
    "sofia.student@school.lu": ["Python Programming", "Databases"],
}
GRADES = [
    # student, evaluation, value, comment
    ("alex.student@school.lu", "TP1 - Flask basics", "15.50", "Good structure, add more comments."),
    ("alex.student@school.lu", "Midterm exam", "13.00", None),
    ("alex.student@school.lu", "MCD/MLD project", "17.00", "Very clear cardinalities."),
    ("alex.student@school.lu", "Test 1 - Algebra", "11.50", "Review matrix multiplication."),
    ("emma.student@school.lu", "TP1 - Flask basics", "18.00", "Excellent work."),
    ("emma.student@school.lu", "MCD/MLD project", "14.00", None),
    ("emma.student@school.lu", "SQL quiz", "16.50", None),
    ("emma.student@school.lu", "Test 1 - Algebra", "9.50", "Needs more practice."),
    ("lucas.student@school.lu", "TP1 - Flask basics", "12.00", None),
    ("lucas.student@school.lu", "Test 1 - Algebra", "14.00", "Good progress."),
]


# Inserts a row in "utilisateur" and returns the new user id.
def create_user(email, nom, prenom, password_hash, role):
    row = run_one(
        """INSERT INTO utilisateur (nom, prenom, email, mot_de_passe_hash, role)
           VALUES (%s, %s, %s, %s, %s) RETURNING id_utilisateur""",
        (nom, prenom, email, password_hash, role),
    )
    return row["id_utilisateur"]


# Creates a professor (a user + a row in "professeur"). Returns the id.
def create_professor(email, nom, prenom, specialite, password_hash):
    id_user = create_user(email, nom, prenom, password_hash, ROLE_PROFESSOR)
    run_change(
        "INSERT INTO professeur (id_utilisateur, specialite) VALUES (%s, %s)",
        (id_user, specialite),
    )
    return id_user


# Creates a student (a user + a row in "etudiant"). Returns the id.
def create_student(email, nom, prenom, numero, classe, password_hash):
    id_user = create_user(email, nom, prenom, password_hash, ROLE_STUDENT)
    run_change(
        "INSERT INTO etudiant (id_utilisateur, numero_etudiant, classe) VALUES (%s, %s, %s)",
        (id_user, numero, classe),
    )
    return id_user


# Creates a course taught by a professor. Returns the course id.
def create_course(nom_cours, coefficient, id_professeur):
    row = run_one(
        """INSERT INTO cours (nom_cours, coefficient, id_professeur)
           VALUES (%s, %s, %s) RETURNING id_cours""",
        (nom_cours, coefficient, id_professeur),
    )
    return row["id_cours"]


# Creates an evaluation (test, exam...) in a course. Returns the evaluation id.
def create_evaluation(titre, day, type_, id_cours):
    row = run_one(
        """INSERT INTO evaluation (titre, date, type, id_cours)
           VALUES (%s, %s, %s, %s) RETURNING id_evaluation""",
        (titre, day, type_, id_cours),
    )
    return row["id_evaluation"]


# Enrols a student in a course.
def enroll_student(id_etudiant, id_cours):
    run_change(
        "INSERT INTO inscription (id_etudiant, id_cours) VALUES (%s, %s)",
        (id_etudiant, id_cours),
    )


# Creates all the professors and returns {email: id}.
def create_all_professors():
    password_hash = hash_password(PROF_PASSWORD)
    ids = {}
    for email, nom, prenom, specialite in PROFESSORS:
        ids[email] = create_professor(email, nom, prenom, specialite, password_hash)
    return ids


# Creates all the students and returns {email: id}.
def create_all_students():
    password_hash = hash_password(STUDENT_PASSWORD)
    ids = {}
    for email, nom, prenom, numero, classe in STUDENTS:
        ids[email] = create_student(email, nom, prenom, numero, classe, password_hash)
    return ids


# Creates all the courses and returns {course name: id}.
def create_all_courses(professor_ids):
    ids = {}
    for nom_cours, coefficient, prof_email in COURSES:
        ids[nom_cours] = create_course(nom_cours, coefficient, professor_ids[prof_email])
    return ids


# Creates all the evaluations and returns {title: id}.
def create_all_evaluations(course_ids):
    ids = {}
    for titre, day, type_, nom_cours in EVALUATIONS:
        ids[titre] = create_evaluation(titre, day, type_, course_ids[nom_cours])
    return ids


# Enrols every student in his courses.
def enroll_all_students(student_ids, course_ids):
    for email, course_names in ENROLMENTS.items():
        for nom_cours in course_names:
            enroll_student(student_ids[email], course_ids[nom_cours])


# Adds all the demo grades.
def add_all_grades(student_ids, evaluation_ids):
    for email, titre, value, comment in GRADES:
        add_grade(student_ids[email], evaluation_ids[titre], value, comment)


# True if the demo data is already in the database.
def demo_data_exists():
    return find_user_by_email(PROFESSORS[0][0]) is not None


# Inserts the whole demo data. Returns False if it was already there.
def seed_demo_data():
    if demo_data_exists():
        return False
    professor_ids = create_all_professors()
    student_ids = create_all_students()
    course_ids = create_all_courses(professor_ids)
    evaluation_ids = create_all_evaluations(course_ids)
    enroll_all_students(student_ids, course_ids)
    add_all_grades(student_ids, evaluation_ids)
    return True


# Adds the demo admin account if it is not there yet. Returns True if it was added.
def ensure_admin_account():
    email, nom, prenom, password = ADMIN
    if find_user_by_email(email) is not None:
        return False
    create_admin_account(nom, prenom, email, hash_password(password))
    return True


# Starts the seeding (only if SEED_DEMO_DATA is not "false") and prints the result.
def main():
    if os.environ.get("SEED_DEMO_DATA", "true").lower() == "false":
        print("SEED_DEMO_DATA is false - no demo data.")
        return
    if seed_demo_data():
        print("Demo data inserted.")
    else:
        print("Demo data already present - nothing to do.")
    if ensure_admin_account():
        print("Admin account added (admin@school.lu).")
    else:
        print("Admin account already present.")


if __name__ == "__main__":
    main()
