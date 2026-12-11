"""app.py - the Flask web application (all the pages).

Started from the project root with:  gunicorn main:app
main.py loads this file and every SQL function (see get_function below).
Each page is a small function. The address of the page is written
just above it with @app.route(...).
"""
import os
import secrets
from datetime import timedelta

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

from main import get_function
from website.auth import (
    check_access, check_password, get_logged_in_user, home_url,
    hash_password, log_user_in, log_user_out, ROLE_ADMIN, ROLE_PROFESSOR, ROLE_STUDENT,
)
from website.validation import (
    check_comment, check_email, check_grade, check_new_password, check_text, to_int,
)

# Each name is one file under website/functions/ (add, edit, remove, get).
# Example: website/functions/add/add_grade.py
add_enrolment = get_function("add_enrolment")
add_failed_login = get_function("add_failed_login")
add_grade = get_function("add_grade")
create_professor_account = get_function("create_professor_account")
create_student_account = get_function("create_student_account")
find_user_by_email = get_function("find_user_by_email")
get_all_courses = get_function("get_all_courses")
get_all_students = get_function("get_all_students")
get_all_users = get_function("get_all_users")
get_course = get_function("get_course")
get_courses_of_professor = get_function("get_courses_of_professor")
get_courses_shared_with_student = get_function("get_courses_shared_with_student")
get_enrolments_of_professor = get_function("get_enrolments_of_professor")
get_evaluation = get_function("get_evaluation")
get_evaluations_of_course = get_function("get_evaluations_of_course")
get_evaluations_of_professor = get_function("get_evaluations_of_professor")
get_grade = get_function("get_grade")
get_grade_details = get_function("get_grade_details")
get_grades_of_evaluation = get_function("get_grades_of_evaluation")
get_grades_of_student = get_function("get_grades_of_student")
get_pc_attempts = get_function("get_pc_attempts")
get_student = get_function("get_student")
get_students_of_course = get_function("get_students_of_course")
get_students_of_professor = get_function("get_students_of_professor")
is_enrolled = get_function("is_enrolled")
professor_owns_evaluation = get_function("professor_owns_evaluation")
remove_enrolment = get_function("remove_enrolment")
reset_failed_logins = get_function("reset_failed_logins")
student_number_exists = get_function("student_number_exists")
update_grade = get_function("update_grade")

# ---------------------------------------------------------------------------
# 1. Create the application and its settings
# ---------------------------------------------------------------------------

app = Flask(__name__)

# SECRET_KEY signs the session cookie. It comes from the environment (.env).
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_NAME"] = "gms_session"
app.config["SESSION_COOKIE_HTTPONLY"] = True      # JavaScript cannot read the cookie
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("SESSION_COOKIE_SECURE", "false") == "true"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=1)

# CSRF protection: every form must contain a secret token (see the templates).
CSRFProtect(app)

# The "gms_pc" cookie gives each PC (browser) a random id, used to count its
# failed logins. It is separate from the session, because login empties the session.
PC_COOKIE_NAME = "gms_pc"
PC_COOKIE_LIFETIME = timedelta(days=365)
LOCK_MESSAGE = "Too many failed attempts. Try again in 3 minutes."


# ---------------------------------------------------------------------------
# 2. Small helper functions used by several pages
# ---------------------------------------------------------------------------

# Turns a list of rows into a dictionary: {value of "key": row}.
def make_dictionary(rows, key):
    result = {}
    for row in rows:
        result[row[key]] = row
    return result


# Calculates the average of a list of numbers (rounded to 2 decimals).
def calculate_average(numbers):
    return round(sum(numbers) / len(numbers), 2)


# Groups the grades of a student by course and adds the average of each course.
def group_grades_by_course(grades):
    courses = {}
    for grade in grades:
        id_cours = grade["id_cours"]
        if id_cours not in courses:
            courses[id_cours] = {
                "nom_cours": grade["nom_cours"],
                "coefficient": grade["coefficient"],
                "rows": [],
            }
        courses[id_cours]["rows"].append(grade)
    for course in courses.values():
        values = [row["valeur_note"] for row in course["rows"]]
        course["average"] = calculate_average(values)
    return list(courses.values())


# Gets an evaluation of the logged-in professor.
# Error 404 if it does not exist, error 403 if it belongs to another professor.
def get_my_evaluation(user, id_evaluation):
    evaluation = get_evaluation(id_evaluation)
    if evaluation is None:
        abort(404)
    if not professor_owns_evaluation(user["id_utilisateur"], evaluation):
        abort(403)
    return evaluation


