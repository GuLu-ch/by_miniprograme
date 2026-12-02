"""
test_admin.py —— 后台管理接口测试
覆盖：用户 CRUD、部门 CRUD、菜品 CRUD、菜单 Excel 导入导出、就餐统计。
"""

from datetime import date, timedelta
from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from app.main import app
from app.utils.date_utils import today_cn

ADMIN_PHONE = '13800000001'
STAFF_PHONE = '13800000003'

TODAY = today_cn()
MONDAY = TODAY - timedelta(days=TODAY.weekday())
NEXT_MONDAY = MONDAY + timedelta(days=7)
NEW_PHONE = '13900000001'
NEW_CHEF_PHONE = '13900000002'


def _client() -> TestClient:
    return TestClient(app)


def _admin(client: TestClient) -> dict[str, str]:
    body = client.post('/api/auth/admin-login', json={'account': ADMIN_PHONE, 'password': 'admin123'}).json()
    assert body['code'] == 0, body
    return {'Authorization': f"Bearer {body['data']['token']}"}


def _staff(client: TestClient, phone: str = STAFF_PHONE) -> dict[str, str]:
    body = client.post('/api/auth/wx-login', json={'code': f'code-{phone}', 'phone': phone}).json()
    assert body['code'] == 0, body
    return {'Authorization': f"Bearer {body['data']['token']}"}


# ===== 用户管理 =====

def test_user_create_list_update_and_status() -> None:
    with _client() as client:
        admin = _admin(client)
        departments = client.get('/api/departments', headers=admin).json()['data']
        dept_id = departments[0]['id']

        # 新增
        created = client.post(
            '/api/users',
            json={'name': '测试员工', 'phone': NEW_PHONE, 'role': 'staff', 'departmentIds': [dept_id]},
            headers=admin,
        ).json()
        assert created['code'] == 0, created

        # 重复手机号
        duplicated = client.post(
            '/api/users',
            json={'name': '重复', 'phone': NEW_PHONE, 'role': 'staff'},
            headers=admin,
        ).json()
        assert duplicated['code'] == 2001

        # 列表搜索
        listing = client.get('/api/users', params={'keyword': NEW_PHONE}, headers=admin).json()
        assert listing['code'] == 0
        assert listing['data']['total'] >= 1
        target = next(item for item in listing['data']['list'] if item['phone'] == NEW_PHONE)
        assert target['departments'][0]['id'] == dept_id

        # 修改
        updated = client.put(
            f"/api/users/{target['id']}",
            json={'name': '测试员工改', 'phone': NEW_PHONE, 'role': 'staff', 'departmentIds': [dept_id]},
            headers=admin,
        ).json()
        assert updated['code'] == 0

        # 停用后无法登录
        assert client.put(f"/api/users/{target['id']}/status", json={'isActive': False}, headers=admin).json()['code'] == 0
        denied = client.post('/api/auth/wx-login', json={'code': 'x', 'phone': NEW_PHONE}).json()
        assert denied['code'] == 1002

        # 恢复
        assert client.put(f"/api/users/{target['id']}/status", json={'isActive': True}, headers=admin).json()['code'] == 0


