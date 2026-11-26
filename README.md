# Grade Management System

Web application for a school: students sign in and see only their own grades, and professors create and update grades (0–20) for evaluations of their own courses. It is a BTS Cloud Computing project (Luxembourg), built with Python, Flask, PostgreSQL 16, and Docker Compose. On first start the app waits for the database, applies the Alembic migration, and loads demo accounts, courses, and grades.

## Features

### Student

- Sign in with a school email and password. An unknown email and a wrong password produce the same message, and the password field is hidden.
- See only their own grades, grouped by course, with a simple average per course.
- Open a grade to see the course, evaluation (title, date, type), the mark, and the teacher's comment.
- See a clear empty-state message when they have no grades yet.
- Sign out. Logout is a POST that clears the session.

### Professor

- Sign in and open a dashboard that lists only their own courses and evaluations.
- Search the students enrolled in those courses by last name, first name, student number, email, or class. An empty search result has its own message.
- Create a grade from 0 to 20 (at most two decimal places) with an optional comment, for a student enrolled in that course.
- Update an existing grade. A second grade for the same student and evaluation is refused; the existing row is edited instead.
- Stay inside their own courses: another professor's evaluation returns 403, and a student who is not enrolled cannot receive a grade.
- Students who open a professor page receive 403, and professors who open a student page receive 403.

## Tech stack

| Area | Choice |
|---|---|
| Language | Python 3.12 |
| Web framework | Flask 3 (Jinja2 templates, plain CSS, no CDN) |
| Application server | Gunicorn (3 workers) |
| Database | PostgreSQL 16 (official image) |
| Driver / ORM | psycopg 3, SQLAlchemy 2, Flask-SQLAlchemy |
| Migrations | Alembic via Flask-Migrate (`migrations/`) |
| Password hashing | argon2-cffi (Argon2id, random salt per password) |
| CSRF | Flask-WTF `CSRFProtect` |
| Containers | Docker Compose: services `app` and `db`, named volume `pgdata` |
| Tests | pytest (25 tests, in-memory SQLite by default) |

## Architecture

```
 Browser ── HTTP :8000 ──►  app container (python:3.12-slim, non-root user)
                            entrypoint.sh:
                              wait for PostgreSQL → flask db upgrade → flask seed → gunicorn
                            Flask blueprints: auth, student, professor
                                  │  SQLAlchemy + psycopg
                                  ▼
                            db container (postgres:16)
                            healthcheck: pg_isready
                            named volume: pgdata  →  /var/lib/postgresql/data
```

