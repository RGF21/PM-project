"""get_pc_attempts: one SQL function. main.py loads it with get_function("get_pc_attempts")."""

from website.functions.db import run_one

# Reads the failed logins of a PC. "bloque" is True while the lock is active.
# Returns None if this PC has no failed login.
def get_pc_attempts(identifiant_pc):
    return run_one(
        """SELECT tentatives, bloque_jusqua,
                  (bloque_jusqua IS NOT NULL AND bloque_jusqua > now()) AS bloque
           FROM tentative_pc WHERE identifiant_pc = %s""",
        (identifiant_pc,))
