"""应用配置：全部来自环境变量，仓库内不保存任何密钥。"""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _flag(name, default=False):
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # 会话与票据签名密钥：生产环境必须由环境变量注入，未设置时每次启动随机生成
    SECRET_KEY = os.environ.get("APP_SECRET_KEY") or secrets.token_hex(32)
    SSO_SECRET = os.environ.get("APP_SSO_SECRET") or SECRET_KEY

    # 演示账号：真实系统应改为数据库 + 加盐哈希，这里用环境变量注入便于演示
    DEMO_USER = os.environ.get("APP_DEMO_USER", "demo")
    DEMO_PASSWORD = os.environ.get("APP_DEMO_PASSWORD", "demo1234")

    # 会话有效期（小时），勾选「记住我」时的天数
    SESSION_HOURS = int(os.environ.get("APP_SESSION_HOURS", "12"))
    REMEMBER_DAYS = int(os.environ.get("APP_REMEMBER_DAYS", "7"))

    # 单点登录票据有效期（秒）：只给下游一次性兑换使用，越短越安全
    TICKET_TTL = int(os.environ.get("APP_TICKET_TTL", "120"))

    # 数据与清单路径
    DATA_DIR = Path(os.environ.get("APP_DATA_DIR", BASE_DIR / "data"))
    SKILLS_FILE = Path(os.environ.get("APP_SKILLS_FILE", BASE_DIR / "skills.example.json"))
    USAGE_DB = Path(os.environ.get("APP_USAGE_DB", BASE_DIR / "data" / "usage.db"))

    # 是否开启探活（会对外发起请求，离线演示可关闭）
    HEALTH_ENABLED = _flag("APP_HEALTH_ENABLED", True)
    HEALTH_TIMEOUT = float(os.environ.get("APP_HEALTH_TIMEOUT", "1.5"))

    # 下游演示服务的挂载前缀
    DEMO_DOWNSTREAM_PREFIX = os.environ.get("APP_DOWNSTREAM_PREFIX", "/demo/downstream")
