# API 接口文档

> 后端 FastAPI，默认地址 `http://localhost:8000`，所有路径以 `/api` 为前缀。
> Swagger 自动文档：`http://localhost:8000/docs`。本文件为**人工维护的权威文档**，接口有新增/修改必须先改这里再写代码（AGENTS.md 第 1 节）。

---

## 0. 通用约定

### 0.1 统一响应结构

```json
{ "code": 0, "message": "ok", "data": {} }
```

| 字段 | 说明 |
|---|---|
| code | `0` 成功；非 0 失败，见下方错误码表 |
| message | 提示文案，可直接展示给用户 |
| data | 业务数据，失败时为 `null` |

### 0.2 错误码

| code | HTTP | 含义 |
|---|---|---|
| 0 | 200 | 成功 |
| 1001 | 401 | 未登录 / token 失效 |
| 1002 | 403 | 无权限（角色不足） |
| 1003 | 404 | 资源不存在 |
| 2001 | 400 | 参数校验失败（message 说明具体字段） |
| 2002 | 400 | 手机号不存在于系统 |
| 2003 | 400 | 该手机号已绑定其他微信 |
| 2004 | 400 | 该微信已绑定其他账号 |
| 2005 | 400 | 已过预约截止时间（取消预约同样受此限制） |
| 2006 | 400 | 评分 ≤2 星必须填写原因 |
| 2007 | 400 | 已评价过该餐次 |
| 2008 | 400 | 只有女性员工可请假 |
| 2009 | 400 | 本月已请假，不可重复 |
| 2010 | 400 | 该任务未发布给你的部门 |
| 5000 | 500 | 服务器内部错误 |

### 0.3 认证

- 登录成功后返回 `token`（JWT，有效期 7 天）。
- 需登录的接口在请求头携带：`Authorization: Bearer <token>`。
- token 失效返回 `code=1001`，小程序端跳转登录页。
- 修改密码、管理员重置密码、停用账号或解绑微信后，用户 `token_version` 递增，所有旧 token 立即失效。

### 0.4 权限标记

| 标记 | 含义 |
|---|---|
| 公开 | 无需登录 |
| 登录 | 任意已登录用户（含 admin / staff / chef） |
| 员工 | 仅 `staff` |
| 厨师+ | `chef` 或 `admin` |
| 管理员 | 仅 `admin` |

### 0.5 通用字段

| 字段 | 格式 | 示例 |
|---|---|---|
| 日期 | `YYYY-MM-DD` | `2026-12-01` |
| 时间 | `YYYY-MM-DD HH:mm:ss` | `2026-11-30 20:00:00` |
| 月份 | `YYYY-MM` | `2026-11` |

### 0.6 分页约定

列表接口统一返回 { "total": N, "list": [...] }；查询参数为 page（从 1 开始）与 pageSize（默认 20，最大 100）。
少量固定集合（如设置项、任务列表）直接返回数组。

---

## 1. 认证 `/api/auth`

### 1.1 微信登录并绑定手机号

`POST /api/auth/wx-login`　公开

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| code | string | 是 | `wx.login` 获取的 code |
| phone | string | 是 | 后台预先创建的手机号 |

逻辑：code 换 openid → 查 `users.phone`：
- 存在且 `openid` 为空 → 写入 openid，绑定成功。
- 存在且 `openid` 等于当前 openid → 直接登录。
- 存在但 `openid` 是其他微信 → `2003`。
- 不存在 → `2002`。
- 当前 openid 已绑定其他账号 → `2004`。

绑定规则：一个微信只能绑定一个账号，一个账号也只能绑定一个微信。管理员通过 `DELETE /api/users/{id}/openid` 解绑后，双方都可以重新绑定。

> 开发模拟：小程序开发版会发送 `mockwx:<设备标识>`，同一开发者工具始终映射为同一个模拟微信；普通接口测试 code 仍按手机号生成独立 openid。

响应 `data`：

