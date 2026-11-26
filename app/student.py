"""Student pages (US02, US04, US05, US06)."""
from collections import OrderedDict

from flask import Blueprint, abort, g, render_template

from . import db
from .models import ROLE_ETUDIANT, Cours, Evaluation, Note
from .security import role_required

bp = Blueprint("student", __name__, url_prefix="/student")


def _average(values):
    return round(sum(values) / len(values), 2) if values else None


@bp.route("/grades")
@role_required(ROLE_ETUDIANT)
def grades():
    # The query is ALWAYS filtered by the logged-in student's id (US06):
    # no id is ever taken from the URL or the form.
    rows = db.session.execute(
        db.select(Note, Evaluation, Cours)
        .join(Evaluation, Note.id_evaluation == Evaluation.id_evaluation)
        .join(Cours, Evaluation.id_cours == Cours.id_cours)
        .where(Note.id_etudiant == g.user.id_utilisateur)
        .order_by(Cours.nom_cours, Evaluation.date, Evaluation.titre)
    ).all()

    by_course = OrderedDict()
    for note, evaluation, cours in rows:
        entry = by_course.setdefault(
            cours.id_cours, {"cours": cours, "rows": [], "values": []}
        )
        entry["rows"].append((note, evaluation))
        entry["values"].append(note.valeur_note)
    for entry in by_course.values():
        entry["average"] = _average(entry["values"])

    return render_template("student/grades.html", courses=list(by_course.values()))


@bp.route("/grades/<int:id_evaluation>")
@role_required(ROLE_ETUDIANT)
def grade_detail(id_evaluation):
    note = db.session.get(Note, (g.user.id_utilisateur, id_evaluation))
    if note is None:
        # Either it does not exist or it belongs to someone else - same answer.
        abort(404)
    return render_template("student/grade_detail.html", note=note)