# Reads the grade form. For a GET request the values come from the address (?a=b),
# for a POST request they come from the submitted form.
def read_grade_form():
    source = request.form if request.method == "POST" else request.args
    return {
        "id_etudiant": to_int(source.get("id_etudiant")),
        "id_evaluation": to_int(source.get("id_evaluation")),
        "valeur_note": source.get("valeur_note", ""),
        "commentaire": source.get("commentaire", ""),
    }


# Checks the "new grade" form. Returns (value, comment, list of error messages).
def check_new_grade_form(form, evaluation):
    errors = []
    if evaluation is None:
        errors.append("Please choose an evaluation.")
    if form["id_etudiant"] is None or get_student(form["id_etudiant"]) is None:
        errors.append("Please choose a student.")
    elif evaluation is not None and not is_enrolled(form["id_etudiant"], evaluation["id_cours"]):
        errors.append("This student is not enrolled in the course of this evaluation.")

    value, error = check_grade(form["valeur_note"])
    if error:
        errors.append(error)
    comment, error = check_comment(form["commentaire"])
    if error:
        errors.append(error)

    if not errors and get_grade(form["id_etudiant"], evaluation["id_evaluation"]) is not None:
        errors.append("This student already has a grade for this evaluation. Use 'Edit' to change it.")
    return value, comment, errors


# Shows each error message in a red box on the next page.
def flash_errors(errors):
    for error in errors:
        flash(error, "error")


# Adds to each student the list of course ids he is enrolled in
# (only the courses of this professor). Used to filter the "Student" list.
def add_course_ids_to_students(students, enrolments):
    for student in students:
        student["course_ids"] = []
    by_id = make_dictionary(students, "id_utilisateur")
    for row in enrolments:
        if row["id_etudiant"] in by_id:
            by_id[row["id_etudiant"]]["course_ids"].append(row["id_cours"])
    return students


# Shows the "new grade" form page (used for the first display and after an error).
# Each student knows his courses, so app.js only shows the students
# enrolled in the course of the chosen evaluation.
def show_new_grade_form(user, form, status_code=200):
    students = get_students_of_professor(user["id_utilisateur"])
    enrolments = get_enrolments_of_professor(user["id_utilisateur"])
    return render_template(
        "professor/grade_form.html", mode="new", form=form,
        students=add_course_ids_to_students(students, enrolments),
        evaluations=get_evaluations_of_professor(user["id_utilisateur"]),
    ), status_code


# Returns the id of this PC (from the gms_pc cookie).
# A PC without a valid cookie gets a new random id; the cookie is sent in
# add_pc_cookie() at the end of the request.
def get_pc_id():
    pc_id = request.cookies.get(PC_COOKIE_NAME, "")
    if len(pc_id) == 32 and all(c in "0123456789abcdef" for c in pc_id):
        return pc_id
    if "new_pc_id" not in g:
        g.new_pc_id = secrets.token_hex(16)
    return g.new_pc_id


# True if this PC is blocked right now. When a lock is over, the counter goes back to 0.
def pc_is_blocked(pc_id):
    attempts = get_pc_attempts(pc_id)
    if attempts is None or attempts["bloque_jusqua"] is None:
        return False
    if attempts["bloque"]:
        return True
    reset_failed_logins(pc_id)       # the 3 minutes are over
    return False


# ---------------------------------------------------------------------------
# 3. Pages for everybody: home, login, logout, health
# ---------------------------------------------------------------------------

# Home page "/": sends each visitor to the right page.
@app.route("/")
def index():
    user = get_logged_in_user()
    if user is None:
        return redirect(url_for("login"))
    return redirect(home_url(user))


# Login page: shows the form (GET) and checks the e-mail + password (POST).
@app.route("/login", methods=["GET", "POST"])
def login():
    user = get_logged_in_user()
    if user is not None:
        return redirect(home_url(user))

    pc_id = get_pc_id()

    if request.method == "GET":
        return render_template("auth/login.html", email="")

    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    # This PC made 3 failed logins less than 3 minutes ago: refuse,
    # even if the password is right. (Other PCs can still log in.)
    if pc_is_blocked(pc_id):
        flash(LOCK_MESSAGE, "error")
        return render_template("auth/login.html", email=email), 429

    # Empty fields are not counted as a failed login.
    if email == "" or password == "":
        flash("Please enter your email and password.", "error")
        return render_template("auth/login.html", email=email), 400

    user = find_user_by_email(email)
    if user is None or not check_password(password, user["mot_de_passe_hash"]):
        # Wrong password or unknown e-mail: 1 more failed login for this PC.
        if add_failed_login(pc_id):
            flash(LOCK_MESSAGE, "error")
            return render_template("auth/login.html", email=email), 429
        # Same message for "unknown e-mail" and "wrong password"
        flash("Invalid email or password.", "error")
        return render_template("auth/login.html", email=email), 401

    # Good login: this PC's counter goes back to 0.
    reset_failed_logins(pc_id)
    log_user_in(user)
    flash("Welcome, " + user["prenom"] + "!", "success")
    return redirect(home_url(user))


