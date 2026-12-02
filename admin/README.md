# 博涯小程序管理后台（Vue3 + NaiveUI）

面向管理员与厨师的管理后台，包含食堂运营、打卡审核等业务。当前已完成阶段 7.1–7.7：工程初始化、统一请求层、登录与路由守卫、响应式布局、角色菜单、员工管理和部门管理。

整体布局与视觉参考 Soybean Admin（NaiveUI 版）：白色侧边栏、56px 顶栏、面包屑、chrome 风格标签页、6px 圆角卡片与 `#646cff` 主色；桌面端支持侧边栏折叠，移动端自动切换为抽屉导航。

## 当前功能

- 登录、token 持久化、刷新校验、登录失效清理和路由守卫。
- 桌面端固定侧边栏（可折叠）；移动端抽屉导航。
- 顶栏面包屑、刷新、全屏与用户菜单；多标签页支持切换和关闭。
- 角色菜单：厨师仅显示首页和食堂管理；管理员可进入员工与部门管理。
- 员工管理：搜索、部门/角色/性别/状态筛选、分页、新增、编辑、头像上传、性别维护、部门分配、重置密码、启停账号、解绑微信。
- 员工详情抽屉：集中查看头像、性别、部门、微信绑定、加入/更新时间与账号操作。
- 部门管理：搜索、新增、重命名和删除。
- 员工列表在手机端自动切换为卡片视图。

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
├─ components/       # 通用组件（系统标识、图标、页头、NaiveUI Provider）
├─ constants/        # 常量
├─ hooks/            # 响应式断点、全屏等组合式函数
├─ layouts/          # Soybean 风格布局（侧边栏、顶栏、标签页、内容区、页脚）
├─ router/           # 路由、菜单和路由守卫
├─ service/          # axios 请求层与 API 定义
├─ store/modules/    # Pinia 模块（auth）
├─ styles/           # 全局主题变量与样式
├─ types/            # 业务类型
├─ utils/            # 本地存储等工具
└─ views/            # 页面（登录、首页、员工、部门、食堂、错误页）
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
