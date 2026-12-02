"""分级错误页：说清「发生了什么 / 你能做什么 / 技术信息」。

内部工具最常见的投诉是「点了没反应」。所以错误页不是一句 500，
而是三行可操作的话，并把技术细节折叠起来给排障的人看。
"""
from flask import render_template, request

COPY = {
    400: ("请求格式不对", "可能是页面停留太久，表单已失效。返回上一页重新提交即可。"),
    401: ("需要先登录", "登录状态已过期。重新登录后会回到刚才那一页。"),
    403: ("这个系统你还没有权限", "权限由部门管理员分配。请联系管理员开通，或先用其他系统。"),
    404: ("这一页不存在", "链接可能过期或被改过。回首页重新进入。"),
    429: ("操作太频繁", "稍等十几秒再试，连续点击不会更快。"),
    500: ("服务出错了", "本次操作没有完成，数据没有被改动。可以稍后重试，或把下方技术信息发给维护者。"),
    503: ("服务暂时不可用", "依赖的服务没有响应。稍后重试；如果持续，请联系维护者。"),
}


def register(app):
    def render(code):
        title, hint = COPY.get(code, ("出错了", "请稍后重试。"))
        return (
            render_template(
                "error.html",
                code=code,
                title=title,
                hint=hint,
                path=request.path,
                method=request.method,
            ),
            code,
        )

    for code in (400, 401, 403, 404, 429, 500, 503):
        app.register_error_handler(code, lambda _e, c=code: render(c))
