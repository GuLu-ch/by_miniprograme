# 博涯小程序

员工端食堂预约、运动打卡与个人中心系统。

## 目录

| 目录 | 说明 |
|---|---|
| `miniprogram/` | 微信小程序（原生 + TypeScript + `@vant/weapp`） |
| `backend/` | FastAPI + SQLite API 服务 |
| `admin/` | 博涯小程序管理后台（Vue3 + NaiveUI，已完成 7.1–7.7 基础框架与员工/部门管理） |
| `doc/` | 需求、数据库、API 与开发计划 |

## 快速开始

以下命令均从仓库根目录开始，后端、小程序与后台请分别使用独立终端。

```powershell
# 后端
cd backend
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

```powershell
# 小程序依赖与类型检查
cd miniprogram\miniprogram
npm.cmd install
npx.cmd --no-install tsc --noEmit -p ..\tsconfig.json
```

```powershell
# 后台管理端
cd admin
npm.cmd install
npm.cmd run dev
```

后台默认地址 <http://localhost:9527>，开发环境通过 Vite 代理连接后端 8000 端口。

使用微信开发者工具打开 `miniprogram/`，执行「工具 → 构建 npm」。开发阶段勾选「不校验合法域名」，真机联调时需把 `miniprogram/miniprogram/config/index.ts` 的接口地址改为局域网或 HTTPS 地址。

## 文档

- `doc/by小程序功能需求文档.md`：业务需求
- `doc/数据库设计.md`：表结构与枚举
- `doc/API接口文档.md`：人工维护的接口权威文档
- `doc/开发计划.md`：阶段进度与待办

## 测试

```powershell
cd backend
.venv\Scripts\python.exe -m pytest -q
```

```powershell
cd miniprogram\miniprogram
npx.cmd --no-install tsc --noEmit -p ..\tsconfig.json
```

```powershell
cd admin
npm.cmd run typecheck
npm.cmd run build
```
