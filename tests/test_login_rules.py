"""Login rules: PC lock after 3 failed logins, and one account = one logged-in PC."""
from conftest import login
from website.functions.db import run_change, run_one

LOCK_MESSAGE = "Too many failed attempts. Try again in 3 minutes."
ALEX = "alex.student@school.lu"


# The gms_pc id that the test browser received.
def pc_id_of(client):
    cookie = client.get_cookie("gms_pc")
    return cookie.value if cookie else None


def test_pc_gets_a_gms_pc_cookie(client):
    client.get("/login")
    cookie = client.get_cookie("gms_pc")
    assert cookie is not None and len(cookie.value) == 32
    assert cookie.http_only and cookie.same_site == "Lax"


def test_three_failed_logins_block_this_pc_even_with_right_password(client):
    assert login(client, ALEX, "wrong").status_code == 401
    assert login(client, "nobody@school.lu", "wrong").status_code == 401  # unknown e-mail counts
    r = login(client, ALEX, "wrong")                                      # 3rd failure
    assert r.status_code == 429
    assert LOCK_MESSAGE in r.get_data(as_text=True)
    r = login(client, ALEX, "Student123!")                                # right password, still blocked
    assert r.status_code == 429
    assert LOCK_MESSAGE in r.get_data(as_text=True)
    assert client.get("/student/grades").status_code == 302              # not logged in
    row = run_one("SELECT bloque_jusqua > now() + interval '2 minutes' AS ok "
                  "FROM tentative_pc WHERE identifiant_pc = %s", (pc_id_of(client),))
    assert row["ok"]                                                      # about 3 minutes


def test_empty_fields_do_not_count(client):
    for _ in range(5):
        assert login(client, ALEX, "").status_code == 400
    assert login(client, ALEX, "Student123!").status_code == 302


def test_other_pc_can_still_log_in_to_the_same_account(app, client):
    for _ in range(3):
        login(client, ALEX, "wrong")
    other_pc = app.test_client()
    r = login(other_pc, ALEX, "Student123!")
    assert r.status_code == 302                     # the account is NOT locked
    assert other_pc.get("/student/grades").status_code == 200


def test_login_works_again_after_the_lock_time(client):
    for _ in range(3):
        login(client, ALEX, "wrong")
    # Instead of waiting 3 minutes, we move the end of the lock into the past.
    run_change("UPDATE tentative_pc SET bloque_jusqua = now() - interval '1 second' "
               "WHERE identifiant_pc = %s", (pc_id_of(client),))
    r = login(client, ALEX, "Student123!")
    assert r.status_code == 302
    assert run_one("SELECT * FROM tentative_pc WHERE identifiant_pc = %s",
                   (pc_id_of(client),)) is None     # counter back to 0


def test_counter_restarts_after_lock_time(client):
    for _ in range(3):
        login(client, ALEX, "wrong")
    run_change("UPDATE tentative_pc SET bloque_jusqua = now() - interval '1 second'")
    assert login(client, ALEX, "wrong").status_code == 401   # 1st failure of a new round


def test_good_login_resets_the_counter(client):
    login(client, ALEX, "wrong")
    login(client, ALEX, "wrong")
    assert login(client, ALEX, "Student123!").status_code == 302
    client.post("/logout")
    login(client, ALEX, "wrong")
    login(client, ALEX, "wrong")
    assert login(client, ALEX, "Student123!").status_code == 302   # not blocked


def test_second_pc_logs_out_the_first_pc(app):
    pc1 = app.test_client()
    pc2 = app.test_client()
    assert login(pc1, ALEX, "Student123!").status_code == 302
    assert pc1.get("/student/grades").status_code == 200
    assert login(pc2, ALEX, "Student123!").status_code == 302      # new login works
    assert pc2.get("/student/grades").status_code == 200
    r = pc1.get("/student/grades")                                  # old PC is logged out
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert "logged in on another PC" in pc1.get("/login").get_data(as_text=True)
    assert pc2.get("/student/grades").status_code == 200


def test_old_pc_logout_does_not_log_out_the_new_pc(app):
    pc1 = app.test_client()
    pc2 = app.test_client()
    login(pc1, ALEX, "Student123!")
    login(pc2, ALEX, "Student123!")
    pc1.post("/logout")
    assert pc2.get("/student/grades").status_code == 200


def test_logout_clears_the_token(client):
    login(client, ALEX, "Student123!")
    client.post("/logout")
    row = run_one("SELECT jeton_session FROM utilisateur WHERE email = %s", (ALEX,))
    assert row["jeton_session"] is None


def test_two_different_accounts_can_be_logged_in_at_the_same_time(app):
    pc1 = app.test_client()
    pc2 = app.test_client()
    login(pc1, ALEX, "Student123!")
    login(pc2, "prof.martin@school.lu", "Prof123!")
    assert pc1.get("/student/grades").status_code == 200
    assert pc2.get("/professor/").status_code == 200
