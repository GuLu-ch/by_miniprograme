"""
test_regressions.py —— 阶段 1–6 审阅问题回归测试
覆盖权限、任务有效期、请假月份、审核原因、图片归属、每周投票、菜单清空等边界。
"""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app
from app.utils.date_utils import today_cn

STAFF_PHONE = '13800000003'
STAFF2_PHONE = '13800000004'
FEMALE_PHONE = '13800000005'
ADMIN_PHONE = '13800000001'
CHEF_PHONE = '13800000002'

TODAY = today_cn()
MONDAY = TODAY - timedelta(days=TODAY.weekday())
NEXT_MONDAY = MONDAY + timedelta(days=7)
PNG = b'\x89PNG\r\n\x1a\n' + b'test-image'


def _client() -> TestClient:
    return TestClient(app)


def _login(client: TestClient, phone: str = STAFF_PHONE) -> dict[str, str]:
    body = client.post('/api/auth/wx-login', json={'code': f'reg-{phone}', 'phone': phone}).json()
    assert body['code'] == 0, body
    return {'Authorization': f"Bearer {body['data']['token']}"}


def _admin(client: TestClient, phone: str = ADMIN_PHONE, password: str = 'admin123') -> dict[str, str]:
    body = client.post('/api/auth/admin-login', json={'account': phone, 'password': password}).json()
    assert body['code'] == 0, body
    return {'Authorization': f"Bearer {body['data']['token']}"}


def _image(client: TestClient, headers: dict[str, str], name: str = 'test.png') -> str:
    body = client.post(
        '/api/uploads',
        files={'file': (name, PNG, 'image/png')},
        headers=headers,
    ).json()
    assert body['code'] == 0, body
    return body['data']['url']


def _create_past_menu(client: TestClient, admin: dict[str, str], day: date, dish_ids: list[int]) -> int:
    client.put(
        '/api/menus/daily',
        json={'date': day.isoformat(), 'mealType': 'lunch', 'dishIds': dish_ids},
        headers=admin,
    )
    weekly = client.get(
        '/api/menus/weekly',
        params={'startDate': (day - timedelta(days=day.weekday())).isoformat()},
        headers=admin,
    ).json()
    offset = day.weekday()
    return weekly['data']['days'][offset]['meals']['lunch']['menuId']


def test_employee_endpoints_reject_admin_and_chef() -> None:
    """员工提交类接口必须只允许 staff，避免污染员工业务数据。"""
    with _client() as client:
        admin = _admin(client)
        chef = _admin(client, CHEF_PHONE, 'chef123')
        staff = _login(client)
        image = _image(client, staff)
        payload = {'certificateName': '越权测试', 'imageUrls': [image]}

        assert client.post('/api/certificates', json=payload, headers=admin).json()['code'] == 1002
        assert client.post('/api/certificates', json=payload, headers=chef).json()['code'] == 1002
        assert client.post('/api/certificates', json=payload, headers=staff).json()['code'] == 0


def test_task_department_and_date_validation() -> None:
    """无效部门返回 2001，结束日期早于开始日期由 Schema 拒绝。"""
    with _client() as client:
        admin = _admin(client)
        invalid_department = client.post(
            '/api/exercise-tasks',
            json={
                'title': '无效部门任务',
                'startDate': MONDAY.isoformat(),
                'endDate': (MONDAY + timedelta(days=4)).isoformat(),
                'departmentIds': [999999],
            },
            headers=admin,
        )
        assert invalid_department.json()['code'] == 2001

        invalid_range = client.post(
            '/api/exercise-tasks',
            json={
                'title': '错误日期任务',
                'startDate': MONDAY.isoformat(),
                'endDate': (MONDAY - timedelta(days=1)).isoformat(),
            },
            headers=admin,
        )
        assert invalid_range.json()['code'] == 2001


