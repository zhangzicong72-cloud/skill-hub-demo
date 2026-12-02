"""路由行为：登录拦截、票据入口、错误页、探活。"""
def test_index_requires_login(client):
    r = client.get("/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_login_failure(client):
    r = client.post("/login", data={"username": "demo", "password": "bad"})
    assert r.status_code == 200
    assert "账号或密码不对".encode() in r.data


def test_login_success_and_home(logged_in):
    r = logged_in.get("/")
    assert r.status_code == 200
    assert "Alpha 工具".encode() in r.data


def test_enter_redirects_with_ticket(logged_in):
    r = logged_in.get("/enter/alpha")
    assert r.status_code == 302
    assert "ticket=" in r.headers["Location"]


def test_enter_unknown_skill_goes_home(logged_in):
    r = logged_in.get("/enter/nope")
    assert r.status_code == 302 and r.headers["Location"].endswith("/")


def test_stats_page(logged_in):
    r = logged_in.get("/stats")
    assert r.status_code == 200
    assert "使用统计".encode() in r.data


def test_healthz_ok(app):
    client = app.test_client()
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.get_json()["ok"] is True


def test_404_page_has_next_step(client):
    r = client.get("/no-such-page")
    assert r.status_code == 404
    assert "这一页不存在".encode() in r.data


def test_security_headers(client):
    r = client.get("/login")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "SAMEORIGIN"
