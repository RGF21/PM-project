"""SQLAlchemy models - match the ER diagram (MCD/MLD) one-to-one.

utilisateur (id_utilisateur, nom, prenom, email UNIQUE, mot_de_passe_hash, role)
etudiant    (#id_utilisateur, numero_etudiant UNIQUE, classe)
professeur  (#id_utilisateur, specialite)
cours       (id_cours, nom_cours, coefficient, #id_professeur)
evaluation  (id_evaluation, titre, date, type, #id_cours)
note        (#id_etudiant, #id_evaluation, valeur_note, commentaire, date_saisie)
inscription (#id_etudiant, #id_cours)
"""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from . import db

ROLE_ETUDIANT = "etudiant"
ROLE_PROFESSEUR = "professeur"
NOTE_MIN = Decimal("0")
NOTE_MAX = Decimal("20")


def _now():
    return datetime.now(timezone.utc)


class Utilisateur(db.Model):
    __tablename__ = "utilisateur"

    id_utilisateur: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(
        Enum(ROLE_ETUDIANT, ROLE_PROFESSEUR, name="role_utilisateur")
    )

    etudiant: Mapped[Optional["Etudiant"]] = relationship(
        back_populates="utilisateur", uselist=False, cascade="all, delete-orphan"
    )
    professeur: Mapped[Optional["Professeur"]] = relationship(
        back_populates="utilisateur", uselist=False, cascade="all, delete-orphan"
    )

    @property
    def nom_complet(self) -> str:
        return f"{self.prenom} {self.nom}"

    def __repr__(self):
        return f"<Utilisateur {self.email} ({self.role})>"


class Etudiant(db.Model):
    __tablename__ = "etudiant"

    id_utilisateur: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_utilisateur", ondelete="CASCADE"), primary_key=True
    )
    numero_etudiant: Mapped[str] = mapped_column(String(20), unique=True)
    classe: Mapped[str] = mapped_column(String(50))

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="etudiant")
    notes: Mapped[list["Note"]] = relationship(back_populates="etudiant")
    inscriptions: Mapped[list["Inscription"]] = relationship(back_populates="etudiant")


class Professeur(db.Model):
    __tablename__ = "professeur"

    id_utilisateur: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_utilisateur", ondelete="CASCADE"), primary_key=True
    )
    specialite: Mapped[Optional[str]] = mapped_column(String(100))

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="professeur")
    cours: Mapped[list["Cours"]] = relationship(back_populates="professeur")


class Cours(db.Model):
    __tablename__ = "cours"

    id_cours: Mapped[int] = mapped_column(primary_key=True)
    nom_cours: Mapped[str] = mapped_column(String(150))
    coefficient: Mapped[Decimal] = mapped_column(Numeric(4, 2), default=Decimal("1"))
    id_professeur: Mapped[int] = mapped_column(
        ForeignKey("professeur.id_utilisateur", ondelete="RESTRICT")
    )

    professeur: Mapped[Professeur] = relationship(back_populates="cours")
    evaluations: Mapped[list["Evaluation"]] = relationship(
        back_populates="cours", order_by="Evaluation.date"
    )
    inscriptions: Mapped[list["Inscription"]] = relationship(back_populates="cours")

    __table_args__ = (CheckConstraint("coefficient > 0", name="ck_cours_coefficient"),)


class Evaluation(db.Model):
    __tablename__ = "evaluation"

    id_evaluation: Mapped[int] = mapped_column(primary_key=True)
    titre: Mapped[str] = mapped_column(String(150))
    date: Mapped[date] = mapped_column(Date)
    type: Mapped[str] = mapped_column(String(50))
    id_cours: Mapped[int] = mapped_column(
        ForeignKey("cours.id_cours", ondelete="CASCADE")
    )

    cours: Mapped[Cours] = relationship(back_populates="evaluations")
    notes: Mapped[list["Note"]] = relationship(back_populates="evaluation")


class Note(db.Model):
    __tablename__ = "note"

    id_etudiant: Mapped[int] = mapped_column(
        ForeignKey("etudiant.id_utilisateur", ondelete="CASCADE"), primary_key=True
    )
    id_evaluation: Mapped[int] = mapped_column(
        ForeignKey("evaluation.id_evaluation", ondelete="CASCADE"), primary_key=True
    )
    valeur_note: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    commentaire: Mapped[Optional[str]] = mapped_column(Text)
    date_saisie: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )

    etudiant: Mapped[Etudiant] = relationship(back_populates="notes")
    evaluation: Mapped[Evaluation] = relationship(back_populates="notes")

    __table_args__ = (
        CheckConstraint("valeur_note >= 0 AND valeur_note <= 20", name="ck_note_valeur_0_20"),
    )


class Inscription(db.Model):
    __tablename__ = "inscription"

    id_etudiant: Mapped[int] = mapped_column(
        ForeignKey("etudiant.id_utilisateur", ondelete="CASCADE"), primary_key=True
    )
    id_cours: Mapped[int] = mapped_column(
        ForeignKey("cours.id_cours", ondelete="CASCADE"), primary_key=True
    )

    etudiant: Mapped[Etudiant] = relationship(back_populates="inscriptions")
    cours: Mapped[Cours] = relationship(back_populates="inscriptions")
