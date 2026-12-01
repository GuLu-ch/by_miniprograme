# AGENTS.md — 全局开发规范

> 本文件是整个仓库的唯一规范来源。任何 AI 代理、新成员在动手前必须先完整阅读本文件。
> 需求来源：`doc/by小程序功能需求文档.md`。当规范与需求冲突时，以需求文档为准并及时修订本文件。

---

## 0. 项目概览

| 项目 | 目录 | 技术栈 | 包管理器 |
|---|---|---|---|
| 微信小程序（员工端） | `miniprogram/` | 原生小程序 + TypeScript + `@vant/weapp` | npm |
| 后台管理端（管理/厨师端） | `admin/` | Vue3 + Vite + TypeScript + NaiveUI + UnoCSS（参考 Soybean Admin，按需引入） | npm |
| 后端 API | `backend/` | Python 3.11+ + FastAPI + SQLite（SQLAlchemy 2.x） | venv + pip |
| 文档 | `doc/` | Markdown | — |

- `tmp/` 目录仅作为**参考源码**（Vant、Soybean Admin），**只读**，禁止修改；不得把整个工程复制到业务目录，只按需借鉴结构与代码风格。
- 开发优先级：**小程序前端 > 后端 > 后台管理端**。
- 选型说明：需求文档中的「Vant4」在小程序端落地为 `@vant/weapp`（Vant 官方小程序版，组件命名与设计语言与 Vant4 一致），因为 Vue 版 Vant4 无法运行于原生小程序。

---

## 1. 工作流程（强制）

1. **先读需求，再读本文件，再读 `doc/开发计划.md`、`doc/数据库设计.md`、`doc/API接口文档.md`**，然后才允许写代码。
2. **先设计后开发**：数据库设计 → API 契约 → 前端页面。任何新增/修改接口必须**先**更新 `doc/API接口文档.md`，再实现。
3. **每次只做一个 TODO 项**，完成后在 `doc/开发计划.md` 中将 `[ ]` 改为 `[x]`。
4. **完成后自检**：编译无错误、页面可在开发者工具打开、接口文档已同步。
5. **不做需求文档之外的功能**；需求不明确时先提问，不要自行猜测。

---

## 2. 编码规范

### 2.1 通用（所有端）

- **注释全部使用中文**。文件头、函数、复杂逻辑必须有中文注释。
- 缩进 2 空格；文件末尾保留一个换行；UTF-8 编码。
- 命名：
  - 文件/目录：`kebab-case`（如 `taste-preference`）。
  - 变量/函数：`camelCase`；类/类型/组件：`PascalCase`；常量：`UPPER_SNAKE_CASE`。
  - Python：函数/变量 `snake_case`，类 `PascalCase`；数据库表/字段 `snake_case`。
- 字符串统一使用单引号；禁止未使用的变量；TypeScript 开启 `strict`，禁止滥用 `any`。
- 时间以 `YYYY-MM-DD HH:mm:ss` 传输，日期为 `YYYY-MM-DD`，时区固定 `Asia/Shanghai`；后端统一由 `schemas/common.py` 格式化。
- 数量/分数等用整数存储，禁止浮点。

### 2.2 小程序（`miniprogram/`）

- 页面统一使用 `Page()` 构造器；只有自定义组件才使用 `Component()`。
- 组件库 `@vant/weapp`：安装后在微信开发者工具执行「工具 → 构建 npm」，`usingComponents` 路径统一写 `@vant/weapp/<name>/index`。
- WXML 事件绑定统一 `bind:tap` / `bind:change`；复杂表达式在 `.ts` 中预计算，不要写进模板。
- `wx:if` 与 `wx:for` 不放在同一节点；`setData` 单次数据不超过 100KB。
- 页面 `json` 的 `usingComponents` 按字母序排列。
- 提示统一走 `utils/toast.ts`；请求统一走 `utils/request.ts`，页面中禁止直接调用 `wx.request`。
- **页面文件结构**：每个页面一个目录（`pages/canteen/menu/`），包含 `.ts`、`.wxml`、`.wxss`、`.json` 四个文件；`data` 中的键与 WXML 绑定一致，一级一级用 `setData` 的路径写法（`'menu.dinner'`）。
- 样式：全局变量在 `app.wxss` 中用 CSS 变量定义（`--color-primary` 等），页面样式只引用变量，不写死颜色。