```json
{ "token": "xxx", "user": { "id": 1, "name": "张三", "phone": "13800000000", "role": "staff", "gender": null, "avatarUrl": "", "departments": [] }, "isFirstLogin": true }
```

### 1.2 后台账号密码登录

`POST /api/auth/admin-login`　公开

| 参数 | 类型 | 必填 |
|---|---|---|
| account | string | 是（手机号） |
| password | string | 是 |

仅 `admin` / `chef` 可登录，`staff` 返回 `1002`。响应同 1.1。

### 1.3 获取当前用户

`GET /api/auth/me`　登录

响应 `data`：同 1.1 的 `user` 对象（不含 `isFirstLogin`；小程序根据 `gender === null` 判断是否继续资料绑定）。

### 1.4 修改密码（后台账号）

`PUT /api/auth/password`　厨师+

| 参数 | 类型 | 必填 |
|---|---|---|
| oldPassword | string | 是 |
| newPassword | string | 是（≥6 位） |

---

## 2. 文件上传 `/api/uploads`

### 2.1 上传图片

`POST /api/uploads`　登录　`multipart/form-data`

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| file | file | 是 | 图片，≤5MB，jpg/png/webp |

响应 `data`：`{ "url": "http://localhost:8000/uploads/xxxx.jpg" }`

上传成功后服务端记录文件归属。运动打卡、季度任务打卡、证书提交的 `imageUrls` 必须来自当前用户通过本接口上传的文件，任意外部 URL 或他人图片返回 `2001`。

头像建议使用 `PUT /api/users/me/avatar` 单独更新，不再通过资料接口隐式推断或修改性别。

---

## 3. 用户 `/api/users`

### 3.1 我的口味偏好

`GET /api/users/me/taste`　登录

响应：`{ "preference": ["辣", "清淡"], "taboo": ["香菜"] }`

### 3.2 保存口味偏好

`PUT /api/users/me/taste`　登录

| 参数 | 类型 | 必填 |
|---|---|---|
| preference | string[] | 否 |
| taboo | string[] | 否 |

### 3.3 绑定个人信息（首次登录）

`PUT /api/users/me/profile`　登录

用于首次登录时一次提交性别和可选头像。后续单独修改头像请使用 3.3.1，避免头像操作影响性别。

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| gender | string | 是 | `male` / `female` |
| avatarUrl | string | 否 | |

### 3.3.1 单独更新头像

`PUT /api/users/me/avatar`　登录　`{ "avatarUrl": "http://.../uploads/xxx.png" }`

只更新头像，不修改性别。小程序“我的”页修改头像必须调用本接口。

### 3.4 用户列表（后台）

`GET /api/users`　管理员

| 参数 | 类型 | 说明 |
|---|---|---|
| keyword | string | 姓名/手机号模糊 |
| departmentId | int | 按部门筛选 |
| role | string | 按角色筛选 |
| gender | string | 按性别筛选：`male` / `female` |
| isActive | bool | 按账号状态筛选：`true` 启用 / `false` 停用 |
| page / pageSize | int | 默认 1 / 20 |

响应：`{ "total": 120, "list": [User] }`，User 结构：

```json
{
  "id": 3,
  "name": "张三",
  "phone": "13800000003",
  "role": "staff",
  "gender": "male",
  "avatarUrl": "http://localhost:8000/uploads/xxx.png",
  "isActive": true,
  "openidBound": true,
  "departments": [{ "id": 1, "name": "研发部" }],
  "createdAt": "2026-11-01 09:30:00",
  "updatedAt": "2026-12-02 10:00:00"
}
```

### 3.5 新增用户（后台预先创建员工）

`POST /api/users`　管理员

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| name | string | 是 | |
| phone | string | 是 | 唯一 |
| role | string | 否 | 默认 `staff` |
| gender | string | 否 | `male` / `female`，可留空 |
| avatarUrl | string | 否 | 头像地址，可通过 2.1 上传接口获取 |
| password | string | 否 | admin/chef 必填 |
| departmentIds | int[] | 否 | |

