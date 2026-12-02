"""清单加载：把 JSON 变成首页卡片与路由需要的结构。

设计要点（真实项目里最有价值的一条）：**新增一个工具只改清单，不改代码**。
清单里每一项同时决定了卡片、路由前缀、下游地址与展示顺序。
"""
import json
import re
from pathlib import Path


class SkillError(ValueError):
    """清单格式错误。报错要能被人读懂，而不是抛一行 KeyError。"""


def slugify(name: str, existing=()) -> str:
    """把系统名转成稳定 id：中文按拼音无法处理时退化为 sk-<hash 片段>。"""
    s = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    if not s:
        s = "sk-" + format(abs(hash(name)) % 0xFFFF, "04x")
    base, i = s, 2
    while s in existing:
        s = f"{base}-{i}"
        i += 1
    return s


def load_skills(path) -> dict:
    """读取清单文件。返回 {platform, version, feedback, skills[]}。"""
    p = Path(path)
    if not p.exists():
        raise SkillError(f"清单文件不存在：{p.name}（可从 skills.example.json 复制）")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SkillError(f"清单不是合法 JSON：第 {exc.lineno} 行 {exc.msg}") from exc

    skills = []
    seen = set()
    for idx, raw in enumerate(data.get("skills", []), start=1):
        if not isinstance(raw, dict):
            raise SkillError(f"第 {idx} 项不是对象")
        name = (raw.get("name") or "").strip()
        if not name:
            raise SkillError(f"第 {idx} 项缺少 name")
        sid = (raw.get("id") or "").strip() or slugify(name, seen)
        if sid in seen:
            raise SkillError(f"id 重复：{sid}")
        seen.add(sid)

        item = {
            "id": sid,
            "name": name,
            "type": (raw.get("type") or "web").lower(),
            "version": raw.get("version") or "",
            "desc": raw.get("desc") or "",
            "url": raw.get("url") or "",          # web 型：下游地址
            "path": raw.get("path") or f"/tools/{sid}",  # web 型：平台内挂载前缀
            "entry": raw.get("entry") or "",      # exe 型：启动文件说明
            "tags": raw.get("tags") or [],
        }
        if item["type"] == "web" and not item["url"]:
            raise SkillError(f"{name} 是 web 型，但缺少 url")
        skills.append(item)

    return {
        "platform": data.get("platform") or "Skill Hub",
        "version": data.get("version") or "demo",
        "feedback": data.get("feedback") or "",
        "skills": skills,
    }


def group_by_type(skills):
    """首页分区：网页型与桌面型分开展示，避免操作方式混淆。"""
    return {
        "web": [s for s in skills if s["type"] == "web"],
        "exe": [s for s in skills if s["type"] != "web"],
    }
