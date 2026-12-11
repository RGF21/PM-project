#!/bin/sh
# Container start-up: wait for PostgreSQL, create the tables, add demo data, start Gunicorn.
set -e

# SECRET_KEY signs the login cookie. If none was given in .env we make a random one.
if [ -z "$SECRET_KEY" ]; then
  SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
  export SECRET_KEY
  echo "[entrypoint] No SECRET_KEY given - generated a random one for this run."
fi

echo "[entrypoint] 1/3 Waiting for the database and creating the tables..."
# get_function searches website/functions/setup/ and website/functions/add/ (and the other folders).
python -c "from main import get_function; get_function('wait_for_database')(); get_function('create_tables')()"

echo "[entrypoint] 2/3 Adding the demo data (skipped if already there)..."
python -m website.seed

echo "[entrypoint] 3/3 Starting the web server: $*"
exec "$@"
