> **Install on Ubuntu, commands only: [INSTALL.txt](INSTALL.txt)**

# Grade Management System (Python + Docker)

A small web application for a school: **students** log in and see **only their own grades**,
**professors** log in and **create / update grades** for the evaluations of **their own courses**.

BTS Cloud Computing project – Flask · PostgreSQL · Docker Compose.

Team: Rafael Gonçalves Fernandes, Ahmad Khurami, Franck Ndoumbe Assongo.

---

## 1. Quick start (one command)

Requirements: a Linux VM (Ubuntu) with **Docker Engine** and the **Docker Compose plugin**. Nothing else.
To install them on Ubuntu: `sudo apt update && sudo apt install -y docker.io docker-compose-v2 unzip`
To start Docker (and start it automatically after a reboot): `sudo systemctl enable --now docker`

```bash
docker compose up --build
```

Open **http://localhost:8000** and log in with one of the demo accounts below.

The first start builds the image, starts PostgreSQL, waits until it is healthy, creates the
tables (from `website/schema.sql`) and inserts the demo data. Later starts just use `docker compose up`.

Optional – use your own passwords/secret (recommended outside a demo):

```bash
cp .env.example .env      # then edit the values
docker compose up --build
```

Without a `.env` file the project still works: safe defaults are built into `docker-compose.yml`
and a random `SECRET_KEY` is generated at start-up.

| Action | Command |
|---|---|
| Start (foreground) | `docker compose up` |
| Start in background | `docker compose up -d` |
| See the logs | `docker compose logs -f app` |
| Stop | `docker compose down` |
| **Reset all data** (delete the database volume, demo data is re-created on next start) | `docker compose down -v` |

## Update from an older version (keep your data)

If an older version is already installed in `~/PM-project-main`:

```bash
cd ~/PM-project-main
docker compose down                 # stop, the data is kept (never use down -v here)
cd ~
mv PM-project-main PM-project-main-old
wget -O main.zip https://github.com/RGF21/PM-project/archive/refs/heads/main.zip
unzip main.zip
cp PM-project-main-old/.env PM-project-main/.env   # skip if you never created a .env
cd ~/PM-project-main
docker compose up --build -d
curl http://localhost:8000/health
```

The new folder has the same name, so Docker uses the same database and all grades are kept.
Startup adds the session-token column and the login-lock table if they are missing.


## 2. Demo accounts

| Role | Email | Password | Notes |
|---|---|---|---|
| Admin | `admin@school.lu` | `Admin123!` | Manages users and enrolments |
| Professor | `prof.martin@school.lu` | `Prof123!` | Teaches *Python Programming* and *Databases* |
| Professor | `prof.dupont@school.lu` | `Prof123!` | Teaches *Mathematics* |
| Student | `alex.student@school.lu` | `Student123!` | Grades in all 3 courses |
| Student | `emma.student@school.lu` | `Student123!` | Grades in all 3 courses |
| Student | `lucas.student@school.lu` | `Student123!` | Python + Mathematics |
| Student | `sofia.student@school.lu` | `Student123!` | Enrolled but **no grades yet** (empty state) |

Demo data: 2 professors, 4 students, 3 courses, 5 evaluations, 10 enrolments, 10 grades.
Seeding is idempotent (it is skipped if the data already exists). Set `SEED_DEMO_DATA=false` to disable it.

## 3. Technology stack

| Area | Choice |
|---|---|
| Language / framework | Python 3.12, **Flask 3** with Jinja2 templates |
| Application server | **Gunicorn** (3 workers) |
| Database | **PostgreSQL 16** (official image) |
| Database access | **psycopg 3** with plain SQL (no ORM). One query per file under `website/functions/` (`add/`, `edit/`, `remove/`, `get/`) |
| Tables | `website/schema.sql` (plain SQL, run at start-up by `create_tables()`) |
| Password hashing | **argon2-cffi** (Argon2id, random salt per password) |
| CSRF protection | Flask-WTF `CSRFProtect` |
| Containers | **Docker Compose** – services `app` and `db`, named volume `pgdata` |
| Tests | pytest (on a PostgreSQL database) |

## 4. Architecture

```
 Browser ──HTTP :8000──►  app container (python:3.12-slim, non-root)
                          entrypoint.sh: wait for DB → create tables → seed → gunicorn main:app
                          Flask app  (main.py → website/app.py + website/functions/{add,edit,remove,get}/*.py)
                                │  plain SQL + psycopg 3
                                ▼
                          db container (postgres:16)  ── volume pgdata
                          healthcheck: pg_isready  (app starts only when db is healthy)
```