### 3.6 修改用户 / 分配部门

`PUT /api/users/{id}`　管理员　参数同 3.5；`password` 不在此接口修改，请使用 3.7。`gender` 与 `avatarUrl` 支持单独或同时更新；未传时保持原值，`avatarUrl` 传空字符串可清空头像。

### 3.7 重置密码

`PUT /api/users/{id}/password`　管理员　`{ "password": "123456" }`

### 3.8 停用 / 启用

`PUT /api/users/{id}/status`　管理员　`{ "isActive": false }`

### 3.9 解绑微信

`DELETE /api/users/{id}/openid`　管理员　用于员工换微信后重新绑定。

---

## 4. 部门 `/api/departments`

| 接口 | 方法 | 权限 | 说明 |
|---|---|---|---|
| `/api/departments` | GET | 登录 | 全部部门（下拉用） |
| `/api/departments` | POST | 管理员 | 新增 `{ "name": "研发部" }` |
| `/api/departments/{id}` | PUT | 管理员 | 修改 |
| `/api/departments/{id}` | DELETE | 管理员 | 删除（有成员时返回 2001） |

---

## 5. 食堂 `/api`

### 5.1 菜品库

| 接口 | 方法 | 权限 | 说明 |
|---|---|---|---|
| `/api/dishes` | GET | 登录 | 列表，`keyword` 可选 |
| `/api/dishes` | POST | 厨师+ | `{ "name", "category", "imageUrl" }` |
| `/api/dishes/{id}` | PUT | 厨师+ | 修改 |
| `/api/dishes/{id}` | DELETE | 厨师+ | 删除 |

### 5.2 按周查询菜单

`GET /api/menus/weekly?startDate=2026-12-01`　登录（传该周任意一天，后端归一到周一）

响应 `data`：

```json
{
  "startDate": "2026-11-30",
  "days": [
    {
      "date": "2026-11-30",
      "weekday": 1,
      "meals": {
        "breakfast": { "menuId": 10, "dishes": [{ "id": 1, "name": "包子" }], "reserved": true, "deadline": "2026-11-29 20:00:00", "deadlinePassed": true },
        "lunch": { "menuId": 11, "dishes": [], "reserved": false, "deadline": "2026-11-29 20:00:00", "deadlinePassed": true },
        "dinner": null
      }
    }
  ]
}
```

说明：`days` 固定 5 项（周一到周五）；`dinner: null` 表示该餐无菜单；`deadline` = 就餐日前一天 + 设置的截止时间。

### 5.3 次日菜单（首页）

`GET /api/menus/next-day`　登录

逻辑：今天周一到周四 → 明天；今天周五/六/日 → 下周一。

响应 `data`：`{ "date": "2026-12-01", "weekday": 2, "meals": { "breakfast": {...}, "lunch": {...}, "dinner": {...} } }`，meals 结构同 5.2。

### 5.4 设置某日某餐菜单

`PUT /api/menus/daily`　厨师+

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| date | string | 是 | 必须周一到周五 |
| mealType | string | 是 | `breakfast` / `lunch` / `dinner` |
| dishIds | int[] | 是 | 菜品 ID 列表，空数组表示清空 |

逻辑：不存在则创建 `meal_menus`，存在则整体替换 `menu_items`。空数组表示清空；若该餐次仍有有效预约，为防止“员工看不到餐次但统计仍计入备餐”，接口返回 `2001` 并提示预约人数。

### 5.5 导出菜单 Excel 模板

`GET /api/menus/export?startDate=2026-12-01`　厨师+

响应：二进制 xlsx 文件流，`Content-Disposition: attachment`。

模板格式对齐旧版：

- 列：`日期 | 星期 | 餐次 | 菜品名称 | 菜品类型`
- 仅周一至周五；早餐 5 行、午餐 6 行、晚餐 5 行
- 已有菜单会预填，菜多时自动增加行
- 日期 / 星期 / 餐次纵向合并，另附「填写说明」工作表