def test_user_gender_avatar_and_filters() -> None:
    """后台可维护员工性别/头像，并按性别与启用状态筛选。"""
    with _client() as client:
        admin = _admin(client)
        phone = '13900000003'
        avatar = 'http://localhost:8000/uploads/test-avatar.png'

        created = client.post(
            '/api/users',
            json={
                'name': '资料员工',
                'phone': phone,
                'role': 'staff',
                'gender': 'female',
                'avatarUrl': avatar,
            },
            headers=admin,
        ).json()
        assert created['code'] == 0, created

        listing = client.get(
            '/api/users',
            params={'keyword': phone, 'gender': 'female', 'isActive': 'true'},
            headers=admin,
        ).json()
        assert listing['code'] == 0
        assert listing['data']['total'] == 1
        target = listing['data']['list'][0]
        assert target['gender'] == 'female'
        assert target['avatarUrl'] == avatar
        assert target['createdAt']
        assert target['updatedAt']

        disabled = client.get(
            '/api/users',
            params={'keyword': phone, 'isActive': 'false'},
            headers=admin,
        ).json()
        assert disabled['data']['total'] == 0

        # 未传 gender/avatarUrl 时保持原值
        preserved = client.put(
            f"/api/users/{target['id']}",
            json={
                'name': '资料员工改名',
                'phone': phone,
                'role': 'staff',
                'departmentIds': [],
            },
            headers=admin,
        ).json()
        assert preserved['code'] == 0

        preserved_item = client.get('/api/users', params={'keyword': phone}, headers=admin).json()['data']['list'][0]
        assert preserved_item['gender'] == 'female'
        assert preserved_item['avatarUrl'] == avatar

        # 修改性别并清空头像
        updated = client.put(
            f"/api/users/{target['id']}",
            json={
                'name': '资料员工改',
                'phone': phone,
                'role': 'staff',
                'gender': 'male',
                'avatarUrl': '',
                'departmentIds': [],
            },
            headers=admin,
        ).json()
        assert updated['code'] == 0

        changed = client.get('/api/users', params={'keyword': phone}, headers=admin).json()['data']['list'][0]
        assert changed['gender'] == 'male'
        assert changed['avatarUrl'] == ''

        # 非法性别由 Pydantic 拦截
        invalid = client.post(
            '/api/users',
            json={'name': '非法性别', 'phone': '13900000004', 'role': 'staff', 'gender': 'other'},
            headers=admin,
        )
        assert invalid.status_code == 400


def test_chef_password_reset() -> None:
    with _client() as client:
        admin = _admin(client)

        created = client.post(
            '/api/users',
            json={'name': '测试厨师', 'phone': NEW_CHEF_PHONE, 'role': 'chef', 'password': 'chef666'},
            headers=admin,
        ).json()
        assert created['code'] == 0, created

        # 后台登录成功
        login = client.post('/api/auth/admin-login', json={'account': NEW_CHEF_PHONE, 'password': 'chef666'}).json()
        assert login['code'] == 0

        # 重置密码
        user_id = created['data']['id']
        assert client.put(f'/api/users/{user_id}/password', json={'password': 'newpass123'}, headers=admin).json()['code'] == 0

        old = client.post('/api/auth/admin-login', json={'account': NEW_CHEF_PHONE, 'password': 'chef666'}).json()
        assert old['code'] == 2001
        new = client.post('/api/auth/admin-login', json={'account': NEW_CHEF_PHONE, 'password': 'newpass123'}).json()
        assert new['code'] == 0


def test_unbind_openid() -> None:
    with _client() as client:
        admin = _admin(client)
        staff = _staff(client)

        me = client.get('/api/auth/me', headers=staff).json()['data']
        assert client.delete(f"/api/users/{me['id']}/openid", headers=admin).json()['code'] == 0

        # 解绑后可以重新绑定
        again = _staff(client)
        assert client.get('/api/auth/me', headers=again).json()['code'] == 0


def test_canteen_feedback_and_wish_filters() -> None:
    """后台反馈/心愿支持状态与关键词筛选。"""
    with _client() as client:
        admin = _admin(client)
        staff = _staff(client)

        feedback_text = '筛选测试反馈-少放盐'
        assert client.post('/api/feedback', json={'content': feedback_text}, headers=staff).json()['code'] == 0
        pending = client.get(
            '/api/feedback',
            params={'status': 'pending', 'keyword': '筛选测试'},
            headers=admin,
        ).json()
        assert pending['code'] == 0
        assert pending['data']['total'] == 1
        feedback_id = pending['data']['list'][0]['id']
        assert 'user_id' not in pending['data']['list'][0]
        assert client.put(f'/api/feedback/{feedback_id}', json={'status': 'resolved'}, headers=admin).json()['code'] == 0
        resolved = client.get('/api/feedback', params={'status': 'resolved'}, headers=admin).json()
        assert any(item['id'] == feedback_id for item in resolved['data']['list'])

        wish_name = '筛选测试心愿菜'
        assert client.post('/api/wishes', json={'dishName': wish_name, 'reason': '想吃'}, headers=staff).json()['code'] == 0
        wishes = client.get(
            '/api/wishes',
            params={'status': 'pending', 'keyword': '筛选测试'},
            headers=admin,
        ).json()
        assert wishes['code'] == 0
        assert wishes['data']['total'] == 1
        wish_id = wishes['data']['list'][0]['id']
        assert wishes['data']['list'][0]['userName'] == '张三'
        assert client.put(f'/api/wishes/{wish_id}', json={'status': 'adopted'}, headers=admin).json()['code'] == 0
        adopted = client.get('/api/wishes', params={'status': 'adopted'}, headers=admin).json()
        assert any(item['id'] == wish_id for item in adopted['data']['list'])


