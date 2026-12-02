"""密码哈希与单点登录票据。"""
import time

from app import auth


def test_hash_and_verify():
    record = auth.hash_password("s3cret", rounds=1000)
    assert record.startswith("pbkdf2_sha256$")
    assert auth.verify_password("s3cret", record)
    assert not auth.verify_password("wrong", record)


def test_hash_is_salted():
    assert auth.hash_password("same", rounds=1000) != auth.hash_password("same", rounds=1000)


def test_bad_record():
    assert auth.verify_password("x", "not-a-record") is False


def test_ticket_roundtrip(app):
    with app.app_context():
        token = auth.sign_ticket("demo", "alpha")
        data = auth.verify_ticket(token)
        assert data["u"] == "demo" and data["s"] == "alpha"


def test_ticket_rejects_wrong_skill(app):
    with app.app_context():
        token = auth.sign_ticket("demo", "alpha")
        assert auth.verify_ticket(token, skill_id="beta") is None


def test_ticket_expires(app):
    with app.app_context():
        token = auth.sign_ticket("demo", "alpha", ttl=-1)
        assert auth.verify_ticket(token) is None


def test_ticket_tampered(app):
    with app.app_context():
        token = auth.sign_ticket("demo", "alpha")
        body, sig = token.split(".")
        assert auth.verify_ticket(body[::-1] + "." + sig) is None
