"""Tests of the admin pages and of the filtered "Student" list on the New grade page."""
import re

from conftest import evaluation_id, login, user_id
from main import get_function
from website.functions.db import run_one

find_user_by_email = get_function("find_user_by_email")
is_enrolled = get_function("is_enrolled")


# Finds the <option> of a select for one value and returns its HTML text.
def option_html(page, value):
    match = re.search(r'<option value="%s"[^>]*>' % value, page)
    return match.group(0) if match else ""


# Id of a course from its name.
def course_id(nom_cours):
    return run_one("SELECT id_cours FROM cours WHERE nom_cours = %s", (nom_cours,))["id_cours"]


def test_admin_account_exists_with_admin_role(app):
    admin = find_user_by_email("admin@school.lu")
    assert admin is not None and admin["role"] == "admin"
    # Admin is only a user: no row in etudiant or professeur
    assert run_one("SELECT 1 AS x FROM etudiant WHERE id_utilisateur = %s", (admin["id_utilisateur"],)) is None
    assert run_one("SELECT 1 AS x FROM professeur WHERE id_utilisateur = %s", (admin["id_utilisateur"],)) is None


def test_admin_login_goes_to_admin_area(client):
    r = login(client, "admin@school.lu", "Admin123!")
    assert r.headers["Location"].endswith("/admin/")
    page = client.get("/admin/")
    assert page.status_code == 200
    text = page.get_data(as_text=True)
    assert "lucas.student@school.lu" in text and "prof.martin@school.lu" in text
    assert '<span class="badge">Admin</span>' in text


def test_admin_pages_open(as_admin):
    for url in ["/admin/", "/admin/students/new", "/admin/professors/new", "/admin/courses"]:
        assert as_admin.get(url).status_code == 200, url


def test_admin_cannot_use_student_or_professor_pages(as_admin):
    assert as_admin.get("/student/grades").status_code == 403
    assert as_admin.get("/professor/").status_code == 403
    assert as_admin.get("/professor/grades/new").status_code == 403


def test_student_and_professor_get_403_on_admin_pages(client):
    urls = ["/admin/", "/admin/students/new", "/admin/professors/new", "/admin/courses"]
    for email, password in [("alex.student@school.lu", "Student123!"),
                            ("prof.martin@school.lu", "Prof123!")]:
        login(client, email, password)
        for url in urls:
            assert client.get(url).status_code == 403, (email, url)
        r = client.post("/admin/enrolments/remove", data={
            "id_etudiant": user_id("alex.student@school.lu"), "id_cours": course_id("Databases")})
        assert r.status_code == 403
        client.post("/logout")


def test_admin_pages_need_login(client):
    assert client.get("/admin/").headers["Location"].endswith("/login")


def test_admin_creates_student_who_can_log_in(as_admin):
    r = as_admin.post("/admin/students/new", data={
        "nom": "Klein", "prenom": "Nora", "email": "Nora.Student@school.lu",
        "password": "Secret123!", "numero_etudiant": "E2025099", "classe": "BTS-CC2"})
    assert r.status_code == 302
    user = find_user_by_email("nora.student@school.lu")
    assert user["role"] == "etudiant"
    assert user["mot_de_passe_hash"].startswith("$argon2")
    as_admin.post("/logout")
    r = login(as_admin, "nora.student@school.lu", "Secret123!")
    assert r.headers["Location"].endswith("/student/grades")


def test_admin_creates_professor(as_admin):
    r = as_admin.post("/admin/professors/new", data={
        "nom": "Lang", "prenom": "Paul", "email": "prof.lang@school.lu",
        "password": "Secret123!", "specialite": "Networks"})
    assert r.status_code == 302
    assert find_user_by_email("prof.lang@school.lu")["role"] == "professeur"


def test_admin_cannot_create_duplicate_email(as_admin):
    r = as_admin.post("/admin/students/new", data={
        "nom": "Copy", "prenom": "Lucas", "email": "lucas.student@school.lu",
        "password": "Secret123!", "numero_etudiant": "E2025098", "classe": "BTS-CC1"})
    assert r.status_code == 400
    assert "already exists" in r.get_data(as_text=True)
    r = as_admin.post("/admin/professors/new", data={
        "nom": "Copy", "prenom": "Admin", "email": "admin@school.lu",
        "password": "Secret123!", "specialite": "X"})
    assert r.status_code == 400
    assert "already exists" in r.get_data(as_text=True)


def test_admin_student_form_validation(as_admin):
    r = as_admin.post("/admin/students/new", data={
        "nom": "", "prenom": "A", "email": "not-an-email", "password": "123",
        "numero_etudiant": "E2025001", "classe": "BTS-CC1"})
    text = r.get_data(as_text=True)
    assert r.status_code == 400
    assert "last name is required" in text
    assert "email is not valid" in text
    assert "at least 8 characters" in text
    assert "student number already exists" in text


def test_admin_enrols_and_removes_student(as_admin):
    lucas, databases = user_id("lucas.student@school.lu"), course_id("Databases")
    assert not is_enrolled(lucas, databases)
    r = as_admin.post("/admin/enrolments/add", data={"id_etudiant": lucas, "id_cours": databases})
    assert r.status_code == 302 and is_enrolled(lucas, databases)
    r = as_admin.post("/admin/enrolments/remove", data={"id_etudiant": lucas, "id_cours": databases})
    assert r.status_code == 302 and not is_enrolled(lucas, databases)


def test_admin_courses_page_lists_enrolled_students(as_admin):
    text = as_admin.get("/admin/courses").get_data(as_text=True)
    assert "Databases" in text and "Rossi Sofia" in text


def test_admin_post_needs_csrf_when_enabled(app, as_admin):
    app.config["WTF_CSRF_ENABLED"] = True
    r = as_admin.post("/admin/enrolments/add", data={
        "id_etudiant": user_id("lucas.student@school.lu"), "id_cours": course_id("Databases")})
    assert r.status_code == 400


def test_new_grade_page_has_course_data_for_filtering(as_prof):
    page = as_prof.get("/professor/grades/new").get_data(as_text=True)
    python, databases = course_id("Python Programming"), course_id("Databases")
    # Each evaluation says its course
    assert 'data-course="%d"' % databases in option_html(page, evaluation_id("SQL quiz"))
    assert 'data-course="%d"' % python in option_html(page, evaluation_id("Midterm exam"))
    # Lucas is in Python Programming but NOT in Databases (Mathematics is not Martin's course)
    lucas = option_html(page, user_id("lucas.student@school.lu"))
    assert 'data-courses="%d"' % python in lucas
    # Sofia is in both courses of Martin
    sofia = option_html(page, user_id("sofia.student@school.lu"))
    assert 'data-courses="%d %d"' % tuple(sorted([python, databases])) in sofia


def test_grade_form_script_is_loaded(as_prof):
    page = as_prof.get("/professor/grades/new").get_data(as_text=True)
    assert "/static/app.js" in page
    script = as_prof.get("/static/app.js").get_data(as_text=True)
    assert "data-courses" in script and "filterStudents" in script
