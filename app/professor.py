"""Professor pages (US07-US12).

Rule: a professor may only see and grade evaluations of HIS OWN courses,
and only for students enrolled in that course. Everything is checked on the server.
"""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy import or_

from . import db
from .models import (
    ROLE_PROFESSEUR,
    Cours,
    Etudiant,
    Evaluation,
    Inscription,
    Note,
    Utilisateur,
)
from .security import role_required
from .validation import parse_comment, parse_grade, parse_int

bp = Blueprint("professor", __name__, url_prefix="/professor")


# ---------------------------------------------------------------- helpers
def _my_course_ids():
    return [c.id_cours for c in g.user.professeur.cours]


def _my_evaluation_or_403(id_evaluation):
    evaluation = db.session.get(Evaluation, id_evaluation)
    if evaluation is None:
        abort(404)
    if evaluation.cours.id_professeur != g.user.id_utilisateur:
        abort(403)
    return evaluation


def _is_enrolled(id_etudiant, id_cours):
    return db.session.get(Inscription, (id_etudiant, id_cours)) is not None


def _my_students_query():
    """Students enrolled in at least one course of the logged-in professor."""
    enrolled_ids = db.select(Inscription.id_etudiant).where(
        Inscription.id_cours.in_(_my_course_ids())
    )
    return (
        db.select(Etudiant)
        .join(Utilisateur, Etudiant.id_utilisateur == Utilisateur.id_utilisateur)
        .where(Etudiant.id_utilisateur.in_(enrolled_ids))
        .order_by(Utilisateur.nom, Utilisateur.prenom)
    )


def _my_evaluations():
    return db.session.execute(
        db.select(Evaluation)
        .join(Cours)
        .where(Cours.id_professeur == g.user.id_utilisateur)
        .order_by(Cours.nom_cours, Evaluation.date)
    ).scalars().all()


# ---------------------------------------------------------------- pages
@bp.route("/")
@role_required(ROLE_PROFESSEUR)
def dashboard():
    courses = sorted(g.user.professeur.cours, key=lambda c: c.nom_cours)
    return render_template("professor/dashboard.html", courses=courses)


@bp.route("/students")
@role_required(ROLE_PROFESSEUR)
def students():
    """US08: list and search students (name, student number, e-mail, class)."""
    q = (request.args.get("q") or "").strip()[:100]
    query = _my_students_query()
    if q:
        like = f"%{q}%"
        query = query.where(
            or_(
                Utilisateur.nom.ilike(like),
                Utilisateur.prenom.ilike(like),
                Utilisateur.email.ilike(like),
                Etudiant.numero_etudiant.ilike(like),
                Etudiant.classe.ilike(like),
            )
        )
    results = db.session.execute(query).scalars().all()
    return render_template("professor/students.html", students=results, q=q)


@bp.route("/students/<int:id_etudiant>")
@role_required(ROLE_PROFESSEUR)
def student_detail(id_etudiant):
    etudiant = db.session.get(Etudiant, id_etudiant)
    my_courses = [
        c for c in g.user.professeur.cours if etudiant and _is_enrolled(id_etudiant, c.id_cours)
    ]
    if etudiant is None or not my_courses:
        abort(404)
    notes = {
        n.id_evaluation: n
        for n in db.session.execute(
            db.select(Note).where(Note.id_etudiant == id_etudiant)
        ).scalars()
    }
    return render_template(
        "professor/student_detail.html",
        etudiant=etudiant,
        courses=sorted(my_courses, key=lambda c: c.nom_cours),
        notes=notes,
    )


@bp.route("/evaluations/<int:id_evaluation>")
@role_required(ROLE_PROFESSEUR)
def evaluation_detail(id_evaluation):
    evaluation = _my_evaluation_or_403(id_evaluation)
    enrolled = db.session.execute(
        db.select(Etudiant)
        .join(Utilisateur, Etudiant.id_utilisateur == Utilisateur.id_utilisateur)
        .join(Inscription, Inscription.id_etudiant == Etudiant.id_utilisateur)
        .where(Inscription.id_cours == evaluation.id_cours)
        .order_by(Utilisateur.nom, Utilisateur.prenom)
    ).scalars().all()
    notes = {n.id_etudiant: n for n in evaluation.notes}
    return render_template(
        "professor/evaluation_detail.html", evaluation=evaluation, students=enrolled, notes=notes
    )


