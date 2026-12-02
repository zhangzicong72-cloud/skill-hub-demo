"""登录与单点登录票据。

两个可展示的技术点：
1) 密码用 PBKDF2-HMAC-SHA256 + 随机盐存储，比对用 compare_digest；
2) 平台签发一次性票据交给下游校验，下游不必再维护一套账号。
"""
import base64
import hashlib
import hmac
import json
import time
from functools import wraps

from flask import current_app, g, redirect, request, session, url_for

PBKDF2_ROUNDS = 120_000


# ---------------------------------------------------------------- 密码


def hash_password(password: str, salt: str = None, rounds: int = PBKDF2_ROUNDS) -> str:
    salt = salt or base64.b16encode(__import__("os").urandom(16)).decode()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), rounds)
    return f"pbkdf2_sha256${rounds}${salt}${base64.b64encode(dk).decode()}"


def verify_password(password: str, record: str) -> bool:
    try:
        algo, rounds, salt, digest = record.split("$", 3)
    except ValueError:
        return False
    if algo != "pbkdf2_sha256":
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(rounds))
    return hmac.compare_digest(base64.b64encode(dk).decode(), digest)


# ---------------------------------------------------------------- 会话


def authenticate(username: str, password: str):
    """演示用单账号校验；真实系统在这里换成用户表查询。"""
    cfg = current_app.config
    if not username or not password:
        return None
    if username != cfg["DEMO_USER"]:
        return None
    if not hmac.compare_digest(password, cfg["DEMO_PASSWORD"]):
        return None
    return {"username": username, "name": username, "source": "local"}


def login_user(user: dict, remember: bool = False):
    cfg = current_app.config
    session.clear()
    session["user"] = user
    session["iat"] = int(time.time())
    session["ttl"] = (cfg["REMEMBER_DAYS"] * 86400) if remember else (cfg["SESSION_HOURS"] * 3600)
    session.permanent = bool(remember)


def current_user():
    if "user" not in g:
        g.user = session.get("user")
    return g.user


def is_logged_in() -> bool:
    user = current_user()
    if not user:
        return False
    iat, ttl = session.get("iat", 0), session.get("ttl", 0)
    return (time.time() - iat) < ttl


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not is_logged_in():
            return redirect(url_for("views.login", next=request.full_path))
        return view(*args, **kwargs)

    return wrapper


# ---------------------------------------------------------------- 票据


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sign_ticket(username: str, skill_id: str, ttl: int = None) -> str:
    """生成给下游的一次性票据：payload.exp + HMAC-SHA256 签名。"""
    cfg = current_app.config
    ttl = cfg["TICKET_TTL"] if ttl is None else ttl
    payload = json.dumps(
        {"u": username, "s": skill_id, "exp": int(time.time()) + ttl},
        separators=(",", ":"),
    )
    sig = hmac.new(cfg["SSO_SECRET"].encode(), payload.encode(), hashlib.sha256).digest()
    return f"{_b64(payload.encode())}.{_b64(sig)}"


def verify_ticket(token: str, skill_id: str = None):
    """下游侧校验：签名不符、过期、用途不符都返回 None。"""
    cfg = current_app.config
    try:
        body, sig = token.split(".", 1)
        payload = _unb64(body)
        expect = hmac.new(cfg["SSO_SECRET"].encode(), payload, hashlib.sha256).digest()
        if not hmac.compare_digest(expect, _unb64(sig)):
            return None
        data = json.loads(payload)
    except Exception:
        return None
    if data.get("exp", 0) < time.time():
        return None
    if skill_id and data.get("s") != skill_id:
        return None
    return data