The database port is **not** published on the host: only the `app` container can reach it.

## 5. Database Design (MCD & MLD)

The diagrams below match `website/schema.sql`. English names on the pictures are the same tables as the French identifiers in that file (`user` → `utilisateur`, `student` → `etudiant`, `professor` → `professeur`, `course` → `cours`, `evaluation` → `evaluation`, `grade` → `note`, `enrolment` → `inscription`).

**Conceptual Data Model (MCD)** — Merise notation. Cardinalities are `(min, max)` and are read from the entity toward the association. `STUDENT` and `PROFESSOR` are specializations of `USER`; `admin` is a value of `role`, not its own entity. The `receives` association carries the grade value, the comment, and the recording date.

![Conceptual Data Model (MCD), Merise notation](documents/mcd.png)

**Logical Data Model (MLD)** — PostgreSQL 16, crow's-foot notation. This is the table layout the application creates at start-up. The login-lock table `pc_login_attempt` (`tentative_pc` in SQL) is technical and is not part of the MCD.

![Logical Data Model (MLD), PostgreSQL 16 crow's-foot notation](documents/mld.png)

The full 18-page write-up, with both diagrams in Chapter 4, is [Grade_Management_System_Documentation.docx](documents/Grade_Management_System_Documentation.docx).

## 6. Data model (matches the MCD and MLD)

| Table | Columns |
|---|---|
| `utilisateur` | **id_utilisateur** PK, nom, prenom, email UNIQUE, mot_de_passe_hash, role ENUM(`etudiant`,`professeur`,`admin`), jeton_session |
| `etudiant` | **#id_utilisateur** PK/FK, numero_etudiant UNIQUE, classe |
| `professeur` | **#id_utilisateur** PK/FK, specialite |
| `cours` | **id_cours** PK, nom_cours, coefficient DECIMAL(4,2), #id_professeur FK |
| `evaluation` | **id_evaluation** PK, titre, date, type, #id_cours FK |
| `note` | **#id_etudiant + #id_evaluation** PK, valeur_note DECIMAL(4,2) CHECK 0–20, commentaire, date_saisie |
| `inscription` | **#id_etudiant + #id_cours** PK |
| `tentative_pc` | **identifiant_pc** PK, tentatives, bloque_jusqua (login lock, not part of the MCD) |

## 7. User stories → features

| US | Story | Where it is implemented |
|---|---|---|
| US01 | Student login (clear error on wrong credentials, password hidden, logout link) | `website/app.py` `login()`, `templates/auth/login.html`, logout button in `base.html` |
| US02 | Student sees own grades grouped by course | `website/app.py` `my_grades()`, `templates/student/grades.html` |
| US03 | Logout ends the session | `website/app.py` `logout()` + `website/auth.py` `log_user_out()` (`session.clear()`, POST + CSRF) |
| US04 | Message when there are no grades yet | `templates/student/grades.html` (try `sofia.student@school.lu`) |
| US05 | Grade details (course, evaluation, value, comment) | `website/app.py` `grade_detail()` |
| US06 | Server-side access control | `website/auth.py` `check_access()` at the start of every protected page; queries always filtered by the logged-in student id; other students' grades → 404; not logged in → redirect to `/login` |
| US07 | Professor login; students blocked from professor pages | same login page; every `/professor/*` route starts with `check_access(user, ROLE_PROFESSOR)` → **403** for students |
| US08 | Professor views / searches students (clear message if none found) | `website/app.py` `students()` + `website/functions/get/get_students_of_professor.py` (search by name, number, email, class) |
| US09 | Professor creates a grade (validated, success message) | `website/app.py` `grade_new()`, `website/validation.py` |
| US10 | Professor updates a grade (invalid values rejected) | `website/app.py` `grade_edit()` |
| US11 | Success / error message after saving | flash messages in `base.html` |
| US12 | Professor logout | same `logout()` route |

Extra business rules: a professor can only see and grade evaluations of **his own courses**
(other courses → 403), only for students **enrolled** in that course, and a grade can only be
created once per student/evaluation (then it is edited).

## 8. Project structure

```
grade-management-system/
├── main.py                     # get_function(name) searches website/functions/* and exposes app
├── website/
│   ├── app.py                  # the Flask app: all the pages (routes), error pages, security headers
│   ├── auth.py                 # password hashing (Argon2id), login state, access checks
│   ├── validation.py           # checks the grade / comment typed in the forms
│   ├── seed.py                 # demo data (accounts, courses, grades)
│   ├── schema.sql              # CREATE TABLE (the MCD / MLD + the login lock)
│   ├── functions/
│   │   ├── db.py               # connection helpers only: get_connection, run_query, run_one, run_change
│   │   ├── add/                # create records (accounts, grades, enrolments, tables)
│   │   ├── edit/               # update records (grades, session token)
│   │   ├── remove/             # delete or clear records (enrolments, session, failed logins)
│   │   ├── get/                # read, find, and check records
│   │   └── setup/              # wait_for_database.py (used when Docker starts)
│   ├── templates/              # Jinja2 HTML templates (base layout, auth, student, professor, errors)
│   └── static/                 # style.css and app.js, no CDN
├── tests/                      # pytest (conftest.py + test files, including login rules)
├── entrypoint.sh               # wait for DB → create tables → seed → start Gunicorn (main:app)
├── Dockerfile                  # python:3.12-slim, non-root user, Gunicorn
├── docker-compose.yml          # services app + db, volume pgdata, healthcheck
├── docker-compose.test.yml     # runs the tests in Docker with a throw-away PostgreSQL
├── requirements.txt            # pinned runtime dependencies
├── requirements-dev.txt        # + pytest
├── pytest.ini
├── .env.example                # template for .env
├── .dockerignore / .gitignore
└── README.md
```

## 9. Security notes

- **Passwords** are hashed with **Argon2id** (argon2-cffi, OWASP's first recommendation); only the
  hash is stored in `utilisateur.mot_de_passe_hash`.
- **Same error message** for an unknown email and a wrong password.
- **PC lock:** 3 failed logins on the same PC (`gms_pc` cookie, table `tentative_pc`) block that PC for 3 minutes. A correct password does not bypass the lock. Other PCs are not blocked.
- **One active login:** login stores a random token in `utilisateur.jeton_session`. A second login replaces it, so the previous PC is logged out.
- **Access control is done on the server** for every request (`check_access()` + queries filtered by the
  logged-in user). Hiding links in the page is never relied on.
- **CSRF protection** on every form (Flask-WTF); logout is a POST with a CSRF token.
- **Session cookie**: signed with `SECRET_KEY` (from the environment), `HttpOnly`, `SameSite=Lax`,
  1-hour lifetime, new session on login (no session fixation). Set `SESSION_COOKIE_SECURE=true`
  when the site is served over HTTPS.
- **Security headers**: Content-Security-Policy (`'self'` only), `X-Frame-Options: DENY`,
  `X-Content-Type-Options: nosniff`, `Cache-Control: no-store` (no grades left in a shared PC's cache).
- **Validation**: grades must be numbers between 0 and 20 with at most 2 decimals (checked in
  Python **and** by a CHECK constraint in PostgreSQL); comments max 1000 characters.
- **SQL injection**: every query uses `%s` placeholders (psycopg sends the values separately from the SQL text).
- **Containers**: the app runs as a non-root user; PostgreSQL is not exposed on the host;
  credentials come from `.env` (never committed – see `.gitignore`).
- The demo passwords are for the presentation only. Change them / disable `SEED_DEMO_DATA` for real use.

## 10. Running the tests

The tests need a PostgreSQL database (the tables of that database are deleted and re-created
for every test, so never use your real one).

```bash
docker compose -f docker-compose.test.yml up --build --abort-on-container-exit --exit-code-from tests
docker compose -f docker-compose.test.yml down -v
```

They cover password hashing, grade validation, login errors, the 3-attempt PC lock,
one login per account, logout, the empty state, students seeing only their own grades,
403 on professor pages for students, professors not being able to grade other professors'
courses, CSRF, cookie flags and create/update of grades.

## Repository contents

- `INSTALL.txt`: install on Ubuntu, commands only, plus how to update from an older version.
- `RUN_ON_UBUNTU.md` / `RUN_ON_UBUNTU.txt`: longer step-by-step guide for an Ubuntu server.
- `documents/`: planning, research, architecture, English [MCD](documents/mcd.png) and [MLD](documents/mld.png), [Grade Management System documentation](documents/Grade_Management_System_Documentation.docx) (Chapter 4 embeds both diagrams), ER diagram, function list, study guide, demo script, reflection.
- `screenshots/`: screenshots of the website.
