-- schema.sql : creates the 7 tables of the ER diagram (MLD),
-- plus 1 small technical table for the login lock (tentative_pc).
-- "IF NOT EXISTS" means it is safe to run this file many times.

-- The three possible roles of a user
DO $$
BEGIN
    CREATE TYPE role_utilisateur AS ENUM ('etudiant', 'professeur', 'admin');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

-- Older databases were created with only 2 roles: add 'admin' to them.
-- (The admin account itself is inserted later by seed.py, in a new transaction.)
ALTER TYPE role_utilisateur ADD VALUE IF NOT EXISTS 'admin';

-- Every person who can log in (student, professor or admin)
CREATE TABLE IF NOT EXISTS utilisateur (
    id_utilisateur    SERIAL PRIMARY KEY,
    nom               VARCHAR(100) NOT NULL,
    prenom            VARCHAR(100) NOT NULL,
    email             VARCHAR(255) NOT NULL UNIQUE,
    mot_de_passe_hash VARCHAR(255) NOT NULL,
    role              role_utilisateur NOT NULL
);

-- Extra data for students (same id as the user)
CREATE TABLE IF NOT EXISTS etudiant (
    id_utilisateur  INTEGER PRIMARY KEY
                    REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE,
    numero_etudiant VARCHAR(20) NOT NULL UNIQUE,
    classe          VARCHAR(50) NOT NULL
);

-- Extra data for professors (same id as the user)
CREATE TABLE IF NOT EXISTS professeur (
    id_utilisateur INTEGER PRIMARY KEY
                   REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE,
    specialite     VARCHAR(100)
);

-- A course is taught by one professor
CREATE TABLE IF NOT EXISTS cours (
    id_cours      SERIAL PRIMARY KEY,
    nom_cours     VARCHAR(150) NOT NULL,
    coefficient   NUMERIC(4, 2) NOT NULL DEFAULT 1,
    id_professeur INTEGER NOT NULL
                  REFERENCES professeur (id_utilisateur) ON DELETE RESTRICT,
    CONSTRAINT ck_cours_coefficient CHECK (coefficient > 0)
);

-- An evaluation (test, exam, project...) belongs to one course
CREATE TABLE IF NOT EXISTS evaluation (
    id_evaluation SERIAL PRIMARY KEY,
    titre         VARCHAR(150) NOT NULL,
    date          DATE NOT NULL,
    type          VARCHAR(50) NOT NULL,
    id_cours      INTEGER NOT NULL
                  REFERENCES cours (id_cours) ON DELETE CASCADE
);

-- A student is enrolled in a course
CREATE TABLE IF NOT EXISTS inscription (
    id_etudiant INTEGER NOT NULL
                REFERENCES etudiant (id_utilisateur) ON DELETE CASCADE,
    id_cours    INTEGER NOT NULL
                REFERENCES cours (id_cours) ON DELETE CASCADE,
    PRIMARY KEY (id_etudiant, id_cours)
);

-- A grade = one student + one evaluation (the value must be between 0 and 20)
CREATE TABLE IF NOT EXISTS note (
    id_etudiant   INTEGER NOT NULL
                  REFERENCES etudiant (id_utilisateur) ON DELETE CASCADE,
    id_evaluation INTEGER NOT NULL
                  REFERENCES evaluation (id_evaluation) ON DELETE CASCADE,
    valeur_note   NUMERIC(4, 2) NOT NULL,
    commentaire   TEXT,
    date_saisie   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id_etudiant, id_evaluation),
    CONSTRAINT ck_note_valeur_0_20 CHECK (valeur_note >= 0 AND valeur_note <= 20)
);

-- Login rule "one account, one PC": the token of the PC that logged in last.
-- Older databases get this column at startup.
ALTER TABLE utilisateur ADD COLUMN IF NOT EXISTS jeton_session TEXT;

-- Technical table (not part of the ER diagram): failed logins of each PC.
-- A PC is recognised by its "gms_pc" cookie (a random id).
-- After 3 failed logins, bloque_jusqua = now + 3 minutes.
CREATE TABLE IF NOT EXISTS tentative_pc (
    identifiant_pc VARCHAR(64) PRIMARY KEY,
    tentatives     INTEGER NOT NULL DEFAULT 0,
    bloque_jusqua  TIMESTAMPTZ
);