def test_checkin_requires_metric_and_task_period_and_owned_image() -> None:
    """运动打卡必须填写运动量、日期在任务周期内，图片必须属于当前用户。"""
    with _client() as client:
        staff = _login(client)
        other_staff = _login(client, STAFF2_PHONE)
        image = _image(client, staff)
        other_image = _image(client, other_staff, 'other.png')
        tasks = client.get('/api/exercise-tasks', headers=staff).json()['data']
        task = next(item for item in tasks if item['title'] == '每周运动打卡')

        no_metric = client.post(
            '/api/exercise-checkins',
            json={
                'exerciseTaskId': task['id'],
                'sportType': '跑步',
                'checkinDate': TODAY.isoformat(),
                'startHour': 18,
                'endHour': 19,
                'imageUrls': [image],
            },
            headers=staff,
        ).json()
        assert no_metric['code'] == 2001

        outside_period = client.post(
            '/api/exercise-checkins',
            json={
                'exerciseTaskId': task['id'],
                'sportType': '跑步',
                'checkinDate': (MONDAY - timedelta(days=7)).isoformat(),
                'startHour': 18,
                'endHour': 19,
                'calories': 100,
                'imageUrls': [image],
            },
            headers=staff,
        ).json()
        assert outside_period['code'] == 2001

        not_owned = client.post(
            '/api/exercise-checkins',
            json={
                'exerciseTaskId': task['id'],
                'sportType': '跑步',
                'checkinDate': TODAY.isoformat(),
                'startHour': 18,
                'endHour': 19,
                'calories': 100,
                'imageUrls': [other_image],
            },
            headers=staff,
        ).json()
        assert not_owned['code'] == 2001

        external = client.post(
            '/api/exercise-checkins',
            json={
                'exerciseTaskId': task['id'],
                'sportType': '跑步',
                'checkinDate': TODAY.isoformat(),
                'startHour': 18,
                'endHour': 19,
                'calories': 100,
                'imageUrls': ['https://example.com/a.jpg'],
            },
            headers=staff,
        ).json()
        assert external['code'] == 2001


def test_disabled_task_cannot_be_checked_in() -> None:
    with _client() as client:
        admin = _admin(client)
        staff = _login(client)
        image = _image(client, staff)
        created = client.post(
            '/api/exercise-tasks',
            json={
                'title': '即将停用的任务',
                'startDate': MONDAY.isoformat(),
                'endDate': (MONDAY + timedelta(days=4)).isoformat(),
                'targetValue': 1,
            },
            headers=admin,
        ).json()
        assert created['code'] == 0
        task = next(
            item
            for item in client.get('/api/exercise-tasks', headers=staff).json()['data']
            if item['title'] == '即将停用的任务'
        )
        assert client.delete(f'/api/exercise-tasks/{task["id"]}', headers=admin).json()['code'] == 0

        body = client.post(
            '/api/exercise-checkins',
            json={
                'exerciseTaskId': task['id'],
                'sportType': '跑步',
                'checkinDate': TODAY.isoformat(),
                'startHour': 8,
                'endHour': 9,
                'calories': 100,
                'imageUrls': [image],
            },
            headers=staff,
        ).json()
        assert body['code'] == 2001


def test_review_requires_reason_and_list_contains_user_name() -> None:
    with _client() as client:
        admin = _admin(client)
        staff = _login(client)
        image = _image(client, staff)
        task = next(
            item
            for item in client.get('/api/exercise-tasks', headers=staff).json()['data']
            if item['title'] == '每周运动打卡'
        )
        created = client.post(
            '/api/exercise-checkins',
            json={
                'exerciseTaskId': task['id'],
                'sportType': '跑步',
                'checkinDate': TODAY.isoformat(),
                'startHour': 18,
                'endHour': 19,
                'calories': 100,
                'imageUrls': [image],
            },
            headers=staff,
        ).json()
        checkin_id = created['data']['id']

        no_reason = client.put(
            f'/api/exercise-checkins/{checkin_id}/review',
            json={'status': 'rejected'},
            headers=admin,
        ).json()
        assert no_reason['code'] == 2001

        listing = client.get('/api/exercise-checkins', headers=admin).json()['data']['list']
        target = next(item for item in listing if item['id'] == checkin_id)
        assert target['userName'] == '张三'

        rejected = client.put(
            f'/api/exercise-checkins/{checkin_id}/review',
            json={'status': 'rejected', 'rejectReason': '照片不清晰'},
            headers=admin,
        ).json()
        assert rejected['code'] == 0

        task_progress = next(
            item
            for item in client.get('/api/exercise-tasks', headers=staff).json()['data']
            if item['id'] == task['id']
        )
        assert task_progress['submittedCount'] == 1
        assert task_progress['pendingCount'] == 0
        assert task_progress['approvedCount'] == 0
        assert task_progress['rejectedCount'] == 1

        # 已审核记录不能被再次覆盖
        again = client.put(
            f'/api/exercise-checkins/{checkin_id}/review',
            json={'status': 'approved'},
            headers=admin,
        ).json()
        assert again['code'] == 2001


