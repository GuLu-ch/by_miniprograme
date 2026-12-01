"""
test_checkin.py —— 打卡模块测试
覆盖：运动任务与打卡、请假、季度任务与打卡、证书、部门可见范围。
"""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.utils.date_utils import today_cn

STAFF_PHONE = '13800000003'  # 张三，研发部
STAFF2_PHONE = '13800000004'  # 李四，市场部
FEMALE_PHONE = '13800000005'  # 王五，行政部，女性
ADMIN_PHONE = '13800000001'

TODAY = today_cn()
MONDAY = TODAY - timedelta(days=TODAY.weekday())
WEEK_KEY = f'{MONDAY.isocalendar().year}-W{MONDAY.isocalendar().week:02d}'
MONTH = TODAY.strftime('%Y-%m')
PNG = b'\x89PNG\r\n\x1a\n' + b'test-image'


def _upload(client: TestClient, headers: dict[str, str], name: str = 'test.png') -> str:
    """通过真实上传接口创建图片，返回可提交的 URL。"""
    response = client.post(
        '/api/uploads',
        files={'file': (name, PNG, 'image/png')},
        headers=headers,
    ).json()
    assert response['code'] == 0, response
    return response['data']['url']


def _client() -> TestClient:
    return TestClient(app)


def _login(client: TestClient, phone: str) -> dict[str, str]:
    body = client.post('/api/auth/wx-login', json={'code': 'dev', 'phone': phone}).json()
    assert body['code'] == 0, body
    return {'Authorization': f"Bearer {body['data']['token']}"}


def _admin(client: TestClient) -> dict[str, str]:
    body = client.post('/api/auth/admin-login', json={'account': ADMIN_PHONE, 'password': 'admin123'}).json()
    assert body['code'] == 0, body
    return {'Authorization': f"Bearer {body['data']['token']}"}


# ===== 运动 =====

def test_exercise_task_visible_to_staff() -> None:
    with _client() as client:
        headers = _login(client, STAFF_PHONE)
        body = client.get('/api/exercise-tasks', headers=headers).json()
        assert body['code'] == 0
        assert any(item['title'] == '每周运动打卡' for item in body['data'])


def test_exercise_checkin_and_review() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        admin = _admin(client)
        image = _upload(client, staff)

        tasks = client.get('/api/exercise-tasks', headers=staff).json()['data']
        task = next(item for item in tasks if item['title'] == '每周运动打卡')
        task_id = task['id']

        created = client.post(
            '/api/exercise-checkins',
            json={
                'exerciseTaskId': task_id,
                'sportType': '跑步',
                'checkinDate': TODAY.isoformat(),
                'startHour': 18,
                'endHour': 20,
                'calories': 320,
                'distanceKm': 5.5,
                'imageUrls': [image],
            },
            headers=staff,
        ).json()
        assert created['code'] == 0, created

        mine = client.get('/api/exercise-checkins/mine', headers=staff).json()
        record = mine['data']['list'][0]
        assert record['sportType'] == '跑步'
        assert record['startHour'] == 18
        assert record['endHour'] == 20
        assert record['distanceKm'] == 5.5
        assert record['imageUrls'] == [image]
        assert record['status'] == 'pending'
        assert record['taskTitle'] == '每周运动打卡'

        reviewed = client.put(
            f"/api/exercise-checkins/{record['id']}/review",
            json={'status': 'approved'},
            headers=admin,
        ).json()
        assert reviewed['code'] == 0

        mine2 = client.get('/api/exercise-checkins/mine', headers=staff).json()
        assert mine2['data']['list'][0]['status'] == 'approved'


