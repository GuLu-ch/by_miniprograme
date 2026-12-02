# 后端服务（FastAPI + SQLite）

博涯小程序（食堂 / 打卡 / 个人中心）的接口服务。

## 环境

- Python 3.11+
- 依赖见 `requirements.txt`

## 启动

```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

启动后：

- 接口文档（Swagger）：<http://localhost:8000/docs>
- 健康检查：<http://localhost:8000/api/health>
- 上传文件目录：`backend/uploads/`

## 演示账号

| 角色 | 手机号 | 密码 | 说明 |
|---|---|---|---|
| 管理员 | 13800000001 | admin123 | 后台登录 |
| 厨师 | 13800000002 | chef123 | 后台登录，仅食堂权限 |
| 员工 | 13800000003 | — | 小程序登录 |
| 员工 | 13800000004 | — | 小程序登录 |
| 员工（女） | 13800000005 | — | 可申请请假 |

开发环境首次启动会自动创建演示数据：部门、账号、菜品，以及本周和下周的完整菜单。设置 `SEED_DEMO_DATA=false` 可关闭。

正式环境必须设置 `APP_ENV=production`，并配置随机 `SECRET_KEY`、真实微信参数、`WX_MOCK=false`、`SEED_DEMO_DATA=false` 和明确的 `CORS_ORIGINS`；缺少任一项时服务会拒绝启动。

## 微信登录与安全

开发环境默认 `WX_MOCK=true`，不请求微信服务器。小程序开发版会发送固定的 `mockwx:<设备标识>`，同一台开发者工具始终映射为同一个模拟微信，便于验证一对一绑定；清空开发者工具 Storage 可模拟另一个微信。普通测试 code 仍按手机号生成独立 openid，方便多账号联调。
生产环境在 `.env` 中配置 `WX_APPID`、`WX_SECRET` 并设置 `WX_MOCK=false`。

- 一个微信只能绑定一个账号，一个账号也只能绑定一个微信；冲突时分别返回 `2004` / `2003`，管理员解绑后可换绑。
- 修改密码、重置密码、停用账号或解绑微信后，旧 JWT 立即失效。
- 业务图片只能引用当前用户通过 `/api/uploads` 上传的文件。
- 正式环境禁止默认密钥、模拟登录、演示数据和通配 CORS。

## 目录结构

```
app/
├─ api/        # 路由（认证、用户、部门、菜品、菜单、预约、设置、上传）
├─ core/       # 配置、数据库、安全、依赖、异常、响应、日志
├─ models/     # SQLAlchemy 模型
├─ schemas/    # Pydantic 请求/响应模型
├─ services/   # 业务逻辑
├─ utils/      # 时间、微信、图片等工具
├─ main.py     # 应用入口
└─ seed.py     # 演示数据
```

## 日志

- 控制台 + 文件双输出：`backend/logs/app.log`
- 按 5MB 轮转，保留 5 份（`app.log.1` … `app.log.5`）
- 每个请求记录：方法、路径、状态码、耗时、用户 id、query（token / 手机号等敏感信息自动脱敏）
- 业务关键动作记录：登录、预约/取消、打卡提交、审核、菜单导入导出、用户/部门/菜品/运动项目的增删改
- 异常：业务异常与参数校验记 WARNING，未捕获异常记 ERROR + 堆栈

排查问题时按关键词搜索日志：

```powershell
# 查看最近的错误
Select-String -Path logs\app.log -Pattern 'ERROR|未处理异常' | Select-Object -Last 20

# 查看某个用户的请求
Select-String -Path logs\app.log -Pattern 'user=3 ' | Select-Object -Last 50
```

## 主要接口

| 模块 | 说明 |
|---|---|
| `GET /api/users` | 用户列表（keyword / departmentId / role / 分页） |
| `POST /api/users` | 新增员工（姓名 + 手机号，管理员/厨师需密码） |
| `PUT /api/users/{id}` | 修改用户与部门 |
| `PUT /api/users/{id}/password` | 重置后台密码 |
| `PUT /api/users/{id}/status` | 启用 / 停用 |
| `DELETE /api/users/{id}/openid` | 解绑微信 |
| `/api/departments` | 部门增删改查 |
| `/api/dishes` | 菜品增删改查 |
| `GET /api/menus/export?startDate=` | 导出周菜单 Excel |
| `POST /api/menus/import?startDate=` | 导入周菜单 Excel |
| `GET /api/reservations/stats?startDate=` | 每周每日就餐统计 |

