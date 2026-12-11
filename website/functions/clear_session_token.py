"""clear_session_token: one SQL function. main.py loads it with get_function("clear_session_token")."""

from website.functions.db import run_change

# Removes the session token at logout, but only if it is still OUR token
# (if another PC logged in since, we must not log that PC out).
def clear_session_token(id_utilisateur, jeton):
    run_change("""UPDATE utilisateur SET jeton_session = NULL
                  WHERE id_utilisateur = %s AND jeton_session = %s""",
               (id_utilisateur, jeton))