def test_exercise_checkin_multiple_images() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        urls = [_upload(client, staff, 'first.png'), _upload(client, staff, 'second.png')]
        body = client.post(
            '/api/exercise-checkins',
            json={
                'sportType': '健走',
                'checkinDate': TODAY.isoformat(),
                'startHour': 7,
                'endHour': 8,
                'calories': 120,
                'imageUrls': urls,
            },
            headers=staff,
        ).json()
        assert body['code'] == 0

        mine = client.get('/api/exercise-checkins/mine', headers=staff).json()
        record = next(item for item in mine['data']['list'] if item['sportType'] == '健走')
        assert record['imageUrls'] == urls


def test_exercise_checkin_requires_image() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        body = client.post(
            '/api/exercise-checkins',
            json={
                'sportType': '跑步',
                'checkinDate': TODAY.isoformat(),
                'startHour': 7,
                'endHour': 8,
                'calories': 100,
                'imageUrls': [],
            },
            headers=staff,
        ).json()
        assert body['code'] == 2001


def test_exercise_checkin_invalid_hour_range() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        body = client.post(
            '/api/exercise-checkins',
            json={
                'sportType': '跑步',
                'checkinDate': TODAY.isoformat(),
                'startHour': 20,
                'endHour': 18,
                'calories': 100,
                'imageUrls': [_upload(client, staff)],
            },
            headers=staff,
        ).json()
        assert body['code'] == 2001
        assert '结束时间' in body['message']


def test_staff_cannot_review() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        body = client.get('/api/exercise-checkins', headers=staff).json()
        assert body['code'] == 1002


# ===== 请假 =====

def test_leave_only_for_female() -> None:
    with _client() as client:
        male = _login(client, STAFF_PHONE)
        body = client.post(
            '/api/leave',
            json={'startDate': TODAY.isoformat(), 'endDate': TODAY.isoformat()},
            headers=male,
        ).json()
        assert body['code'] == 2008


def test_leave_flow_and_duplicate() -> None:
    with _client() as client:
        female = _login(client, FEMALE_PHONE)
        payload = {
            'startDate': TODAY.isoformat(),
            'endDate': (TODAY + timedelta(days=4)).isoformat(),
        }
        created = client.post('/api/leave', json=payload, headers=female).json()
        assert created['code'] == 0, created

        duplicate = client.post('/api/leave', json=payload, headers=female).json()
        assert duplicate['code'] == 2009

        mine = client.get('/api/leave/mine', headers=female).json()
        assert mine['data'][0]['status'] == 'pending'
        assert mine['data'][0]['month'] == MONDAY.strftime('%Y-%m')


def test_leave_longer_than_week_rejected() -> None:
    with _client() as client:
        female = _login(client, FEMALE_PHONE)
        body = client.post(
            '/api/leave',
            json={'startDate': TODAY.isoformat(), 'endDate': (TODAY + timedelta(days=8)).isoformat()},
            headers=female,
        ).json()
        assert body['code'] == 2001


# ===== 季度任务 =====

def test_quarterly_tasks_and_checkin() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        admin = _admin(client)

        tasks = client.get('/api/quarterly-tasks', headers=staff).json()
        assert tasks['code'] == 0
        assert len(tasks['data']) >= 3
        task = tasks['data'][0]
        image = _upload(client, staff)

        created = client.post(
            '/api/task-checkins',
            json={'quarterlyTaskId': task['id'], 'imageUrls': [image], 'remark': '完成'},
            headers=staff,
        ).json()
        assert created['code'] == 0

        mine = client.get('/api/task-checkins/mine', headers=staff).json()
        record = mine['data'][0]
        assert record['taskTitle'] == task['title']
        assert record['status'] == 'pending'

        reviewed = client.put(
            f"/api/task-checkins/{record['id']}/review",
            json={'status': 'rejected', 'rejectReason': '照片不清晰'},
            headers=admin,
        ).json()
        assert reviewed['code'] == 0

        mine2 = client.get('/api/task-checkins/mine', headers=staff).json()
        assert mine2['data'][0]['status'] == 'rejected'
        assert mine2['data'][0]['rejectReason'] == '照片不清晰'


# ===== 证书 =====