def test_wechat_binding_is_one_to_one() -> None:
    """一个微信只能绑定一个账号，一个账号也只能绑定一个微信。"""
    with _client() as client:
        first = client.post(
            '/api/auth/wx-login',
            json={'code': 'mockwx:wechat-a', 'phone': STAFF_PHONE},
        ).json()
        assert first['code'] == 0, first

        # 同一微信绑定第二个账号：拒绝
        second = client.post(
            '/api/auth/wx-login',
            json={'code': 'mockwx:wechat-a', 'phone': '13800000004'},
        ).json()
        assert second['code'] == 2004, second
        assert '其他账号' in second['message']

        # 同一账号换另一个微信：拒绝
        third = client.post(
            '/api/auth/wx-login',
            json={'code': 'mockwx:wechat-b', 'phone': STAFF_PHONE},
        ).json()
        assert third['code'] == 2003, third

        # 管理员解绑后，账号与微信都可以重新绑定
        admin = _admin(client)
        me = client.get('/api/auth/me', headers={'Authorization': f"Bearer {first['data']['token']}"}).json()['data']
        assert client.delete(f"/api/users/{me['id']}/openid", headers=admin).json()['code'] == 0

        rebind = client.post(
            '/api/auth/wx-login',
            json={'code': 'mockwx:wechat-b', 'phone': STAFF_PHONE},
        ).json()
        assert rebind['code'] == 0, rebind

        old_wechat = client.post(
            '/api/auth/wx-login',
            json={'code': 'mockwx:wechat-a', 'phone': '13800000004'},
        ).json()
        assert old_wechat['code'] == 0, old_wechat


# ===== 部门管理 =====

def test_department_crud_and_delete_guard() -> None:
    with _client() as client:
        admin = _admin(client)

        created = client.post('/api/departments', json={'name': '测试部'}, headers=admin).json()
        assert created['code'] == 0, created
        dept_id = created['data']['id']

        # 重名
        assert client.post('/api/departments', json={'name': '测试部'}, headers=admin).json()['code'] == 2001

        assert client.put(f'/api/departments/{dept_id}', json={'name': '测试部改'}, headers=admin).json()['code'] == 0
        assert client.delete(f'/api/departments/{dept_id}', headers=admin).json()['code'] == 0

        # 有成员的部门不可删除
        departments = client.get('/api/departments', headers=admin).json()['data']
        used_id = departments[0]['id']
        blocked = client.delete(f'/api/departments/{used_id}', headers=admin).json()
        assert blocked['code'] == 2001


# ===== 菜品管理 =====

def test_dish_crud_and_guard() -> None:
    with _client() as client:
        admin = _admin(client)

        created = client.post('/api/dishes', json={'name': '测试菜', 'category': '荤菜'}, headers=admin).json()
        assert created['code'] == 0, created
        dish_id = created['data']['id']

        assert client.post('/api/dishes', json={'name': '测试菜'}, headers=admin).json()['code'] == 2001
        assert client.put(f'/api/dishes/{dish_id}', json={'name': '测试菜改', 'category': '素菜'}, headers=admin).json()['code'] == 0
        assert client.delete(f'/api/dishes/{dish_id}', headers=admin).json()['code'] == 0

        # 已被菜单引用的菜品不可删除
        dishes = client.get('/api/dishes', headers=admin).json()['data']
        used = next(item for item in dishes if item['name'] == '红烧肉')
        blocked = client.delete(f"/api/dishes/{used['id']}", headers=admin).json()
        assert blocked['code'] == 2001


# ===== 菜单 Excel =====

