"""Authentication and access control (US01, US03, US06, US07, US12)."""
from tests.conftest import evaluation_id, login, user_id


def test_unauthenticated_is_redirected_to_login(client):
    for url in ["/student/grades", "/professor/", "/professor/students", "/professor/grades/new"]:
        r = client.get(url)
        assert r.status_code == 302
        assert "/login" in r.headers["Location"]


def test_login_page_hides_password(client):
    html = client.get("/login").get_data(as_text=True)
    assert 'type="password"' in html


def test_invalid_login_shows_clear_error(client):
    r = login(client, "alex.student@school.lu", "wrong")
    assert r.status_code == 401
    assert "Invalid email or password." in r.get_data(as_text=True)
    r = login(client, "nobody@school.lu", "x")
    assert r.status_code == 401
    assert "Invalid email or password." in r.get_data(as_text=True)


def test_student_login_and_logout(client):
    r = login(client, "alex.student@school.lu", "Student123!")
    assert r.status_code == 302 and r.headers["Location"].endswith("/student/grades")
    page = client.get("/student/grades").get_data(as_text=True)
    assert "Log out" in page
    r = client.post("/logout")
    assert r.status_code == 302
    assert client.get("/student/grades").status_code == 302  # session ended (US03)


def test_student_sees_only_own_grades(as_student):
    html = as_student.get("/student/grades").get_data(as_text=True)
    assert "Python Programming" in html and "15.50" in html
    assert "18.00" not in html           # Emma's grade
    assert "Excellent work." not in html


def test_student_cannot_open_other_students_grade(app, as_student):
    # Alex has no grade for "SQL quiz" (only Emma does) -> 404, no data leak
    r = as_student.get(f"/student/grades/{evaluation_id('SQL quiz')}")
    assert r.status_code == 404


def test_student_grade_detail(as_student):
    r = as_student.get(f"/student/grades/{evaluation_id('MCD/MLD project')}")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Databases" in html and "17.00" in html and "Very clear cardinalities." in html


def test_empty_state(client):
    login(client, "sofia.student@school.lu", "Student123!")
    assert "No grades available yet." in client.get("/student/grades").get_data(as_text=True)


def test_student_gets_403_on_professor_pages(app, as_student):
    eid = evaluation_id("TP1 - Flask basics")
    sid = user_id("alex.student@school.lu")
    for url in ["/professor/", "/professor/students", "/professor/grades/new",
                f"/professor/evaluations/{eid}", f"/professor/grades/{sid}/{eid}/edit"]:
        assert as_student.get(url).status_code == 403, url
    r = as_student.post("/professor/grades/new", data={
        "id_etudiant": sid, "id_evaluation": eid, "valeur_note": "20"})
    assert r.status_code == 403


def test_professor_gets_403_on_student_pages(as_prof):
    assert as_prof.get("/student/grades").status_code == 403


def test_open_redirect_is_blocked(client):
    r = client.post("/login?next=https://evil.example", data={
        "email": "alex.student@school.lu", "password": "Student123!"})
    assert r.headers["Location"].endswith("/student/grades")


def test_security_headers_and_cookie_flags(client):
    r = login(client, "alex.student@school.lu", "Student123!")
    cookie = r.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert r.headers["X-Frame-Options"] == "DENY"


def test_csrf_is_enforced_when_enabled():
    from app import create_app, db
    from app.seed import seed_demo_data

    class CsrfConfig:
        TESTING = True
        SECRET_KEY = "x"
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        WTF_CSRF_ENABLED = True

    app = create_app(CsrfConfig)
    with app.app_context():
        db.create_all()
        seed_demo_data()
        r = app.test_client().post("/login", data={
            "email": "alex.student@school.lu", "password": "Student123!"})
        assert r.status_code == 400
