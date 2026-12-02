"""pytest 公共夹具：每个测试用独立的临时数据目录，互不干扰。"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402


@pytest.fixture()
def skills_file(tmp_path):
    data = {
        "platform": "Test Hub",
        "version": "t1",
        "skills": [
            {
                "id": "alpha",
                "name": "Alpha 工具",
                "type": "web",
                "version": "1.0",
                "desc": "示例",
                "url": "http://127.0.0.1:9/alpha",
            },
            {"name": "Beta 桌面", "type": "exe", "desc": "示例"},
        ],
    }
    p = tmp_path / "skills.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture()
def app(tmp_path, skills_file):
    class TestConfig(Config):
        SECRET_KEY = "test-secret"
        SSO_SECRET = "test-sso"
        DEMO_USER = "demo"
        DEMO_PASSWORD = "demo1234"
        SKILLS_FILE = skills_file
        USAGE_DB = tmp_path / "usage.db"
        DATA_DIR = tmp_path
        HEALTH_ENABLED = False
        TESTING = True
        PLATFORM_NAME = "Test Hub"

    application = create_app(TestConfig)
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def logged_in(client):
    client.post("/login", data={"username": "demo", "password": "demo1234"})
    return client