### 5.6 导入菜单 Excel

`POST /api/menus/import?startDate=2026-12-01`　厨师+　`multipart/form-data`　`file=xlsx`

逻辑：按模板解析，兼容日期/餐次纵向合并（只有首行有值时向下沿用），也兼容手动插入的菜品行。菜品不存在则自动创建到 `dishes`，类型写入菜品分类。文件中出现的“日期 + 餐次”整体替换该餐；文件中未出现的餐次保持原样；周末行跳过。若导入为空餐次且已有有效预约，整次导入返回 `2001`。响应：`{ "created": 3, "updated": 12, "skipped": 0 }`。

### 5.7 预约 / 取消预约

`POST /api/reservations`　员工

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| menuId | int | 是 | 餐次菜单 ID |
| action | string | 是 | `book` / `cancel` |

已过截止时间 → `2005`。

### 5.8 批量预约

`POST /api/reservations/batch`　员工　`{ "menuIds": [10, 11, 15] }`

逐个校验截止时间，返回 `{ "success": [10, 11], "failed": [{ "menuId": 15, "code": 2005 }] }`。

### 5.9 我的预约记录

`GET /api/reservations/mine?page=1&pageSize=20`　员工

响应：`{ "total": 12, "list": [{ "id", "date", "mealType", "dishes": ["红烧肉"], "status", "createdAt" }] }`

### 5.10 每日就餐统计

`GET /api/reservations/stats?startDate=2026-12-01`　厨师+

响应：`[{ "date": "2026-11-30", "breakfast": 23, "lunch": 98, "dinner": 41 }]`

### 5.11 提交意见反馈（匿名）

`POST /api/feedback`　员工　`{ "content": "希望多点辣菜" }`

数据库记录 `user_id`，但所有后台查询接口**不返回**该字段。

### 5.12 我的反馈记录

`GET /api/feedback/mine`　员工　`[{ "id", "content", "status", "createdAt" }]`

### 5.13 反馈列表（后台，匿名）

`GET /api/feedback?page=1&pageSize=20`　厨师+

| 参数 | 类型 | 说明 |
|---|---|---|
| status | string | 可选：`pending` / `read` / `resolved` |
| keyword | string | 可选：按反馈内容模糊搜索 |
| page / pageSize | int | 默认 1 / 20 |

响应：`{ "total": N, "list": [{ "id", "content", "status", "createdAt" }] }`，**不含 user_id / 姓名 / 手机号**。

### 5.14 更新反馈状态

`PUT /api/feedback/{id}`　厨师+　`{ "status": "read" }`

### 5.15 提交餐次评价

`POST /api/ratings`　员工

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| menuId | int | 是 | |
| rating | number | 是 | **0.5–5，支持半星**（必须是 0.5 的整数倍） |
| reason | string | rating ≤2 时必填 | 否则 `2006` |

重复评价 → `2007`。只能评价今天及之前、且已过供应时间（`meal_time_*`）的餐次。

### 5.16 可评价餐次列表

`GET /api/ratings/available`　员工

响应：最近 7 天内已过就餐时间且未评价的餐次 `[{ "menuId", "date", "mealType" }]`。

### 5.16.1 评价总览（按天）

`GET /api/ratings/overview?days=7`　员工

响应 `data`：按日期倒序，仅包含有菜单的日期（周末无菜单则不返回）。

```json
[
  {
    "date": "2026-12-01",
    "weekday": 2,
    "meals": {
      "breakfast": { "menuId": 10, "dishes": ["鲜肉包", "豆浆"], "finished": true, "rated": true, "rating": 4.5, "reason": null },
      "lunch": { "menuId": 11, "dishes": ["红烧肉"], "finished": false, "rated": false, "rating": null, "reason": null },
      "dinner": null
    }
  }
]
```

`finished` 由系统设置 `meal_time_*` 与当前时间比较得出，前端据此置灰未结束的餐次。

