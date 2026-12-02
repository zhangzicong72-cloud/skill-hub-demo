"""路由：首页、登录、进入系统、统计、探活、下游校验演示。"""
import time

from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from . import auth, launcher, usage

views = Blueprint("views", __name__)


@views.app_context_processor
def inject_globals():
    return {
        "current_user": auth.current_user(),
        "platform_name": current_app.config.get("PLATFORM_NAME", "Skill Hub"),
    }


# ---------------------------------------------------------------- 首页


@views.route("/")
@auth.login_required
def index():
    data = launcher.load_skills(current_app.config["SKILLS_FILE"])
    groups = launcher.group_by_type(data["skills"])
    usage.log_event(
        current_app.config["USAGE_DB"],
        "home",
        user_id=auth.current_user()["username"],
        ip=request.remote_addr,
        ua=request.headers.get("User-Agent", "")[:120],
    )
    return render_template(
        "index.html",
        platform=data["platform"],
        version=data["version"],
        web_skills=groups["web"],
        exe_skills=groups["exe"],
        stats=usage.summarize(current_app.config["USAGE_DB"]),
        humanize=usage.humanize,
        names={s["id"]: s["name"] for s in data["skills"]},
    )


# ---------------------------------------------------------------- 登录


@views.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user = auth.authenticate(request.form.get("username", ""), request.form.get("password", ""))
        if user:
            auth.login_user(user, remember=request.form.get("remember") == "on")
            nxt = request.args.get("next") or url_for("views.index")
            return redirect(nxt if nxt.startswith("/") else url_for("views.index"))
        error = "账号或密码不对。演示账号见 README。"
    return render_template("login.html", error=error, next=request.args.get("next", ""))


@views.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("views.login"))


# ---------------------------------------------------------------- 进入系统


@views.route("/enter/<skill_id>")
@auth.login_required
def enter(skill_id):
    """平台入口：签一张短票，跳到下游；下游校验后建立自己的会话。"""
    data = launcher.load_skills(current_app.config["SKILLS_FILE"])
    skill = next((s for s in data["skills"] if s["id"] == skill_id), None)
    if not skill:
        return redirect(url_for("views.index"))

    user = auth.current_user()["username"]
    usage.log_event(
        current_app.config["USAGE_DB"],
        "enter",
        skill_id=skill_id,
        user_id=user,
        ip=request.remote_addr,
        ua=request.headers.get("User-Agent", "")[:120],
    )

    if skill["type"] != "web":
        # 桌面型：真实项目里返回下载包地址，这里只回到首页并提示
        return redirect(url_for("views.index", tip="desktop"))

    ticket = auth.sign_ticket(user, skill_id)
    sep = "&" if "?" in skill["url"] else "?"
    return redirect(f"{skill['url']}{sep}ticket={ticket}")


# ---------------------------------------------------------------- 统计


@views.route("/stats")
@auth.login_required
def stats():
    path = current_app.config["USAGE_DB"]
    skills = launcher.load_skills(current_app.config["SKILLS_FILE"])["skills"]
    return render_template(
        "stats.html",
        stats=usage.summarize(path),
        humanize=usage.humanize,
        names={s["id"]: s["name"] for s in skills},
    )


# ---------------------------------------------------------------- 探活


@views.route("/healthz")
def healthz():
    """探活：每个系统一个状态。失败不影响首页渲染，只在页面上标出来。"""
    if not current_app.config["HEALTH_ENABLED"]:
        return jsonify({"ok": True, "detail": "disabled"}), 200

    import urllib.error
    import urllib.request

    data = launcher.load_skills(current_app.config["SKILLS_FILE"])
    results = []
    for s in data["skills"]:
        if s["type"] != "web":
            results.append({"id": s["id"], "up": None, "ms": None})
            continue
        started = time.time()
        try:
            req = urllib.request.Request(s["url"], method="GET")
            with urllib.request.urlopen(req, timeout=current_app.config["HEALTH_TIMEOUT"]) as resp:
                up = 200 <= resp.status < 500
        except Exception:
            up = False
        results.append({"id": s["id"], "up": up, "ms": int((time.time() - started) * 1000)})

    ok = all(r["up"] in (True, None) for r in results)
    return jsonify({"ok": ok, "skills": results}), (200 if ok else 503)


# ---------------------------------------------------------------- 下游演示


@views.route("/demo/downstream")
def downstream():
    """模拟一个下游系统：只认票据，不认平台会话。"""
    ticket = request.args.get("ticket", "")
    data = auth.verify_ticket(ticket)
    if not data:
        return render_template("downstream.html", ok=False, username=None, skill=None,
                               reason="票据无效或已过期（默认有效期 120 秒）")
    return render_template("downstream.html", ok=True, username=data["u"], skill=data["s"], reason="")
