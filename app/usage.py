"""按账号的使用统计：SQLite 单文件，写入失败不影响主流程。

两张表就够回答管理层最关心的三个问题：
- 谁在用（users）
- 用了哪个系统、多久（sessions）
- 什么时候点的（events）
"""
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    ts        INTEGER NOT NULL,
    event     TEXT    NOT NULL,
    skill_id  TEXT,
    user_id   TEXT,
    ip        TEXT,
    ua        TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ident      TEXT NOT NULL UNIQUE,   -- user_id + skill_id
    user_id    TEXT,
    skill_id   TEXT NOT NULL,
    started_at INTEGER,
    last_at    INTEGER,
    seconds    INTEGER DEFAULT 0,
    hits       INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_sessions_skill ON sessions(skill_id);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
"""


def connect(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def log_event(db_path, event, skill_id=None, user_id=None, ip=None, ua=None):
    """写事件与滚动会话。任何异常都吞掉——统计不该挡住业务。"""
    try:
        now = int(time.time())
        with connect(db_path) as conn:
            conn.execute(
                "INSERT INTO events(ts,event,skill_id,user_id,ip,ua) VALUES(?,?,?,?,?,?)",
                (now, event, skill_id, user_id, ip, ua),
            )
            if skill_id:
                ident = f"{user_id or 'anon'}::{skill_id}"
                row = conn.execute("SELECT id,last_at FROM sessions WHERE ident=?", (ident,)).fetchone()
                if row:
                    gap = max(0, now - (row["last_at"] or now))
                    # 间隔超过 30 分钟视为新的一次会话，避免挂机把时长算大
                    extra = gap if gap <= 1800 else 0
                    conn.execute(
                        "UPDATE sessions SET last_at=?, seconds=seconds+?, hits=hits+1 WHERE id=?",
                        (now, extra, row["id"]),
                    )
                else:
                    conn.execute(
                        "INSERT INTO sessions(ident,user_id,skill_id,started_at,last_at,seconds,hits)"
                        " VALUES(?,?,?,?,?,0,1)",
                        (ident, user_id, skill_id, now, now),
                    )
            conn.commit()
    except Exception:
        pass


def summarize(db_path, limit=10):
    """首页统计卡：总览 + 每个系统的使用量，全部按真实记录聚合。"""
    empty = {"sessions": 0, "users": 0, "seconds": 0, "skills": [], "recent": []}
    try:
        with connect(db_path) as conn:
            total = conn.execute(
                "SELECT COUNT(*) AS s, COUNT(DISTINCT user_id) AS u, COALESCE(SUM(seconds),0) AS sec FROM sessions"
            ).fetchone()
            rows = conn.execute(
                "SELECT skill_id, COUNT(*) AS sessions, COUNT(DISTINCT user_id) AS users,"
                " COALESCE(SUM(seconds),0) AS sec FROM sessions"
                " GROUP BY skill_id ORDER BY sessions DESC LIMIT ?",
                (limit,),
            ).fetchall()
            recent = conn.execute(
                "SELECT skill_id, user_id, last_at FROM sessions ORDER BY last_at DESC LIMIT 8"
            ).fetchall()
        return {
            "sessions": total["s"],
            "users": total["u"],
            "seconds": total["sec"],
            "skills": [dict(r) for r in rows],
            "recent": [dict(r) for r in recent],
        }
    except Exception:
        return empty


def humanize(seconds: int) -> str:
    seconds = int(seconds or 0)
    if seconds < 60:
        return f"{seconds} 秒"
    if seconds < 3600:
        return f"{seconds // 60} 分钟"
    return f"{seconds / 3600:.1f} 小时"