评价**不要求预约记录或签到**。员工可能忘记预约但实际就餐，因此系统只校验餐次已经结束，避免把“未预约”直接视为“未就餐”。

### 5.16.2 评价统计（后台）

`GET /api/ratings/stats?startDate=2026-12-01`　厨师+

按周返回每个餐次的菜品、评价数量、平均分、低分数量及低分原因，不返回员工身份：

```json
[
  {
    "menuId": 10,
    "date": "2026-12-01",
    "mealType": "lunch",
    "dishes": ["红烧肉", "清炒时蔬"],
    "ratingCount": 12,
    "averageRating": 4.25,
    "lowScoreCount": 2,
    "reasons": [{ "rating": 1.5, "reason": "口味偏咸" }]
  }
]
```

### 5.17 提交某一周的菜品投票

`POST /api/votes`　员工　`{ "startDate": "2026-12-02", "dishIds": [3, 7, 9] }`

- **投票按周**：`startDate` 可传该周任意一天，后端归一到周一；提交会覆盖该用户本周全部投票。
- 一道菜一周一票：数组内重复菜品自动去重；同一道菜即使出现在一周的不同餐次，也只计一票。
- 可跨天多选本周菜品；只能选择本周已经结束餐次中的菜品，否则返回 `2001`。
- 当前界面只提供本周投票，不提供历史周修改入口。

### 5.17.1 本周投票面板

`GET /api/votes/board?startDate=2026-12-01`　员工

返回本周周一至周五，每天按餐次分组，含菜品与「是否已就餐」，`votedDishIds` 为整周已投菜品：

```json
[
  {
    "date": "2026-12-01",
    "weekday": 2,
    "votedDishIds": [3, 7],
    "meals": {
      "breakfast": { "finished": true, "dishes": [{ "id": 1, "name": "鲜肉包", "category": "主食", "imageUrl": null }] },
      "lunch": { "finished": false, "dishes": [{ "id": 6, "name": "红烧肉", "category": "荤菜", "imageUrl": null }] },
      "dinner": null
    }
  }
]
```

`finished` 由系统设置 `meal_time_*` 与当前时间比较得出。

### 5.18 我的投票记录（按周）

`GET /api/votes/mine?startDate=2026-12-01`　员工（不传返回全部）

响应 `data`：

```json
[
  { "weekStart": "2026-12-01", "dishIds": [3, 7], "dishes": ["红烧肉", "米饭"] },
  { "weekStart": "2026-11-24", "dishIds": [9], "dishes": ["宫保鸡丁"] }
]
```

### 5.19 投票统计

`GET /api/votes/stats?startDate=2026-12-01`　厨师+　`[{ "dishId", "dishName", "count" }]`

### 5.20 提交心愿菜单

`POST /api/wishes`　员工　`{ "dishName": "酸菜鱼", "reason": "想吃" }`

### 5.21 我的心愿

`GET /api/wishes/mine`　员工

状态：`pending`（待查看）/ `read`（已查看）/ `adopted`（已采纳）/ `rejected`（未采纳）

### 5.22 心愿列表（后台）

`GET /api/wishes?page=1&pageSize=20`　厨师+

| 参数 | 类型 | 说明 |
|---|---|---|
| status | string | 可选：`pending` / `read` / `adopted` / `rejected` |
| keyword | string | 可选：按菜名、理由或员工姓名模糊搜索 |
| page / pageSize | int | 默认 1 / 20 |

响应：`{ "total", "list": [{ "id", "dishName", "reason", "status", "createdAt", "userName" }] }`

### 5.23 更新心愿状态

`PUT /api/wishes/{id}`　厨师+　`{ "status": "read" }`（管理员查看后标记已查看）

---

## 6. 打卡 `/api`

### 6.0 运动项目（后台维护）