`docker-compose.yml` starts two services. `db` uses the `postgres:16` image and stores its files in the named volume `pgdata`, so data survives `docker compose down` and is removed only by `docker compose down -v`. A healthcheck runs `pg_isready`. The `app` service is built from the `Dockerfile`, depends on `db` with `condition: service_healthy`, and is the only service that publishes a host port (`8000` by default, overridable with `APP_PORT`). The app image also defines a healthcheck against `http://127.0.0.1:8000/health`. PostgreSQL is reachable on the Compose network as host `db`, port `5432`; that port is not mapped to the host.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows or macOS), or Docker Engine plus the Compose plugin (Linux). `docker compose version` should print a version.
- [Git](https://git-scm.com/).

Python on the host is needed only if you run the test suite outside Docker.

## Quick start

```bash
git clone https://github.com/RGF21/PM-project.git
cd PM-project
```

Copy the example environment file, then edit it.

macOS and Linux:

```bash
cp .env.example .env
```

Windows Command Prompt:

```cmd
copy .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

In `.env`, replace at least these two values:

- `POSTGRES_PASSWORD` — password for the `app` PostgreSQL user. The example file ships with the placeholder `change-this-db-password`.
- `SECRET_KEY` — signs the session cookie and CSRF tokens. Generate one with:

  ```bash
  python -c "import secrets; print(secrets.token_hex(32))"
  ```

Leave `SEED_DEMO_DATA=true` for the classroom demo. Set `SESSION_COOKIE_SECURE=true` only when the site is served over HTTPS. `APP_PORT` is the port opened on your machine (default `8000`).

If you skip creating `.env`, Compose still starts: `docker-compose.yml` falls back to database name `grades`, user `app`, and password `changeme`, and `entrypoint.sh` generates a one-off `SECRET_KEY` for that container run. Use that path only for a local demo, and prefer a real `.env` when you keep the project on a shared computer.

Start the stack:

```bash
docker compose up --build
```

The first start builds the image, waits until PostgreSQL is healthy, creates the tables, and inserts the demo data. Later starts can omit `--build` unless you changed the code or the dependencies.

Open [http://localhost:8000](http://localhost:8000) and sign in with one of the accounts below.

### Stop and reset

Stop the containers and keep the database volume:

```bash
docker compose down
```

Stop the containers and delete `pgdata` (the next `docker compose up` creates an empty database and seeds it again):

```bash
docker compose down -v
```

Logs while the stack is running:

```bash
docker compose logs -f app
```

## Demo accounts

These accounts are inserted by `app/seed.py` when `SEED_DEMO_DATA` is true. Seeding is skipped if `prof.martin@school.lu` already exists.

| Role | Name | Email | Password | What you will see |
|---|---|---|---|---|
| Professor | Claire Martin | `prof.martin@school.lu` | `Prof123!` | Python Programming (coefficient 3) and Databases (coefficient 2) |
| Professor | Marc Dupont | `prof.dupont@school.lu` | `Prof123!` | Mathematics (coefficient 2) |
| Student | Alex Weber | `alex.student@school.lu` | `Student123!` | Enrolled in all three courses, with grades |
| Student | Emma Schmit | `emma.student@school.lu` | `Student123!` | Enrolled in all three courses, with grades |
| Student | Lucas Muller | `lucas.student@school.lu` | `Student123!` | Enrolled in Python Programming and Mathematics, with grades |
| Student | Sofia Rossi | `sofia.student@school.lu` | `Student123!` | Enrolled in Python Programming and Databases, and **no grades yet** |

Class for every student: `BTS-CC1`. Student numbers: Alex `E2025001`, Emma `E2025002`, Lucas `E2025003`, Sofia `E2025004`.

The seed also creates five evaluations (two in Python Programming, two in Databases, one in Mathematics) and ten grades. Sofia is the empty-state example.

## Running the tests

The suite is 25 pytest tests in `tests/`. They use an in-memory SQLite database (`config.TestingConfig`) and do not need PostgreSQL or Docker. To point them at PostgreSQL instead, set `TEST_DATABASE_URL` (for example `postgresql+psycopg://app:password@localhost:5432/grades_test`).

Create a virtual environment, install the dev requirements, and run pytest.

macOS and Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Windows Command Prompt:

```cmd
py -3 -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements-dev.txt
pytest
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest
```

`pytest.ini` sets `testpaths = tests` and quiet output. A successful run ends with `25 passed`.

The `app` image does not include this suite. The `Dockerfile` installs `requirements.txt` only, and `.dockerignore` excludes `tests/`, so `pytest` is not available inside the running container. Run the commands above on the host.

## Project structure

```
PM-project/
├── app/
│   ├── __init__.py          # app factory, security headers, /health, error pages
│   ├── models.py            # SQLAlchemy models (French table names)
│   ├── auth.py              # login / logout
│   ├── student.py           # student pages
│   ├── professor.py         # professor pages
│   ├── security.py          # Argon2id hashing, login_required, role_required
│   ├── validation.py        # grade and comment validation
│   ├── seed.py              # demo data and the `flask seed` command
│   ├── static/style.css
│   └── templates/           # auth, student, professor, errors
├── migrations/              # Alembic environment and the initial schema revision
├── tests/                   # pytest suite (conftest, access, professor, security)
├── config.py                # configuration from environment variables
├── wsgi.py                  # Gunicorn and Flask CLI entry point
├── entrypoint.sh            # wait for the database, migrate, seed, then exec
├── Dockerfile               # python:3.12-slim, non-root user, Gunicorn
├── docker-compose.yml       # app + db, volume pgdata, database healthcheck
├── requirements.txt         # pinned runtime dependencies
├── requirements-dev.txt     # runtime dependencies plus pytest
├── pytest.ini
├── .env.example             # copy to .env (never commit .env)
├── .dockerignore
├── .gitattributes           # shell scripts stay LF, including on Windows
├── .gitignore
└── README.md
```

## Data model

Table and column names follow the French ER diagram. A leading `#` marks a foreign key. Composite primary keys are written with `+`.

| Table | Keys and columns |
|---|---|
| `utilisateur` | **id_utilisateur** PK, nom, prenom, email UNIQUE, mot_de_passe_hash, role (`etudiant` or `professeur`) |
| `etudiant` | **#id_utilisateur** PK/FK → `utilisateur`, numero_etudiant UNIQUE, classe |
| `professeur` | **#id_utilisateur** PK/FK → `utilisateur`, specialite |
| `cours` | **id_cours** PK, nom_cours, coefficient `NUMERIC(4,2)` (must be > 0), **#id_professeur** FK → `professeur` |
| `evaluation` | **id_evaluation** PK, titre, date, type, **#id_cours** FK → `cours` |
| `note` | **#id_etudiant + #id_evaluation** PK, valeur_note `NUMERIC(4,2)` CHECK 0–20, commentaire, date_saisie |
| `inscription` | **#id_etudiant + #id_cours** PK (enrolment of a student in a course) |

`etudiant` and `professeur` share the user's primary key (one-to-one). Deleting a user cascades to the matching student or professor row. Deleting a professor is refused while one of their courses still exists (`ON DELETE RESTRICT` on `cours.id_professeur`).

## Security

- Passwords are hashed with **Argon2id** (`argon2-cffi`). Only `mot_de_passe_hash` is stored. Login compares a dummy hash when the email is unknown so the response time stays similar, and an outdated hash is replaced on the next successful login.
- **CSRF** protection (Flask-WTF) covers every form, including logout. A missing or invalid token returns 400.
- **Role checks** run on the server. `login_required` sends anonymous users to `/login`. `role_required` returns 403 when the signed-in role does not match the page. Student queries filter on the session user id, and professor queries filter on that professor's courses.
- The session cookie is signed, `HttpOnly`, `SameSite=Lax`, and lasts one hour. Login starts a new session. Responses send `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Cache-Control: no-store`.
- Grades are checked in Python and again by the PostgreSQL `CHECK` constraint `ck_note_valeur_0_20`. Queries go through SQLAlchemy parameters.
- The app container runs as a non-root user. Database credentials come from the environment.
- The Compose fallback database password **`changeme`** (user `app`, database `grades`) is for a local demo only, and only when `POSTGRES_PASSWORD` is unset. Copy `.env.example` to `.env`, set your own `POSTGRES_PASSWORD` and `SECRET_KEY`, and do not commit `.env`. The demo account passwords in the table above are for the classroom presentation.

## Troubleshooting

**Port 8000 is already in use.** Another program is bound to the app port. Either stop that program, or set `APP_PORT=8001` in `.env`, run `docker compose up --build` again, and open [http://localhost:8001](http://localhost:8001).

**Port 5432 is already in use.** This Compose file does not publish PostgreSQL on the host, so a local PostgreSQL listening on 5432 does not block `docker compose up`. You only hit this error if you add a `ports` entry on the `db` service (or you run a second Postgres that binds 5432). Stop the other server, or map a free host port such as `"5433:5432"`.

**Docker is not running.** Start Docker Desktop and wait until it reports that the engine is running. On Linux, start the service (`sudo systemctl start docker`) and check `docker info`. Then run `docker compose up --build` again.

**`entrypoint.sh`: bad interpreter or “no such file or directory”.** The script was saved with Windows CRLF line endings, so the shebang is `#!/bin/sh\r` and the container cannot execute it. This repository sets `*.sh text eol=lf` in `.gitattributes`, so a fresh clone checks the file out with LF endings. If an editor converted it, convert it back to LF (`dos2unix entrypoint.sh`, or save the file as LF in the editor) and rebuild with `docker compose up --build`.

**The database never becomes ready.** `entrypoint.sh` retries the connection for about a minute, then exits. Check `docker compose ps` (the `db` service should become `healthy`) and `docker compose logs db`. A first start is slower because the images are still downloading. If the volume is left over from a failed init, reset it with `docker compose down -v` and start again. The `app` service waits for the `db` healthcheck before it starts, and the entrypoint waits again before `flask db upgrade`.

## School project

BTS Cloud Computing — Luxembourg.

Team members: _add your names here_.