### 2.2.1 公共组件与通用样式

项目内已抽取的公共组件（在 `app.json` 全局注册，页面直接使用）：

| 组件 | 位置 | 用途 |
|---|---|---|
| `image-uploader` | `components/image-uploader` | 多图上传（1–9 张），对外 `value: string[]` + `bind:change`（detail：`{ urls, uploading }`） |
| `status-tag` | `components/status-tag` | 业务状态标签，`mode` 取 `review / feedback / wish / reservation / leave`，`status` 传原始状态值 |
| `form-row` | `components/form-row` | 表单行（左标签 + 右内容/箭头），支持插槽放 `van-stepper`、`van-field` 等 |

通用样式类（定义在 `app.wxss`，页面直接引用，不要重复实现）：

- `.dish` 菜品/标签胶囊；`.form-hint` 表单提示；`.required` 必填标记
- `.rec-page` / `.rec-summary` / `.rec-card` / `.rec-date` / `.rec-tag` / `.rec-load-tip`：所有「记录列表」页面统一使用
- `.by-page` / `.by-card` / `.by-title` / `.by-footer`：通用页面与卡片

规则：**同类 UI 出现两次以上时抽组件或提全局样式**，禁止在页面里复制粘贴状态映射、上传逻辑、卡片样式。

### 2.2.2 入场动画规范

微信页面切换（tab / 返回）不会重建节点，CSS 动画只播放一次。项目采用「动画开关」方案：

1. 页面根节点加 `class="... {{animOn ? 'anim-on' : ''}}"`
2. `data` 中声明 `animOn: false`
3. `onShow` 中调用 `restartAnim(this)`（`utils/animate.ts`）
4. 需要动画的元素加 `.reveal`（上浮淡入）/ `.reveal-pop`（缩放淡入）/ `.reveal-fade`（纯淡入）/ `.by-animate-in`
5. 列表错峰用内联 `style="animation-delay: {{index * 50}}ms"`

`.anim-on` 存在时动画才生效，`restartAnim` 先关闭再打开即可重播，**不需要重建节点**。

### 2.3 后端（`backend/`）

- 目录结构固定：
  ```
  backend/
  ├─ app/
  │  ├─ main.py            # FastAPI 入口，挂载路由
  │  ├─ core/              # 配置、安全、依赖
  │  ├─ models/            # SQLAlchemy 模型
  │  ├─ schemas/           # Pydantic 请求/响应模型
  │  ├─ api/               # 路由（按模块分文件：canteen.py、checkin.py…）
  │  ├─ services/          # 业务逻辑
  │  └─ utils/             # 工具函数
  ├─ tests/                # pytest 单元测试
  ├─ requirements.txt
  └─ README.md
  ```
- 路由函数**只做参数校验和调用 service**，业务逻辑全部写在 `services/`。
- 统一响应结构：`{ "code": 0, "message": "ok", "data": ... }`；错误 `code != 0` 并附带 `message`。
- 所有接口使用 Pydantic 模型做请求/响应校验；所有时间字段为 `datetime`/`date` 类型。
- 认证：JWT（`PyJWT`），在 `core/security.py` 中实现，依赖注入 `get_current_user`。
- 鉴权：角色 `admin` / `chef` / `staff`，用 `require_roles(...)` 依赖统一判断。
- 文件上传保存到 `backend/uploads/`，返回可访问 URL；文件名用 UUID 防冲突。
- 数据库迁移：**开发阶段使用 `Base.metadata.create_all` 自动建表**（`app/core/database.py` 的 `init_db`）；schema 稳定、准备上线前再引入 Alembic，届时每次模型变更必须生成迁移脚本。

**日志（强制）**