| 接口 | 方法 | 权限 | 说明 |
|---|---|---|---|
| `/api/sport-types` | GET | 登录 | 启用中的项目列表 `[{ "id", "name", "sortOrder" }]` |
| `/api/sport-types` | POST | 管理员 | 新增 `{ "name": "拳击", "sortOrder": 99 }` |
| `/api/sport-types/{id}` | PUT | 管理员 | 修改名称/排序 |
| `/api/sport-types/{id}` | DELETE | 管理员 | 删除（软删除） |

打卡时 `sportType` 必须是列表中启用中的名称，否则返回 `2001`。

### 6.1 运动任务（后台每周发布，按部门）

| 接口 | 方法 | 权限 | 说明 |
|---|---|---|---|
| `/api/exercise-tasks` | GET | 登录 | 员工只看到发布给本部门的任务；厨师+/管理员看到全部，`startDate` 可选（该周任意一天） |
| `/api/exercise-tasks` | POST | 管理员 | `{ "title", "startDate", "endDate", "targetValue", "departmentIds": [1, 3] }` |
| `/api/exercise-tasks/{id}` | PUT | 管理员 | 修改 |
| `/api/exercise-tasks/{id}` | DELETE | 管理员 | 删除 |

`departmentIds` 为空数组表示发布给全部部门。部门 ID 必须存在，否则返回 `2001`；`endDate` 不能早于 `startDate`。

任务列表按当前用户返回 `submittedCount`（总提交）、`pendingCount`、`approvedCount`、`rejectedCount`。小程序进度必须以 `approvedCount` 为完成数，并单独展示待审/驳回，不得用最近记录自行推算。

### 6.2 提交运动打卡

`POST /api/exercise-checkins`　员工

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| exerciseTaskId | int | 否 | 可空，自由打卡 |
| sportType | string | 是 | 必须来自 `GET /api/sport-types` 的启用项目 |
| checkinDate | string | 是 | `YYYY-MM-DD` |
| startHour | int | 是 | 开始小时，0–23 |
| endHour | int | 是 | 结束小时，1–24，必须大于 `startHour` |
| calories | int | 否 | 卡路里 |
| distanceKm | number | 否 | 公里，后端 ×10 存整数 |
| imageUrls | string[] | 是 | 打卡图片 URL 数组，1–9 张 |

`startHour` / `endHour` 为整数小时，表示运动时段（如 18 点至 20 点）。

服务端规则：

- `calories` 与 `distanceKm` 至少一项大于 0；
- 不能提交未来日期；
- 绑定任务时，任务必须启用、对当前用户部门可见，且 `checkinDate` 在任务开始/结束日期内；
- `imageUrls` 必须为当前用户通过 `/api/uploads` 上传的文件，1–9 张且不能重复。

响应 `data`：`{ "id": 5, "status": "pending" }`

### 6.3 我的运动打卡记录

`GET /api/exercise-checkins/mine?page=1&pageSize=20`　员工

响应：`{ "total": 25, "list": [{ "id", "sportType", "checkinDate", "startHour", "endHour", "calories", "distanceKm", "imageUrls", "status", "rejectReason", "createdAt" }] }`

### 6.4 运动打卡审核列表

`GET /api/exercise-checkins?status=pending&page=1&pageSize=20`　管理员

响应列表项包含 `userName`，便于管理员确认打卡提交人；同时包含任务标题、图片、状态和驳回原因。

### 6.5 审核运动打卡

`PUT /api/exercise-checkins/{id}/review`　管理员

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| status | string | 是 | `approved` / `rejected` |
| rejectReason | string | 驳回时必填 | 为 `rejected` 时必须非空，否则返回 `2001` |

审核记录同时保存审核人 `reviewed_by` 与审核时间 `reviewed_at`；只允许审核 `pending` 记录，已审核记录再次提交返回 `2001`，避免最后提交覆盖历史审核。

### 6.6 提交请假（女生每月一周）

`POST /api/leave`　员工（女性）

| 参数 | 类型 | 必填 |
|---|---|---|
| startDate | string | 是，不能晚于今天 |
| endDate | string | 是，与开始日期最多相差 6 天 |

