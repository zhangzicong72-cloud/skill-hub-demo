"""生成演示数据：让统计页看起来像「真的有人在用」。

这些数字是**程序生成的示例数据**，不对应任何真实业务。
运行：python scripts/seed_demo.py
"""
import random
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Config  # noqa: E402
from app.usage import connect  # noqa: E402

SKILLS = ["doc-center", "form-builder", "data-check", "batch-rename"]
USERS = ["alice", "bob", "carol", "dave", "erin", "frank"]
DAYS = 14


def main():
    random.seed(7)
    db = Path(Config.USAGE_DB)
    conn = connect(db)
    now = int(time.time())
    rows = 0
    with conn:
        conn.execute("DELETE FROM sessions")
        conn.execute("DELETE FROM events")
        for day in range(DAYS, 0, -1):
            base = now - day * 86400
            for skill in SKILLS:
                for _ in range(random.randint(1, 4)):
                    user = random.choice(USERS)
                    started = base + random.randint(8, 20) * 3600
                    seconds = random.choice([18, 24, 32, 45, 61, 95, 140, 210])
                    hits = random.randint(2, 9)
                    conn.execute(
                        "INSERT OR REPLACE INTO sessions"
                        "(ident,user_id,skill_id,started_at,last_at,seconds,hits)"
                        " VALUES(?,?,?,?,?,?,?)",
                        (f"{user}::{skill}::{started}", user, skill, started,
                         started + seconds, seconds, hits),
                    )
                    conn.execute(
                        "INSERT INTO events(ts,event,skill_id,user_id) VALUES(?,?,?,?)",
                        (started, "enter", skill, user),
                    )
                    rows += 1
    print(f"已写入 {rows} 条示例会话 → {db}")


if __name__ == "__main__":
    main()
