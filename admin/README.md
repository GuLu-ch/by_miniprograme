# 博涯小程序管理后台（Vue3 + NaiveUI）

面向管理员与厨师的管理后台，包含食堂运营、打卡审核等业务。当前已完成阶段 7.1–7.3：工程初始化、统一请求层、登录与路由守卫。

## 环境

- Node.js >= 20.19
- npm
- 后端服务运行在 `http://localhost:8000`

## 启动

```powershell
cd admin
npm.cmd install
npm.cmd run dev
```

访问 <http://localhost:9527>。开发环境 `/api` 会代理到 `http://localhost:8000`。

演示账号见 `backend/README.md`：

| 角色 | 手机号 | 密码 |
|---|---|---|
| 管理员 | 13800000001 | admin123 |
| 厨师 | 13800000002 | chef123 |

## 命令

| 命令 | 说明 |
|---|---|
| `npm.cmd run dev` | 启动开发服务器（9527） |
| `npm.cmd run build` | 类型检查并生产构建 |
| `npm.cmd run typecheck` | Vue 与 Node 配置类型检查 |
| `npm.cmd run preview` | 预览生产构建 |

## 目录

```
src/
├─ components/       # 通用组件（品牌标识、NaiveUI Provider）
├─ constants/        # 常量
├─ router/           # 路由、路由守卫
├─ service/          # axios 请求层与 API 定义
├─ store/modules/    # Pinia 模块（auth）
├─ styles/           # 全局样式
├─ types/            # 业务类型
├─ utils/            # 本地存储等工具
└─ views/            # 页面（登录、首页、错误页）
```

## 环境变量

| 变量 | 说明 |
|---|---|
| `VITE_APP_TITLE` | 浏览器标题 |
| `VITE_API_BASE_URL` | 接口前缀，默认 `/api` |
| `VITE_API_PROXY_TARGET` | 开发代理目标，默认 `http://localhost:8000` |

生产环境默认使用同域 `/api`，建议由 Nginx 将前端静态文件与后端接口放在同一域名下。

## 登录流程

1. 页面提交手机号与密码到 `POST /api/auth/admin-login`。
2. 成功后保存 token 与用户信息到 `localStorage`。
3. 路由守卫校验登录态，并通过 `/api/auth/me` 校验 token 有效性。
4. 接口返回 `1001` 时清空登录态并跳转登录页，保留原地址作为 `redirect`。
5. 已登录访问登录页会自动回到首页。