# Logout: empties the session and goes back to the login page.
@app.route("/logout", methods=["POST"])
def logout():
    log_user_out()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# Health check used by Docker: answers {"status": "ok"}.
@app.route("/health")
def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# 4. Student pages
# ---------------------------------------------------------------------------

# "My grades": all the grades of the logged-in student, grouped by course.
# The student id always comes from the session, never from the address.
@app.route("/student/grades")
def my_grades():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_STUDENT)
    if problem:
        return problem

    grades = get_grades_of_student(user["id_utilisateur"])
    courses = group_grades_by_course(grades)
    return render_template("student/grades.html", courses=courses)


# Details of one grade of the logged-in student.
@app.route("/student/grades/<int:id_evaluation>")
def grade_detail(id_evaluation):
    user = get_logged_in_user()
    problem = check_access(user, ROLE_STUDENT)
    if problem:
        return problem

    note = get_grade_details(user["id_utilisateur"], id_evaluation)
    if note is None:
        # It does not exist OR it belongs to another student: same answer.
        abort(404)
    return render_template("student/grade_detail.html", note=note)


# ---------------------------------------------------------------------------
# 5. Professor pages
# ---------------------------------------------------------------------------

# "My courses": the courses of the professor with their evaluations.
@app.route("/professor/")
def dashboard():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_PROFESSOR)
    if problem:
        return problem

    courses = get_courses_of_professor(user["id_utilisateur"])
    for course in courses:
        course["evaluations"] = get_evaluations_of_course(course["id_cours"])
    return render_template("professor/dashboard.html", courses=courses)


# "Students": list of the professor's students, with a search box.
@app.route("/professor/students")
def students():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_PROFESSOR)
    if problem:
        return problem

    search = (request.args.get("q") or "").strip()[:100]
    found = get_students_of_professor(user["id_utilisateur"], search)
    return render_template("professor/students.html", students=found, q=search)


# All the grades of one student (only in the courses of this professor).
@app.route("/professor/students/<int:id_etudiant>")
def student_detail(id_etudiant):
    user = get_logged_in_user()
    problem = check_access(user, ROLE_PROFESSOR)
    if problem:
        return problem

    student = get_student(id_etudiant)
    courses = get_courses_shared_with_student(user["id_utilisateur"], id_etudiant)
    if student is None or len(courses) == 0:
        abort(404)

    for course in courses:
        course["evaluations"] = get_evaluations_of_course(course["id_cours"])
    notes = make_dictionary(get_grades_of_student(id_etudiant), "id_evaluation")
    return render_template(
        "professor/student_detail.html", student=student, courses=courses, notes=notes
    )


# One evaluation: the list of its students and their grades.
@app.route("/professor/evaluations/<int:id_evaluation>")
def evaluation_detail(id_evaluation):
    user = get_logged_in_user()
    problem = check_access(user, ROLE_PROFESSOR)
    if problem:
        return problem

    evaluation = get_my_evaluation(user, id_evaluation)
    enrolled = get_students_of_course(evaluation["id_cours"])
    notes = make_dictionary(get_grades_of_evaluation(id_evaluation), "id_etudiant")
    return render_template(
        "professor/evaluation_detail.html",
        evaluation=evaluation, students=enrolled, notes=notes,
    )


# "New grade": shows the form (GET) and saves the new grade (POST).
@app.route("/professor/grades/new", methods=["GET", "POST"])
def grade_new():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_PROFESSOR)
    if problem:
        return problem

    form = read_grade_form()
    if request.method == "GET":
        return show_new_grade_form(user, form)

    evaluation = None
    if form["id_evaluation"] is not None:
        evaluation = get_my_evaluation(user, form["id_evaluation"])

    value, comment, errors = check_new_grade_form(form, evaluation)
    if errors:
        flash_errors(errors)
        return show_new_grade_form(user, form, 400)

    add_grade(form["id_etudiant"], evaluation["id_evaluation"], value, comment)
    student = get_student(form["id_etudiant"])
    flash("Grade %.2f/20 saved for %s (%s)." % (value, student["nom_complet"], evaluation["titre"]), "success")
    return redirect(url_for("evaluation_detail", id_evaluation=evaluation["id_evaluation"]))


