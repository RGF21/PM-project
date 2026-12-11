"""add_failed_login: one SQL function. main.py loads it with get_function("add_failed_login")."""

from website.functions.db import run_one, run_change

# Adds 1 failed login for this PC. On the 3rd one, the PC is blocked for 3 minutes.
# Returns True if the PC is now blocked.
def add_failed_login(identifiant_pc):
    max_failed_logins = 3   # failed logins allowed before the PC is blocked
    lock_minutes = 3        # how long the PC stays blocked
    row = run_one(
        """INSERT INTO tentative_pc (identifiant_pc, tentatives) VALUES (%s, 1)
           ON CONFLICT (identifiant_pc)
           DO UPDATE SET tentatives = tentative_pc.tentatives + 1
           RETURNING tentatives""",
        (identifiant_pc,))
    if row["tentatives"] >= max_failed_logins:
        run_change(
            """UPDATE tentative_pc SET bloque_jusqua = now() + make_interval(mins => %s)
               WHERE identifiant_pc = %s""",
            (lock_minutes, identifiant_pc))
        return True
    return False