- 非女性 → `2008`。
- **归属月份按请假开始日期所在周的周一计算**。例如 `2026-01-31` 和 `2026-02-01` 都属于 `2026-01-26` 这一周，计入 2026 年 1 月。
- 该周所属月份已有请假记录 → `2009`，不区分待审、通过或驳回。
- 数据库唯一约束 `(user_id, month)` 防止并发重复提交。

### 6.7 我的请假记录

`GET /api/leave/mine`　员工

### 6.8 请假列表（后台）

`GET /api/leave?status=pending`　管理员

### 6.9 审核请假

`PUT /api/leave/{id}/review`　管理员　参数同 6.5。

请假记录保存并返回 `rejectReason`，员工可在运动打卡页查看本月请假状态及驳回原因。

### 6.10 季度任务（后台每月发布，按部门）

| 接口 | 方法 | 权限 | 说明 |
|---|---|---|---|
| `/api/quarterly-tasks` | GET | 登录 | 员工只看到本部门的任务，`month` 可选 |
| `/api/quarterly-tasks` | POST | 管理员 | `{ "title", "taskType": "location"/"sport"/"art", "month", "description", "targetValue", "startDate", "endDate", "departmentIds": [] }` |
| `/api/quarterly-tasks/{id}` | PUT | 管理员 | 修改 |
| `/api/quarterly-tasks/{id}` | DELETE | 管理员 | 删除 |

`month` 必须是真实月份（拒绝 `2026-99`），`endDate` 不能早于 `startDate`，无效部门 ID 返回 `2001`。

### 6.11 提交季度任务打卡

`POST /api/task-checkins`　员工

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| quarterlyTaskId | int | 是 | 任务未发布给本部门 → `2010` |
| imageUrls | string[] | 是 | 本用户上传的打卡图片，1–9 张、非空且不重复 |
| remark | string | 否 | 备注 |

任务必须启用，且当前日期在任务起止日期内，否则返回 `2001`。

### 6.12 我的任务打卡记录

`GET /api/task-checkins/mine`　员工

### 6.13 任务打卡审核列表

`GET /api/task-checkins?status=pending`　管理员

### 6.14 审核任务打卡

`PUT /api/task-checkins/{id}/review`　管理员　参数同 6.5。

### 6.15 提交证书

`POST /api/certificates`　员工

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| certificateName | string | 是 | |
| imageUrls | string[] | 是 | 本用户上传的证书图片，1–9 张、非空且不重复 |
| issuedDate | string | 否 | |
| issuer | string | 否 | |

### 6.16 我的证书

`GET /api/certificates/mine`　员工

### 6.17 证书审核列表

`GET /api/certificates?status=pending`　管理员

### 6.18 审核证书

`PUT /api/certificates/{id}/review`　管理员　参数同 6.5。

---

## 7. 系统设置 `/api/settings`

### 7.1 读取设置

`GET /api/settings`　登录

员工返回 `reservation_deadline_time`、`meal_time_breakfast`、`meal_time_lunch`、`meal_time_dinner`；管理员/厨师返回全部。

```json
[
  {"key": "reservation_deadline_time", "value": "20:00"},
  {"key": "meal_time_breakfast", "value": "07:00-09:00"},
  {"key": "meal_time_lunch", "value": "11:30-13:30"},
  {"key": "meal_time_dinner", "value": "17:30-19:30"}
]
```

### 7.2 更新设置

`PUT /api/settings`　管理员　`[{"key": "reservation_deadline_time", "value": "19:30"}]`

未在白名单内的键、非法时间或非法布尔值返回 `2001`。正式环境必须配置明确的 CORS 域名、关闭演示数据并启用真实微信登录。

---

## 8. 系统 `/api`

### 8.1 健康检查

`GET /api/health`　公开

响应 `data`：`{ "status": "up" }`

---

## 9. 变更记录