def test_leave_week_start_month_and_reject_reason() -> None:
    """按周周一口径，1 月底与 2 月 1 日属于同一周，只能请假一次。"""
    with _client() as client:
        female = _login(client, FEMALE_PHONE)
        admin = _admin(client)

        first = client.post(
            '/api/leave',
            json={'startDate': '2026-01-31', 'endDate': '2026-02-06'},
            headers=female,
        ).json()
        assert first['code'] == 0
        second = client.post(
            '/api/leave',
            json={'startDate': '2026-02-01', 'endDate': '2026-02-07'},
            headers=female,
        ).json()
        assert second['code'] == 2009

        leave = client.get('/api/leave/mine', headers=female).json()['data'][0]
        assert leave['month'] == '2026-01'

        no_reason = client.put(
            f"/api/leave/{leave['id']}/review",
            json={'status': 'rejected'},
            headers=admin,
        ).json()
        assert no_reason['code'] == 2001

        rejected = client.put(
            f"/api/leave/{leave['id']}/review",
            json={'status': 'rejected', 'rejectReason': '请补充说明'},
            headers=admin,
        ).json()
        assert rejected['code'] == 0
        mine = client.get('/api/leave/mine', headers=female).json()['data'][0]
        assert mine['rejectReason'] == '请补充说明'


def test_rating_without_reservation_and_stats() -> None:
    """评价不要求预约或签到；后台可查看当周评价统计。"""
    with _client() as client:
        admin = _admin(client)
        staff = _login(client)
        menu_id = _create_past_menu(client, admin, MONDAY - timedelta(days=7), [6, 7])

        rated = client.post(
            '/api/ratings',
            json={'menuId': menu_id, 'rating': 2, 'reason': '口味偏咸'},
            headers=staff,
        ).json()
        assert rated['code'] == 0

        stats = client.get(
            '/api/ratings/stats',
            params={'startDate': (MONDAY - timedelta(days=7)).isoformat()},
            headers=admin,
        ).json()
        assert stats['code'] == 0
        lunch = next(item for item in stats['data'] if item['menuId'] == menu_id)
        assert lunch['ratingCount'] == 1
        assert lunch['averageRating'] == 2
        assert lunch['reasons'][0]['reason'] == '口味偏咸'


def test_menu_with_booking_cannot_be_cleared() -> None:
    with _client() as client:
        admin = _admin(client)
        staff = _login(client)
        weekly = client.get(
            '/api/menus/weekly',
            params={'startDate': NEXT_MONDAY.isoformat()},
            headers=staff,
        ).json()['data']
        meal = weekly['days'][0]['meals']['lunch']
        assert client.post(
            '/api/reservations',
            json={'menuId': meal['menuId'], 'action': 'book'},
            headers=staff,
        ).json()['code'] == 0

        cleared = client.put(
            '/api/menus/daily',
            json={'date': NEXT_MONDAY.isoformat(), 'mealType': 'lunch', 'dishIds': []},
            headers=admin,
        ).json()
        assert cleared['code'] == 2001


def test_blank_inputs_are_rejected() -> None:
    with _client() as client:
        staff = _login(client)
        assert client.post('/api/feedback', json={'content': '   '}, headers=staff).json()['code'] == 2001
        assert client.post('/api/wishes', json={'dishName': '   '}, headers=staff).json()['code'] == 2001


def test_production_config_fails_fast() -> None:
    """正式环境禁止默认密钥、模拟微信、演示数据与通配 CORS。"""
    unsafe = Settings(
        app_env='production',
        secret_key='dev-secret-change-me',
        wx_mock=True,
        seed_demo_data=True,
        cors_origins='*',
    )
    with pytest.raises(RuntimeError):
        unsafe.validate_production()

    safe = Settings(
        app_env='production',
        secret_key='x' * 40,
        wx_mock=False,
        wx_appid='wx-test',
        wx_secret='secret',
        seed_demo_data=False,
        cors_origins='https://admin.example.com',
    )
    safe.validate_production()


def test_avatar_update_does_not_change_gender() -> None:
    """单独改头像不得推断或修改尚未绑定的性别。"""
    with _client() as client:
        admin = _admin(client)
        phone = '13900000088'
        assert client.post(
            '/api/users',
            json={'name': '待绑定员工', 'phone': phone, 'role': 'staff'},
            headers=admin,
        ).json()['code'] == 0
        employee = _login(client, phone)
        avatar = _image(client, employee, 'avatar.png')

        updated = client.put('/api/users/me/avatar', json={'avatarUrl': avatar}, headers=employee).json()
        assert updated['code'] == 0
        me = client.get('/api/auth/me', headers=employee).json()['data']
        assert me['avatarUrl'] == avatar
        assert me['gender'] is None


def test_empty_image_string_rejected() -> None:
    with _client() as client:
        staff = _login(client)
        body = client.post(
            '/api/certificates',
            json={'certificateName': '空图片', 'imageUrls': ['   ']},
            headers=staff,
        ).json()
        assert body['code'] == 2001


def test_password_change_revokes_old_token() -> None:
    with _client() as client:
        admin = _admin(client)
        changed = client.put(
            '/api/auth/password',
            json={'oldPassword': 'admin123', 'newPassword': 'newadmin123'},
            headers=admin,
        ).json()
        assert changed['code'] == 0
        assert client.get('/api/auth/me', headers=admin).status_code == 401