@bp.route("/grades/new", methods=["GET", "POST"])
@role_required(ROLE_PROFESSEUR)
def grade_new():
    """US09 + US11: create a grade."""
    source = request.form if request.method == "POST" else request.args
    form = {
        "id_etudiant": parse_int(source.get("id_etudiant")),
        "id_evaluation": parse_int(source.get("id_evaluation")),
        "valeur_note": source.get("valeur_note", ""),
        "commentaire": source.get("commentaire", ""),
    }
    students = db.session.execute(_my_students_query()).scalars().all()
    evaluations = _my_evaluations()

    if request.method == "POST":
        errors = []
        evaluation = None
        if form["id_evaluation"] is None:
            errors.append("Please choose an evaluation.")
        else:
            evaluation = _my_evaluation_or_403(form["id_evaluation"])
        if form["id_etudiant"] is None or db.session.get(Etudiant, form["id_etudiant"]) is None:
            errors.append("Please choose a student.")
        elif evaluation and not _is_enrolled(form["id_etudiant"], evaluation.id_cours):
            errors.append("This student is not enrolled in the course of this evaluation.")

        valeur, err = parse_grade(form["valeur_note"])
        if err:
            errors.append(err)
        commentaire, err = parse_comment(form["commentaire"])
        if err:
            errors.append(err)

        if not errors and db.session.get(Note, (form["id_etudiant"], form["id_evaluation"])):
            errors.append("This student already has a grade for this evaluation. Use 'Edit' to change it.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "professor/grade_form.html", mode="new", form=form,
                students=students, evaluations=evaluations,
            ), 400

        db.session.add(
            Note(
                id_etudiant=form["id_etudiant"],
                id_evaluation=form["id_evaluation"],
                valeur_note=valeur,
                commentaire=commentaire,
            )
        )
        db.session.commit()
        etu = db.session.get(Etudiant, form["id_etudiant"])
        flash(
            f"Grade {valeur}/20 saved for {etu.utilisateur.nom_complet} ({evaluation.titre}).",
            "success",
        )
        return redirect(url_for("professor.evaluation_detail", id_evaluation=evaluation.id_evaluation))

    return render_template(
        "professor/grade_form.html", mode="new", form=form,
        students=students, evaluations=evaluations,
    )


@bp.route("/grades/<int:id_etudiant>/<int:id_evaluation>/edit", methods=["GET", "POST"])
@role_required(ROLE_PROFESSEUR)
def grade_edit(id_etudiant, id_evaluation):
    """US10 + US11: update a grade."""
    evaluation = _my_evaluation_or_403(id_evaluation)
    note = db.session.get(Note, (id_etudiant, id_evaluation))
    if note is None:
        abort(404)

    form = {
        "id_etudiant": id_etudiant,
        "id_evaluation": id_evaluation,
        "valeur_note": str(note.valeur_note),
        "commentaire": note.commentaire or "",
    }

    if request.method == "POST":
        form["valeur_note"] = request.form.get("valeur_note", "")
        form["commentaire"] = request.form.get("commentaire", "")
        errors = []
        valeur, err = parse_grade(form["valeur_note"])
        if err:
            errors.append(err)
        commentaire, err = parse_comment(form["commentaire"])
        if err:
            errors.append(err)
        if errors:
            for e in errors:
                flash(e, "error")
            flash("The grade was not changed.", "error")
            return render_template(
                "professor/grade_form.html", mode="edit", form=form, note=note, evaluation=evaluation
            ), 400

        note.valeur_note = valeur
        note.commentaire = commentaire
        db.session.commit()
        flash(
            f"Grade updated to {valeur}/20 for {note.etudiant.utilisateur.nom_complet} ({evaluation.titre}).",
            "success",
        )
        return redirect(url_for("professor.evaluation_detail", id_evaluation=id_evaluation))

    return render_template(
        "professor/grade_form.html", mode="edit", form=form, note=note, evaluation=evaluation
    )
