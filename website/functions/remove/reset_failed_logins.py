"""reset_failed_logins: one SQL function. main.py loads it with get_function("reset_failed_logins")."""

from website.functions.db import run_change

# Sets the counter of this PC back to 0 (after a good login or when the lock ends).
def reset_failed_logins(identifiant_pc):
    run_change("DELETE FROM tentative_pc WHERE identifiant_pc = %s", (identifiant_pc,))