def test_menu_export_and_import() -> None:
    with _client() as client:
        admin = _admin(client)

        exported = client.get('/api/menus/export', params={'startDate': NEXT_MONDAY.isoformat()}, headers=admin)
        assert exported.status_code == 200
        assert len(exported.content) > 1000
        assert 'spreadsheetml' in exported.headers['content-type']

        workbook = load_workbook(BytesIO(exported.content))
        assert '菜单' in workbook.sheetnames
        assert '填写说明' in workbook.sheetnames
        sheet = workbook['菜单']
        assert [sheet.cell(1, column).value for column in range(1, 6)] == [
            '日期',
            '星期',
            '餐次',
            '菜品名称',
            '菜品类型',
        ]
        # 早餐 5 行、午餐 6 行、晚餐 5 行 × 5 天
        assert sheet.max_row == 1 + 5 * (5 + 6 + 5)
        weekdays = {
            sheet.cell(row, 2).value
            for row in range(2, sheet.max_row + 1)
            if sheet.cell(row, 2).value
        }
        assert weekdays <= {'周一', '周二', '周三', '周四', '周五'}

        # 导出的模板可直接重新导入
        imported = client.post(
            '/api/menus/import',
            params={'startDate': NEXT_MONDAY.isoformat()},
            files={
                'file': (
                    'menu.xlsx',
                    exported.content,
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                )
            },
            headers=admin,
        ).json()
        assert imported['code'] == 0, imported
        assert imported['data']['updated'] >= 1

        # 合并单元格的旧版模板：日期/餐次只在首行有值，导入时向下沿用
        custom = Workbook()
        custom_sheet = custom.active
        custom_sheet.title = '菜单'
        custom_sheet.append(['日期', '星期', '餐次', '菜品名称', '菜品类型'])
        custom_sheet.append([NEXT_MONDAY.isoformat(), '周一', '午餐', '导入测试菜', '荤菜'])
        custom_sheet.append([None, None, None, '导入测试菜2', '素菜'])
        custom_sheet.merge_cells('A2:A3')
        custom_sheet.merge_cells('B2:B3')
        custom_sheet.merge_cells('C2:C3')
        buffer = BytesIO()
        custom.save(buffer)

        replaced = client.post(
            '/api/menus/import',
            params={'startDate': NEXT_MONDAY.isoformat()},
            files={
                'file': (
                    'menu.xlsx',
                    buffer.getvalue(),
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                )
            },
            headers=admin,
        ).json()
        assert replaced['code'] == 0, replaced
        assert replaced['data']['updated'] == 1
        assert replaced['data']['skipped'] == 0

        weekly = client.get(
            '/api/menus/weekly',
            params={'startDate': NEXT_MONDAY.isoformat()},
            headers=admin,
        ).json()['data']
        day = next(item for item in weekly['days'] if item['date'] == NEXT_MONDAY.isoformat())
        assert [dish['name'] for dish in day['meals']['lunch']['dishes']] == [
            '导入测试菜',
            '导入测试菜2',
        ]

        dishes = client.get('/api/dishes', headers=admin).json()['data']
        imported_dish = next(item for item in dishes if item['name'] == '导入测试菜2')
        assert imported_dish['category'] == '素菜'

        # 导入非 Excel 内容应失败
        bad = client.post(
            '/api/menus/import',
            params={'startDate': NEXT_MONDAY.isoformat()},
            files={'file': ('x.xlsx', b'not-an-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            headers=admin,
        ).json()
        assert bad['code'] == 2001


# ===== 就餐统计 =====

def test_reservation_week_stats() -> None:
    with _client() as client:
        staff = _staff(client)
        admin = _admin(client)

        weekly = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=staff).json()
        menu_id = weekly['data']['days'][2]['meals']['lunch']['menuId']
        assert client.post('/api/reservations', json={'menuId': menu_id, 'action': 'book'}, headers=staff).json()['code'] == 0

        stats = client.get('/api/reservations/stats', params={'startDate': NEXT_MONDAY.isoformat()}, headers=admin).json()
        assert stats['code'] == 0
        assert len(stats['data']) == 5
        third_day = stats['data'][2]
        assert third_day['date'] == (NEXT_MONDAY + timedelta(days=2)).isoformat()
        assert third_day['lunch'] >= 1