# "Edit grade": shows the form (GET) and saves the change (POST).
@app.route("/professor/grades/<int:id_etudiant>/<int:id_evaluation>/edit", methods=["GET", "POST"])
def grade_edit(id_etudiant, id_evaluation):
    user = get_logged_in_user()
    problem = check_access(user, ROLE_PROFESSOR)
    if problem:
        return problem

    evaluation = get_my_evaluation(user, id_evaluation)
    note = get_grade(id_etudiant, id_evaluation)
    if note is None:
        abort(404)
    student = get_student(id_etudiant)

    form = {
        "id_etudiant": id_etudiant,
        "id_evaluation": id_evaluation,
        "valeur_note": str(note["valeur_note"]),
        "commentaire": note["commentaire"] or "",
    }
    if request.method == "GET":
        return render_template("professor/grade_form.html", mode="edit", form=form,
                               student=student, evaluation=evaluation)

    form["valeur_note"] = request.form.get("valeur_note", "")
    form["commentaire"] = request.form.get("commentaire", "")
    errors = []
    value, error = check_grade(form["valeur_note"])
    if error:
        errors.append(error)
    comment, error = check_comment(form["commentaire"])
    if error:
        errors.append(error)

    if errors:
        flash_errors(errors)
        flash("The grade was not changed.", "error")
        return render_template("professor/grade_form.html", mode="edit", form=form,
                               student=student, evaluation=evaluation), 400

    update_grade(id_etudiant, id_evaluation, value, comment)
    flash("Grade updated to %.2f/20 for %s (%s)." % (value, student["nom_complet"], evaluation["titre"]), "success")
    return redirect(url_for("evaluation_detail", id_evaluation=id_evaluation))


# ---------------------------------------------------------------------------
# 6. Admin pages (only for the role "admin")
# ---------------------------------------------------------------------------

# Reads the fields of the "new user" forms (empty text if a field is missing).
def read_user_form(fields):
    return {name: request.form.get(name, "") for name in fields}


# Checks the fields shared by students and professors (name, email, password).
# Returns (clean values, list of error messages).
def check_person_form(form):
    clean, errors = {}, []
    clean["nom"], error = check_text(form["nom"], "The last name")
    errors += [error] if error else []
    clean["prenom"], error = check_text(form["prenom"], "The first name")
    errors += [error] if error else []
    clean["email"], error = check_email(form["email"])
    errors += [error] if error else []
    clean["password"], error = check_new_password(form["password"])
    errors += [error] if error else []
    if clean["email"] and find_user_by_email(clean["email"]) is not None:
        errors.append("A user with this email already exists.")
    return clean, errors


# Checks the "new student" form. Returns (clean values, list of error messages).
def check_student_form(form):
    clean, errors = check_person_form(form)
    clean["numero_etudiant"], error = check_text(form["numero_etudiant"], "The student number", 20)
    errors += [error] if error else []
    clean["classe"], error = check_text(form["classe"], "The class", 50)
    errors += [error] if error else []
    if clean["numero_etudiant"] and student_number_exists(clean["numero_etudiant"]):
        errors.append("A student with this student number already exists.")
    return clean, errors


# Checks the "new professor" form. Returns (clean values, list of error messages).
def check_professor_form(form):
    clean, errors = check_person_form(form)
    clean["specialite"], error = check_text(form["specialite"], "The speciality")
    errors += [error] if error else []
    return clean, errors


# Gets the student and the course of an enrolment form (error 404 if one is missing).
def read_enrolment_form():
    id_etudiant = to_int(request.form.get("id_etudiant"))
    id_cours = to_int(request.form.get("id_cours"))
    student = get_student(id_etudiant) if id_etudiant is not None else None
    course = get_course(id_cours) if id_cours is not None else None
    if student is None or course is None:
        abort(404)
    return student, course


# "Users": the list of all the accounts (name, email, role).
@app.route("/admin/")
def admin_users():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_ADMIN)
    if problem:
        return problem
    return render_template("admin/users.html", users=get_all_users())