def test_certificate_flow() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        admin = _admin(client)
        images = [_upload(client, staff, 'cert1.png'), _upload(client, staff, 'cert2.png')]

        created = client.post(
            '/api/certificates',
            json={
                'certificateName': '公共营养师',
                'imageUrls': images,
                'issuedDate': '2026-06-01',
                'issuer': '人社部',
            },
            headers=staff,
        ).json()
        assert created['code'] == 0

        mine = client.get('/api/certificates/mine', headers=staff).json()
        record = mine['data'][0]
        assert record['certificateName'] == '公共营养师'
        assert len(record['imageUrls']) == 2
        assert record['status'] == 'pending'

        listing = client.get('/api/certificates', headers=admin).json()
        assert listing['code'] == 0
        assert listing['data']['list'][0]['userName'] == '张三'

        reviewed = client.put(
            f"/api/certificates/{record['id']}/review",
            json={'status': 'approved'},
            headers=admin,
        ).json()
        assert reviewed['code'] == 0
        assert client.get('/api/certificates/mine', headers=staff).json()['data'][0]['status'] == 'approved'


# ===== 运动项目（后台维护） =====

def test_sport_types_default_and_admin_manage() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        admin = _admin(client)

        # 默认项目
        body = client.get('/api/sport-types', headers=staff).json()
        assert body['code'] == 0
        names = [item['name'] for item in body['data']]
        assert '跑步' in names

        # 员工不能新增
        denied = client.post('/api/sport-types', json={'name': '拳击'}, headers=staff).json()
        assert denied['code'] == 1002

        # 管理员新增后员工可见
        created = client.post('/api/sport-types', json={'name': '拳击', 'sortOrder': 99}, headers=admin).json()
        assert created['code'] == 0
        names2 = [item['name'] for item in client.get('/api/sport-types', headers=staff).json()['data']]
        assert '拳击' in names2

        # 重名
        duplicated = client.post('/api/sport-types', json={'name': '拳击'}, headers=admin).json()
        assert duplicated['code'] == 2001

        # 删除后不可再选
        target = next(item for item in client.get('/api/sport-types', headers=admin).json()['data'] if item['name'] == '拳击')
        deleted = client.delete(f"/api/sport-types/{target['id']}", headers=admin).json()
        assert deleted['code'] == 0
        names3 = [item['name'] for item in client.get('/api/sport-types', headers=staff).json()['data']]
        assert '拳击' not in names3


def test_checkin_rejects_unknown_sport_type() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        body = client.post(
            '/api/exercise-checkins',
            json={
                'sportType': '不存在的项目',
                'checkinDate': TODAY.isoformat(),
                'startHour': 18,
                'endHour': 19,
                'calories': 100,
                'imageUrls': [_upload(client, staff)],
            },
            headers=staff,
        ).json()
        assert body['code'] == 2001
        assert '运动项目' in body['message']


# ===== 部门可见范围 =====

def test_task_department_scope() -> None:
    with _client() as client:
        admin = _admin(client)
        market = next(
            item for item in client.get('/api/departments', headers=admin).json()['data'] if item['name'] == '市场部'
        )

        created = client.post(
            '/api/exercise-tasks',
            json={
                'title': '市场部专属任务',
                'startDate': MONDAY.isoformat(),
                'endDate': (MONDAY + timedelta(days=4)).isoformat(),
                'targetValue': 2,
                'departmentIds': [market['id']],
            },
            headers=admin,
        ).json()
        assert created['code'] == 0

        rd_staff = _login(client, STAFF_PHONE)  # 研发部
        market_staff = _login(client, STAFF2_PHONE)  # 市场部

        rd_titles = [item['title'] for item in client.get('/api/exercise-tasks', headers=rd_staff).json()['data']]
        market_titles = [
            item['title'] for item in client.get('/api/exercise-tasks', headers=market_staff).json()['data']
        ]
        assert '市场部专属任务' not in rd_titles
        assert '市场部专属任务' in market_titles