| 日期 | 内容 |
|---|---|
| 2026-11-30 | 首版：全部接口契约（设计阶段，尚未实现） |
| 2026-11-30 | 已实现：认证（微信/后台登录、me、改密）、上传、用户（口味/资料）、部门查询、菜品查询、菜单（周/次日/设置）、预约（单条/批量/我的）、系统设置读写；新增 `/api/health` |
| 2026-11-30 | 已实现：意见反馈（提交/我的/后台列表/状态）、餐次评价（可评价列表/提交）、菜品投票（提交/我的/统计）、心愿菜单（提交/我的） |
| 2026-12-01 | 评价支持半星（0.5–5，库中按 1–10 存储）；新增 `GET /api/ratings/overview`；新增可配置就餐时间 `meal_time_*`；心愿菜单新增后台列表与状态更新（`pending`→`read`） |
| 2026-12-01 | 投票改为**按天**：`dish_votes` 新增 `vote_date`，`POST /api/votes` 入参改为 `{date, dishIds}`，按天覆盖；`GET /api/votes/mine` 返回按天分组 |
| 2026-12-01 | 投票新增 `GET /api/votes/board`（按餐次返回是否已就餐）；未就餐餐次的菜品不可投票（`2001`） |
| 2026-12-01 | 已实现打卡模块：运动任务与打卡（含部门范围、审核）、请假、季度任务与打卡、证书；新增 13 个接口，测试增至 34 项 |
| 2026-12-01 | 运动打卡时间段改为整数小时区间：`timeSlot` 替换为 `startHour` / `endHour`（结束须晚于开始） |
| 2026-12-01 | 新增运动项目表与接口 `GET/POST/PUT/DELETE /api/sport-types`（后台维护，打卡时校验） |
| 2026-12-01 | 打卡与证书图片改为多图：`imageUrl` → `imageUrls`（1–9 张），数据库新增 `image_urls` 并回填旧数据 |
| 2026-12-01 | 阶段 6 完成：用户/部门/菜品增删改查、菜单 Excel 导入导出、每周就餐统计；统一分页返回结构；新增请求与业务日志（logs/app.log，5MB 轮转） |
| 2026-12-01 | 安全修复：系统设置增加键白名单与格式校验（非法时间不再可能导致全站 500）；上传增加文件头魔数校验；前端上传 401 跳登录 |
| 2026-12-01 | 预约截止后**禁止取消**（避免影响备餐）；微信登录健壮性加固：code 短期幂等缓存（防双击/重试重复消耗）、绑定并发由唯一约束兜底、微信错误码映射为可读提示、code/账号参数加长度上限 |
| 2026-12-01 | 阶段 6.5 完善：员工接口收紧为 staff；请假按周一周口径且每月唯一；审核原因必填并记录审核人/时间；运动与季度任务校验有效期、部门、运动量；图片校验上传归属；预约原子 upsert 与评价并发冲突处理；新增评价统计；投票改为按周、一道菜一周一票；修改密码/重置/停用/解绑后旧 token 失效 |
| 2026-12-02 | 微信登录开发模拟改为固定 `mockwx:` 标识，验证「一微信一账号、一账号一微信」；员工列表新增性别/状态筛选、头像与性别维护、创建/更新时间 |
| 2026-12-02 | 后台食堂模块完成：菜品库、按周菜单与 Excel 导入导出、就餐统计、匿名反馈、评价/投票统计、心愿菜单、食堂设置；反馈与心愿列表支持状态、关键词筛选 |
| 2026-12-02 | 按反馈调整食堂后台：取消独立菜品库，菜单内联维护菜名/分类并支持复制上周；评价按天聚合早中晚；食堂设置移入侧边栏「总体设置」并使用时间选择器 |
| 2026-12-02 | 菜单模板改为旧版格式：日期/星期/餐次/菜品名称/菜品类型，仅周一至周五，早餐 5 行、午餐 6 行、晚餐 5 行；导入兼容合并单元格 |

