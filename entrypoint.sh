#!/bin/sh
# Container start-up: wait for PostgreSQL, apply migrations, seed demo data, start Gunicorn.
set -e

# A SECRET_KEY is required to sign sessions. If none was provided we generate one
# for this container run (all Gunicorn workers inherit it). Sessions are then
# invalidated on restart - set SECRET_KEY in .env to keep them.
if [ -z "$SECRET_KEY" ]; then
  SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
  export SECRET_KEY
  echo "[entrypoint] SECRET_KEY not set - generated a random one for this run."
fi

echo "[entrypoint] Waiting for the database..."
python - <<'PY'
import os, sys, time
import sqlalchemy as sa
url = os.environ["DATABASE_URL"]
for attempt in range(1, 31):
    try:
        with sa.create_engine(url, connect_args={"connect_timeout": 3}).connect() as conn:
            conn.execute(sa.text("SELECT 1"))
        print(f"[entrypoint] Database is ready (attempt {attempt}).")
        break
    except Exception as exc:  # noqa: BLE001
        print(f"[entrypoint] Database not ready yet ({exc.__class__.__name__}), retrying...")
        time.sleep(2)
else:
    sys.exit("[entrypoint] Database never became ready - giving up.")
PY

echo "[entrypoint] Applying migrations (alembic upgrade head)..."
flask db upgrade

echo "[entrypoint] Seeding demo data (idempotent)..."
flask seed

echo "[entrypoint] Starting: $*"
exec "$@"