# "New student": shows the form (GET) and creates the student account (POST).
@app.route("/admin/students/new", methods=["GET", "POST"])
def admin_student_new():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_ADMIN)
    if problem:
        return problem

    fields = ["nom", "prenom", "email", "password", "numero_etudiant", "classe"]
    form = read_user_form(fields)
    if request.method == "GET":
        return render_template("admin/student_form.html", form=form)

    clean, errors = check_student_form(form)
    if errors:
        flash_errors(errors)
        return render_template("admin/student_form.html", form=form), 400

    create_student_account(clean["nom"], clean["prenom"], clean["email"],
                           hash_password(clean["password"]),
                           clean["numero_etudiant"], clean["classe"])
    flash("Student %s %s created." % (clean["prenom"], clean["nom"]), "success")
    return redirect(url_for("admin_users"))


# "New professor": shows the form (GET) and creates the professor account (POST).
@app.route("/admin/professors/new", methods=["GET", "POST"])
def admin_professor_new():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_ADMIN)
    if problem:
        return problem

    form = read_user_form(["nom", "prenom", "email", "password", "specialite"])
    if request.method == "GET":
        return render_template("admin/professor_form.html", form=form)

    clean, errors = check_professor_form(form)
    if errors:
        flash_errors(errors)
        return render_template("admin/professor_form.html", form=form), 400

    create_professor_account(clean["nom"], clean["prenom"], clean["email"],
                             hash_password(clean["password"]), clean["specialite"])
    flash("Professor %s %s created." % (clean["prenom"], clean["nom"]), "success")
    return redirect(url_for("admin_users"))


# "Courses": every course with its enrolled students, and a form to enrol one more.
@app.route("/admin/courses")
def admin_courses():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_ADMIN)
    if problem:
        return problem

    courses = get_all_courses()
    for course in courses:
        course["students"] = get_students_of_course(course["id_cours"])
    return render_template("admin/courses.html", courses=courses,
                           all_students=get_all_students())


# Enrols a student in a course (form on the "Courses" page).
@app.route("/admin/enrolments/add", methods=["POST"])
def admin_enrolment_add():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_ADMIN)
    if problem:
        return problem

    student, course = read_enrolment_form()
    if is_enrolled(student["id_utilisateur"], course["id_cours"]):
        flash("%s is already enrolled in %s." % (student["nom_complet"], course["nom_cours"]), "error")
    else:
        add_enrolment(student["id_utilisateur"], course["id_cours"])
        flash("%s enrolled in %s." % (student["nom_complet"], course["nom_cours"]), "success")
    return redirect(url_for("admin_courses"))


# Removes the enrolment of a student in a course (his grades are kept).
@app.route("/admin/enrolments/remove", methods=["POST"])
def admin_enrolment_remove():
    user = get_logged_in_user()
    problem = check_access(user, ROLE_ADMIN)
    if problem:
        return problem

    student, course = read_enrolment_form()
    remove_enrolment(student["id_utilisateur"], course["id_cours"])
    flash("%s removed from %s." % (student["nom_complet"], course["nom_cours"]), "success")
    return redirect(url_for("admin_courses"))


# ---------------------------------------------------------------------------
# 7. Security headers and error pages
# ---------------------------------------------------------------------------

# Sends the gms_pc cookie when this PC just got a new id (see get_pc_id).
@app.after_request
def add_pc_cookie(response):
    if "new_pc_id" in g:
        response.set_cookie(
            PC_COOKIE_NAME, g.new_pc_id,
            max_age=int(PC_COOKIE_LIFETIME.total_seconds()),
            httponly=True, samesite="Lax",
            secure=app.config["SESSION_COOKIE_SECURE"],
        )
    return response


# Adds security headers to every answer (runs after each page).
@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'",
    )
    # Pages with grades must not stay in the browser cache (shared school PCs)
    response.headers.setdefault("Cache-Control", "no-store")
    return response


# Error 403: the user is logged in but is not allowed to see this page.
@app.errorhandler(403)
def error_403(error):
    return render_template("errors/403.html"), 403


# Error 404: page not found.
@app.errorhandler(404)
def error_404(error):
    return render_template("errors/404.html"), 404


# Error 500: unexpected error in our code.
@app.errorhandler(500)
def error_500(error):
    return render_template("errors/500.html"), 500


# Error 400: the CSRF token of a form is missing or wrong.
@app.errorhandler(CSRFError)
def error_csrf(error):
    return render_template("errors/400.html", reason=error.description), 400
