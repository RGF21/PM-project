"""WSGI entry point used by Gunicorn (`gunicorn wsgi:app`) and the Flask CLI."""
from app import create_app

app = create_app()