- 禁止使用 `print`，统一 `logger = logging.getLogger(__name__)`。
- 日志配置在 `app/core/logging.py`：控制台 + `backend/logs/app.log`（5MB 轮转，保留 5 份）。
- `main.py` 已内置请求日志中间件，记录：方法、路径、状态码、耗时、用户 id、query。
- 正式环境启动必须通过 `Settings.validate_production()`：禁止默认密钥、微信模拟、演示数据和 `CORS_ORIGINS=*`。
- 关键业务动作必须打日志（INFO）：登录成功、预约/取消、打卡提交、审核结果、菜单批量导入导出、后台增删改。
- 业务异常（`ApiException`）与参数校验失败由全局处理器记为 WARNING；未捕获异常记 ERROR + 堆栈。
- 日志内容不记录密码、token、完整手机号等敏感信息。

### 2.4 后台管理端（`admin/`）

- 参考 Soybean Admin 的 `layouts`、`router/guard`、`service/request`、`store` 结构，**按需引入**，不复制 `theme-drawer`、`global-search`、i18n 等非必要模块。
- 遵守 Soybean Admin 的两项技能规范（若 `~/.agents/skills/` 中存在则必须阅读）：
  - `typescript-functional-style`：所有 `.ts/.vue` 中的脚本代码。
  - `vue-sfc-structure`：所有 `.vue` 文件的块顺序（`<script setup>` → `<template>` → `<style>`）。
- Vue 文件使用 `<script setup lang="ts">`，组件名 `PascalCase`，页面放 `src/views/<module>/`。
- **必须兼容手机端自适应**：布局用响应式（NaiveUI 的 `useBreakpoint` / CSS 媒体查询），表格在窄屏下切换为卡片列表，侧边栏在移动端为抽屉。
- 请求层统一 `src/service/request`，接口定义放 `src/service/api/<module>.ts`。

---

## 3. Git 提交规范

- Conventional Commits：`<type>(<scope>): <subject>`，type 与 scope 必填。
- 允许的 type：`feat` `fix` `docs` `style` `refactor` `perf` `test` `build` `ci` `chore` `revert`。
- scope 取值：`miniprogram` `admin` `backend` `doc` `deps` `other`。
- subject 用中文或英文均可，**不超过 72 字符**；正文解释「为什么」。
- 示例：`feat(miniprogram): 完成食堂首页明日菜单展示`。

---

## 4. 环境与命令

- **包管理器统一使用 npm**。本机 PowerShell 执行策略禁止 `npm.ps1`，命令行中一律使用 `npm.cmd`。
- 小程序：开发者工具打开 `miniprogram/` 目录（`miniprogramRoot` 为 `miniprogram/miniprogram/`）。
  - **`package.json` 与 `node_modules` 必须位于 `miniprogram/miniprogram/` 内**（开发者工具要求），安装依赖命令：`cd miniprogram/miniprogram; npm.cmd install <pkg>`。
  - 每次新增 npm 依赖后需重新「工具 → 构建 npm」，产物在 `miniprogram/miniprogram/miniprogram_npm/`。
  - 类型检查：`cd miniprogram/miniprogram; npx.cmd --no-install tsc --noEmit -p ../tsconfig.json`。
- 后端：
  ```powershell
  cd backend
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r requirements.txt
  uvicorn app.main:app --reload --port 8000
  ```
- 后台管理端：`cd admin; npm.cmd install; npm.cmd run dev`。

---

## 5. 文档维护（强制）

| 文件 | 内容 | 更新时机 |
|---|---|---|
| `doc/by小程序功能需求文档.md` | 需求（用户维护） | 用户修改后同步本文件与计划 |
| `doc/开发计划.md` | 全部 TODO 与开发步骤 | 每完成一项立即勾选 |
| `doc/数据库设计.md` | 表结构、字段、关系 | 模型变更时同步 |
| `doc/API接口文档.md` | 全部接口详细说明 | **每次接口新增/修改必须同步** |
| `AGENTS.md` | 本文件，全局规范 | 规范变更时 |

- API 文档中每个接口必须包含：方法、路径、权限、请求参数、响应示例、错误码。
- Swagger 文档由 FastAPI 自动生成（`/docs`），但 `doc/API接口文档.md` 作为人工维护的权威文档，不得省略。
