"""清单加载的边界：坏清单要给可读的报错，而不是抛 KeyError。"""
import json

import pytest

from app import launcher


def test_load_ok(skills_file):
    data = launcher.load_skills(skills_file)
    assert data["platform"] == "Test Hub"
    assert [s["id"] for s in data["skills"]] == ["alpha", "beta"]


def test_missing_file(tmp_path):
    with pytest.raises(launcher.SkillError) as e:
        launcher.load_skills(tmp_path / "nope.json")
    assert "不存在" in str(e.value)


def test_bad_json(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(launcher.SkillError) as e:
        launcher.load_skills(p)
    assert "JSON" in str(e.value)


def test_web_without_url(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"skills": [{"name": "X", "type": "web"}]}), encoding="utf-8")
    with pytest.raises(launcher.SkillError) as e:
        launcher.load_skills(p)
    assert "url" in str(e.value)


def test_duplicate_id(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"skills": [
        {"id": "a", "name": "A", "url": "http://x/"},
        {"id": "a", "name": "B", "url": "http://y/"},
    ]}), encoding="utf-8")
    with pytest.raises(launcher.SkillError) as e:
        launcher.load_skills(p)
    assert "重复" in str(e.value)


def test_group_by_type():
    skills = [{"type": "web"}, {"type": "exe"}]
    g = launcher.group_by_type(skills)
    assert len(g["web"]) == 1 and len(g["exe"]) == 1


def test_slugify_avoids_collision():
    assert launcher.slugify("Alpha 工具", {"alpha-gong-ju"}) != ""
    assert launcher.slugify("alpha", {"alpha"}) == "alpha-2"
