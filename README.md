# Skill Hub Demo

一个**清单驱动的内部工具门户**最小实现：一个入口、一套登录、一套按账号的使用统计。

> ⚠️ 这是一个**脱敏复刻 demo**，用于展示架构与工程做法。它不包含任何真实企业内部代码、
> 账号、密钥、客户数据或业务规则；页面里的系统与数据全部是示例。真实项目请勿照搬本仓库的鉴权强度。

<p align="center">
  <img src="docs/screenshots/02-home.png" width="860" alt="工作台首页">
</p>

## 它解决什么问题

部门里零散的小工具通常各自为政：不同地址、不同账号、出了问题没人知道谁在用。这个 demo 把
它们收敛成一个入口，用**配置文件**而不是代码来扩展：

| 痛点 | 本仓库的做法 |
|---|---|
| 每加一个工具就要改首页代码 | `skills.example.json` 一项 = 一张卡片 + 一条路由 |
| 每个系统一套账号，员工反复登录 | 平台签一张 120 秒 HMAC 票据，下游校验后免二次登录 |
| 谁在用、用了多久说不清 | SQLite 记录 events/sessions，按账号与系统聚合 |
| 出错只看到 500 | 分级错误页：发生了什么 / 你能做什么 / 技术信息折叠 |
| 某个工具挂了没人发现 | `/healthz` 逐个探活，返回结构化状态 |

## 功能亮点

**1. 清单即配置**（`app/launcher.py`）
读取 JSON 生成卡片与路由；缺字段、id 重复、web 型没写 `url`，都会抛出**带可读原因**的
`SkillError`，而不是让页面 500。

**2. 单点登录票据**（`app/auth.py`）
`sign_ticket()` 生成 `base64(payload).base64(HMAC-SHA256)`，payload 里带 `exp` 与用途 `s`；
下游 `verify_ticket()` 校验签名、过期与用途三项。票据只活 120 秒，一次性使用。

**3. 使用统计**（`app/usage.py`）
两张表：`events` 记原始请求，`sessions` 滚动累计时长。同一账号同一系统在 30 分钟内视为
一次会话，超过 30 分钟的挂机不累加。**统计写入失败不影响主流程**（异常吞掉）。

**4. 分级错误页**（`app/errors.py`）
400/401/403/404/429/500/503 各有自己的标题与「下一步做什么」，技术细节折叠在 `<details>` 里。

**5. 探活**（`GET /healthz`）
逐个下游发 1.5 秒超时的请求，返回 `{ok, skills:[{id, up, ms}]}`；任一系统不可用时返回 503。

## 快速开始

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # 可选：改密钥与演示账号
cp skills.example.json skills.json   # 需要时自定义清单

python -m app.wsgi               # 打开 http://127.0.0.1:8000
```

演示账号：`demo` / `demo1234`（可用 `APP_DEMO_USER`、`APP_DEMO_PASSWORD` 覆盖）。

想看统计页有内容：

```bash
python scripts/seed_demo.py      # 写入 14 天示例会话（可重复执行，会先清空）
```

跑测试：

```bash
pytest -q                        # 28 passed
```

## 目录结构

```
skill-hub-demo/
├─ app/
│  ├─ app.py          应用工厂、安全响应头
│  ├─ config.py       全部配置来自环境变量
│  ├─ launcher.py     清单加载、校验、分组（清单即配置）
│  ├─ auth.py         PBKDF2 密码、会话、单点登录票据
│  ├─ usage.py        SQLite 统计：events / sessions
│  ├─ errors.py       分级错误页
│  ├─ views.py        路由
│  └─ wsgi.py         开发入口
├─ templates/         base / index / login / stats / error / downstream
├─ static/style.css   单文件样式，无构建步骤
├─ tests/             28 个用例：清单边界、票据、统计、路由
├─ scripts/
│  ├─ seed_demo.py    生成示例会话
│  └─ shoot.py        用 playwright 重新生成截图
├─ docs/
│  ├─ architecture.md 数据流与关键取舍
│  └─ screenshots/    截图与说明
├─ skills.example.json
├─ .env.example
└─ requirements.txt
```

## 截图

| 登录 | 工作台 |
|---|---|
| ![登录](docs/screenshots/01-login.png) | ![工作台](docs/screenshots/02-home.png) |

| 使用统计 | 错误页 |
|---|---|
| ![统计](docs/screenshots/03-stats.png) | ![错误](docs/screenshots/04-error.png) |

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 工作台（需登录） |
| GET/POST | `/login` | 登录，`?next=` 回跳 |
| GET | `/logout` | 清会话 |
| GET | `/enter/<skill_id>` | 签发票据并跳转下游 |
| GET | `/stats` | 按系统聚合的使用统计 |
| GET | `/healthz` | 探活，JSON |
| GET | `/demo/downstream?ticket=...` | 下游校验演示页 |

## 脱敏说明

本仓库由真实内部项目**重写**而来，只保留架构与工程做法，以下内容已全部移除：

- 真实企业名、内部域名与 IP、端口与反代路径
- 账号、口令哈希、会话密钥、单点登录共享密钥（改为 `APP_*` 环境变量，未设置时随机生成）
- 客户与员工姓名、工号、业务数据、考核成绩等任何个人或业务记录
- 真实业务规则（名额校验、时段约束、审批流等），替换为通用示例描述
- 内部系统的真实名称与版本号，改为「文档中心 / 表单问卷 / 数据核对 / 批量重命名」等中性示例

保留了可公开讨论的部分：清单驱动、票据式单点登录、按账号统计、错误页文案、探活与测试策略。

## 已知限制

- 演示账号为明文环境变量比对，真实系统应改为用户表 + 加盐哈希 + 统一身份认证（OIDC/企微扫码等）。
- 票据为无状态 HMAC，无法主动吊销；真实系统需配合短 TTL + 使用后记录（或引入 jti 去重）。
- 统计表未做归档与分区，长期运行需要定期聚合。
- 未包含 CSRF 防护与限流，公网部署前必须补上。

## License

MIT
