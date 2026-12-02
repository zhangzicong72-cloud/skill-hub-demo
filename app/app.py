"""应用工厂。"""
from flask import Flask

from . import errors, views
from .config import Config


def create_app(config_object=Config):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_object(config_object)
    app.config["PLATFORM_NAME"] = (config_object.__dict__.get("PLATFORM_NAME") or "Skill Hub")

    app.register_blueprint(views.views)
    errors.register(app)

    @app.after_request
    def security_headers(resp):
        # 内部工具也值得有的三个头：禁嗅探、禁被 iframe 嵌套、不泄露来源路径
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    return app
