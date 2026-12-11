"""save_session_token: one SQL function. main.py loads it with get_function("save_session_token")."""

from website.functions.db import run_change

# Saves the session token of the PC that just logged in to this account.
# The older PC still has the old token, so it is logged out on its next click.
def save_session_token(id_utilisateur, jeton):
    run_change("UPDATE utilisateur SET jeton_session = %s WHERE id_utilisateur = %s",
               (jeton, id_utilisateur))
