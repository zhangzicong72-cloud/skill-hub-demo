"""使用统计：会话滚动与聚合。"""
from app import usage


def test_event_creates_session(app):
    db = app.config["USAGE_DB"]
    usage.log_event(db, "enter", skill_id="alpha", user_id="demo")
    summary = usage.summarize(db)
    assert summary["sessions"] == 1
    assert summary["users"] == 1
    assert summary["skills"][0]["skill_id"] == "alpha"


def test_same_user_same_skill_is_one_session(app):
    db = app.config["USAGE_DB"]
    for _ in range(3):
        usage.log_event(db, "enter", skill_id="alpha", user_id="demo")
    assert usage.summarize(db)["sessions"] == 1


def test_anonymous_does_not_break(app):
    db = app.config["USAGE_DB"]
    usage.log_event(db, "home", user_id=None)
    assert usage.summarize(db)["sessions"] == 0


def test_humanize():
    assert usage.humanize(30) == "30 秒"
    assert usage.humanize(120) == "2 分钟"
    assert usage.humanize(7200) == "2.0 小时"


def test_summarize_on_empty_db(app):
    assert usage.summarize(app.config["USAGE_DB"])["sessions"] == 0
