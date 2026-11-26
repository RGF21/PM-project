"""Professor features (US08, US09, US10, US11)."""
from app import db
from app.models import Note
from tests.conftest import evaluation_id, user_id


def test_search_students(as_prof):
    html = as_prof.get("/professor/students?q=weber").get_data(as_text=True)
    assert "Weber" in html and "Schmit" not in html
    html = as_prof.get("/professor/students?q=zzzz").get_data(as_text=True)
    assert "No student found matching" in html


def test_create_grade_success(app, as_prof):
    sid, eid = user_id("lucas.student@school.lu"), evaluation_id("Midterm exam")
    r = as_prof.post("/professor/grades/new", data={
        "id_etudiant": sid, "id_evaluation": eid, "valeur_note": "12,5", "commentaire": "OK"},
        follow_redirects=True)
    assert r.status_code == 200
    assert "Grade 12.50/20 saved" in r.get_data(as_text=True)
    assert str(db.session.get(Note, (sid, eid)).valeur_note) == "12.50"


def test_create_grade_validation(app, as_prof):
    sid, eid = user_id("lucas.student@school.lu"), evaluation_id("Midterm exam")
    for bad in ["25", "-3", "abc", ""]:
        r = as_prof.post("/professor/grades/new", data={
            "id_etudiant": sid, "id_evaluation": eid, "valeur_note": bad})
        assert r.status_code == 400, bad
    assert db.session.get(Note, (sid, eid)) is None


def test_cannot_create_duplicate_grade(app, as_prof):
    sid, eid = user_id("alex.student@school.lu"), evaluation_id("TP1 - Flask basics")
    r = as_prof.post("/professor/grades/new", data={
        "id_etudiant": sid, "id_evaluation": eid, "valeur_note": "10"})
    assert r.status_code == 400
    assert "already has a grade" in r.get_data(as_text=True)


def test_cannot_grade_student_not_enrolled(app, as_prof):
    # Lucas is not enrolled in Databases
    sid, eid = user_id("lucas.student@school.lu"), evaluation_id("SQL quiz")
    r = as_prof.post("/professor/grades/new", data={
        "id_etudiant": sid, "id_evaluation": eid, "valeur_note": "10"})
    assert r.status_code == 400
    assert "not enrolled" in r.get_data(as_text=True)


def test_cannot_grade_other_professors_course(app, as_prof):
    # Mathematics belongs to prof. Dupont
    sid, eid = user_id("alex.student@school.lu"), evaluation_id("Test 1 - Algebra")
    assert as_prof.get(f"/professor/evaluations/{eid}").status_code == 403
    assert as_prof.get(f"/professor/grades/{sid}/{eid}/edit").status_code == 403
    r = as_prof.post(f"/professor/grades/{sid}/{eid}/edit", data={"valeur_note": "20"})
    assert r.status_code == 403
    assert str(db.session.get(Note, (sid, eid)).valeur_note) == "11.50"


def test_update_grade(app, as_prof):
    sid, eid = user_id("alex.student@school.lu"), evaluation_id("Midterm exam")
    url = f"/professor/grades/{sid}/{eid}/edit"
    r = as_prof.post(url, data={"valeur_note": "99"})
    assert r.status_code == 400
    assert "between 0 and 20" in r.get_data(as_text=True)
    assert str(db.session.get(Note, (sid, eid)).valeur_note) == "13.00"
    r = as_prof.post(url, data={"valeur_note": "16", "commentaire": "Retake"}, follow_redirects=True)
    assert "Grade updated to 16.00/20" in r.get_data(as_text=True)
    db.session.expire_all()
    assert str(db.session.get(Note, (sid, eid)).valeur_note) == "16.00"


def test_professor_logout(as_prof):
    as_prof.post("/logout")
    assert as_prof.get("/professor/").status_code == 302
