"""
test_smoke.py —— 冒烟测试
覆盖：健康检查、登录、菜单查询、预约、评价、投票、反馈、心愿、权限。
所有日期均按「运行当天」动态计算，避免跨周失效。
"""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.utils.date_utils import today_cn

STAFF_PHONE = '13800000003'
STAFF2_PHONE = '13800000004'
ADMIN_PHONE = '13800000001'

TODAY = today_cn()
CUR_MONDAY = TODAY - timedelta(days=TODAY.weekday())
NEXT_MONDAY = CUR_MONDAY + timedelta(days=7)
LAST_MONDAY = CUR_MONDAY - timedelta(days=7)


def _recent_weekday(days_back: int) -> date:
    """取 today 之前最近的工作日，用于评价「最近 7 天」窗口内的测试"""
    day = TODAY - timedelta(days=days_back)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


# 两个不同的最近工作日，避免评价测试之间互相影响
RECENT_DAY = _recent_weekday(1)
RECENT_DAY_2 = _recent_weekday(2)
while RECENT_DAY_2 == RECENT_DAY:
    RECENT_DAY_2 -= timedelta(days=1)
    while RECENT_DAY_2.weekday() >= 5:
        RECENT_DAY_2 -= timedelta(days=1)


def _week_key(day: date) -> str:
    iso = day.isocalendar()
    return f'{iso.year}-W{iso.week:02d}'


CUR_WEEK = _week_key(CUR_MONDAY)
NEXT_WEEK = _week_key(NEXT_MONDAY)


def _client() -> TestClient:
    return TestClient(app)


def _login(client: TestClient, phone: str) -> dict[str, str]:
    """员工微信登录，返回请求头"""
    body = client.post('/api/auth/wx-login', json={'code': 'dev-code', 'phone': phone}).json()
    assert body['code'] == 0, body
    return {'Authorization': f"Bearer {body['data']['token']}"}


def _admin_headers(client: TestClient) -> dict[str, str]:
    body = client.post('/api/auth/admin-login', json={'account': ADMIN_PHONE, 'password': 'admin123'}).json()
    assert body['code'] == 0, body
    return {'Authorization': f"Bearer {body['data']['token']}"}


# ===== 基础 =====

def test_health() -> None:
    with _client() as client:
        body = client.get('/api/health').json()
        assert body['code'] == 0
        assert body['data']['status'] == 'up'


def test_login_success_returns_chinese_name() -> None:
    with _client() as client:
        body = client.post('/api/auth/wx-login', json={'code': 'dev-code', 'phone': STAFF_PHONE}).json()
        assert body['code'] == 0
        assert body['data']['user']['name'] == '张三'
        assert body['data']['user']['departments'][0]['name'] == '研发部'
        assert body['data']['isFirstLogin'] is False


def test_login_unknown_phone() -> None:
    with _client() as client:
        body = client.post('/api/auth/wx-login', json={'code': 'dev-code', 'phone': '13900000000'}).json()
        assert body['code'] == 2002
        assert '未登记' in body['message']


def test_login_invalid_phone_format() -> None:
    with _client() as client:
        body = client.post('/api/auth/wx-login', json={'code': 'dev-code', 'phone': '123'}).json()
        assert body['code'] == 2001


def test_me_requires_token() -> None:
    with _client() as client:
        response = client.get('/api/auth/me')
        assert response.status_code == 401
        assert response.json()['code'] == 1001


# ===== 菜单 =====

def test_weekly_menu_structure() -> None:
    with _client() as client:
        headers = _login(client, STAFF_PHONE)
        body = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=headers).json()
        assert body['code'] == 0
        data = body['data']
        assert len(data['days']) == 5
        assert data['days'][0]['date'] == NEXT_MONDAY.isoformat()
        lunch = data['days'][0]['meals']['lunch']
        assert lunch['dishes'][0]['name'] == '红烧肉'
        assert lunch['deadline'].endswith(' 20:00:00')


def test_next_day_menu_is_weekday() -> None:
    with _client() as client:
        headers = _login(client, STAFF_PHONE)
        body = client.get('/api/menus/next-day', headers=headers).json()
        assert body['code'] == 0
        assert body['data']['weekday'] in (1, 2, 3, 4, 5)


# ===== 预约 =====

def test_reserve_and_cancel() -> None:
    with _client() as client:
        headers = _login(client, STAFF_PHONE)
        weekly = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=headers).json()
        menu_id = weekly['data']['days'][1]['meals']['lunch']['menuId']

        assert client.post('/api/reservations', json={'menuId': menu_id, 'action': 'book'}, headers=headers).json()['code'] == 0
        after = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=headers).json()
        assert after['data']['days'][1]['meals']['lunch']['reserved'] is True

        assert client.post('/api/reservations', json={'menuId': menu_id, 'action': 'cancel'}, headers=headers).json()['code'] == 0
        after_cancel = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=headers).json()
        assert after_cancel['data']['days'][1]['meals']['lunch']['reserved'] is False


def test_reserve_after_deadline_rejected() -> None:
    with _client() as client:
        headers = _login(client, STAFF_PHONE)
        # 本周周一的菜单，截止时间一定已过
        weekly = client.get('/api/menus/weekly', params={'startDate': CUR_MONDAY.isoformat()}, headers=headers).json()
        menu_id = weekly['data']['days'][0]['meals']['lunch']['menuId']
        body = client.post('/api/reservations', json={'menuId': menu_id, 'action': 'book'}, headers=headers).json()
        assert body['code'] == 2005
        assert '截止' in body['message']


def test_reserve_cancel_blocked_after_deadline() -> None:
    with _client() as client:
        headers = _login(client, STAFF_PHONE)
        # 下周周一预约成功后，把时间推进到截止后（用上周同餐次直接验证：历史餐次不可取消）
        # 历史餐次没有预约记录，先在历史餐次造一条预约，再尝试取消
        admin = {'Authorization': _admin_token(client)}
        from app.core.database import SessionLocal
        from app.models.canteen import MealReservation as ReservationModel
        last_monday_lunch = (
            client.get('/api/menus/weekly', params={'startDate': CUR_MONDAY.isoformat()}, headers=headers).json()
        )
        menu_id = last_monday_lunch['data']['days'][0]['meals']['lunch']['menuId']
        db = SessionLocal()
        from app.models.user import User as UserModel
        user = db.query(UserModel).filter(UserModel.phone == STAFF_PHONE).first()
        db.add(ReservationModel(user_id=user.id, meal_menu_id=menu_id, status='booked'))
        db.commit()
        db.close()

        body = client.post('/api/reservations', json={'menuId': menu_id, 'action': 'cancel'}, headers=headers).json()
        assert body['code'] == 2005
        assert '无法取消' in body['message']


def _admin_token(client: TestClient) -> str:
    body = client.post('/api/auth/admin-login', json={'account': ADMIN_PHONE, 'password': 'admin123'}).json()
    return body['data']['token']


def test_wx_login_idempotent_for_same_code() -> None:
    with _client() as client:
        first = client.post('/api/auth/wx-login', json={'code': 'same-code', 'phone': STAFF_PHONE}).json()
        assert first['code'] == 0
        # 同一 code 重复提交（网络重试/双击），仍应成功返回同一用户
        second = client.post('/api/auth/wx-login', json={'code': 'same-code', 'phone': STAFF_PHONE}).json()
        assert second['code'] == 0
        assert second['data']['user']['id'] == first['data']['user']['id']


def test_wx_login_rejects_stopped_account() -> None:
    with _client() as client:
        # 直接改库模拟账号停用
        from app.core.database import SessionLocal
        from app.models.user import User as UserModel
        db = SessionLocal()
        user = db.query(UserModel).filter(UserModel.phone == STAFF2_PHONE).first()
        user.is_active = False
        db.commit()
        db.close()
        try:
            body = client.post('/api/auth/wx-login', json={'code': 'c2', 'phone': STAFF2_PHONE}).json()
            assert body['code'] == 1002
            assert '停用' in body['message']
        finally:
            db = SessionLocal()
            user = db.query(UserModel).filter(UserModel.phone == STAFF2_PHONE).first()
            user.is_active = True
            db.commit()
            db.close()


def test_wx_login_rebind_after_logout_is_idempotent() -> None:
    """已绑定用户反复登录：幂等且不报「已绑定其他微信」"""
    with _client() as client:
        for _ in range(3):
            body = client.post('/api/auth/wx-login', json={'code': f'code-{_}', 'phone': STAFF_PHONE}).json()
            assert body['code'] == 0
            assert body['data']['isFirstLogin'] is False


def test_batch_reservation_collects_failures() -> None:
    with _client() as client:
        headers = _login(client, STAFF_PHONE)
        weekly = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=headers).json()
        ok_id = weekly['data']['days'][2]['meals']['lunch']['menuId']
        body = client.post('/api/reservations/batch', json={'menuIds': [ok_id]}, headers=headers).json()
        assert body['code'] == 0
        assert ok_id in body['data']['success']
        assert body['data']['failed'] == []


# ===== 权限 =====

def test_staff_cannot_set_menu() -> None:
    with _client() as client:
        headers = _login(client, STAFF_PHONE)
        body = client.put(
            '/api/menus/daily',
            json={'date': (NEXT_MONDAY + timedelta(days=1)).isoformat(), 'mealType': 'lunch', 'dishIds': [6, 7]},
            headers=headers,
        ).json()
        assert body['code'] == 1002


def test_admin_can_set_menu_and_read_all_settings() -> None:
    with _client() as client:
        headers = _admin_headers(client)
        target = (NEXT_MONDAY + timedelta(days=1)).isoformat()
        saved = client.put(
            '/api/menus/daily',
            json={'date': target, 'mealType': 'lunch', 'dishIds': [6, 7, 11]},
            headers=headers,
        ).json()
        assert saved['code'] == 0

        weekly = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=headers).json()
        dishes = weekly['data']['days'][1]['meals']['lunch']['dishes']
        assert [dish['name'] for dish in dishes] == ['红烧肉', '清炒时蔬', '米饭']

        settings_body = client.get('/api/settings', headers=headers).json()
        keys = {item['key'] for item in settings_body['data']}
        assert keys == {
            'reservation_deadline_time',
            'meal_time_breakfast',
            'meal_time_lunch',
            'meal_time_dinner',
        }


def test_weekend_menu_rejected() -> None:
    with _client() as client:
        headers = _admin_headers(client)
        saturday = NEXT_MONDAY + timedelta(days=5)
        body = client.put(
            '/api/menus/daily',
            json={'date': saturday.isoformat(), 'mealType': 'lunch', 'dishIds': [6]},
            headers=headers,
        ).json()
        assert body['code'] == 2001
        assert '工作日' in body['message']


# ===== 评价 =====

def _create_past_menu(client: TestClient, headers: dict[str, str], day: date, dish_ids: list[int] | None = None) -> int:
    """后台在过去的某个工作日创建午餐菜单，返回 menuId"""
    client.put(
        '/api/menus/daily',
        json={'date': day.isoformat(), 'mealType': 'lunch', 'dishIds': dish_ids or [6, 7]},
        headers=headers,
    )
    weekly = client.get('/api/menus/weekly', params={'startDate': (day - timedelta(days=day.weekday())).isoformat()}, headers=headers).json()
    offset = (day - (day - timedelta(days=day.weekday()))).days
    return weekly['data']['days'][offset]['meals']['lunch']['menuId']


def test_rating_requires_reason_for_low_score() -> None:
    with _client() as client:
        admin = _admin_headers(client)
        staff = _login(client, STAFF_PHONE)
        menu_id = _create_past_menu(client, admin, LAST_MONDAY)

        body = client.post('/api/ratings', json={'menuId': menu_id, 'rating': 2}, headers=staff).json()
        assert body['code'] == 2006
        assert '原因' in body['message']

        fixed = client.post(
            '/api/ratings',
            json={'menuId': menu_id, 'rating': 2, 'reason': '口味偏咸'},
            headers=staff,
        ).json()
        assert fixed['code'] == 0

        duplicate = client.post(
            '/api/ratings',
            json={'menuId': menu_id, 'rating': 5},
            headers=staff,
        ).json()
        assert duplicate['code'] == 2007


def test_rating_overview_marks_rated() -> None:
    with _client() as client:
        admin = _admin_headers(client)
        staff = _login(client, STAFF_PHONE)
        menu_id = _create_past_menu(client, admin, RECENT_DAY)

        before = client.get('/api/ratings/overview', headers=staff).json()
        day = next(item for item in before['data'] if item['date'] == RECENT_DAY.isoformat())
        assert day['meals']['lunch']['menuId'] == menu_id
        assert day['meals']['lunch']['rated'] is False

        client.post('/api/ratings', json={'menuId': menu_id, 'rating': 5}, headers=staff)
        after = client.get('/api/ratings/overview', headers=staff).json()
        day = next(item for item in after['data'] if item['date'] == RECENT_DAY.isoformat())
        assert day['meals']['lunch']['rated'] is True


def test_rating_future_menu_rejected() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        weekly = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=staff).json()
        menu_id = weekly['data']['days'][0]['meals']['lunch']['menuId']
        body = client.post('/api/ratings', json={'menuId': menu_id, 'rating': 5}, headers=staff).json()
        assert body['code'] == 2001


def test_rating_half_star_in_overview() -> None:
    with _client() as client:
        admin = _admin_headers(client)
        staff = _login(client, STAFF_PHONE)
        day = RECENT_DAY_2
        menu_id = _create_past_menu(client, admin, day)

        created = client.post(
            '/api/ratings',
            json={'menuId': menu_id, 'rating': 3.5, 'reason': '还不错'},
            headers=staff,
        ).json()
        assert created['code'] == 0

        overview = client.get('/api/ratings/overview', headers=staff).json()
        assert overview['code'] == 0
        day_item = next(item for item in overview['data'] if item['date'] == day.isoformat())
        meal = day_item['meals']['lunch']
        assert meal['rated'] is True
        assert meal['rating'] == 3.5
        assert meal['dishes'] == ['红烧肉', '清炒时蔬']


def test_rating_must_be_half_step() -> None:
    with _client() as client:
        admin = _admin_headers(client)
        staff = _login(client, STAFF_PHONE)
        menu_id = _create_past_menu(client, admin, LAST_MONDAY + timedelta(days=3))
        body = client.post('/api/ratings', json={'menuId': menu_id, 'rating': 3.3}, headers=staff).json()
        assert body['code'] == 2001


# ===== 投票 =====

def test_vote_weekly_and_editable() -> None:
    with _client() as client:
        admin = _admin_headers(client)
        staff = _login(client, STAFF_PHONE)
        monday = LAST_MONDAY
        tuesday = LAST_MONDAY + timedelta(days=1)
        _create_past_menu(client, admin, monday, [6, 7, 9])
        _create_past_menu(client, admin, tuesday, [8, 9])

        # 同一周内可跨天多选，一次按周提交
        assert client.post(
            '/api/votes',
            json={'startDate': monday.isoformat(), 'dishIds': [6, 7, 8]},
            headers=staff,
        ).json()['code'] == 0

        mine = client.get('/api/votes/mine', params={'startDate': monday.isoformat()}, headers=staff).json()
        assert len(mine['data']) == 1
        assert mine['data'][0]['weekStart'] == monday.isoformat()
        assert mine['data'][0]['dishIds'] == [6, 7, 8]
        assert mine['data'][0]['dishes'] == ['红烧肉', '清炒时蔬', '番茄炒蛋']

        # 周投票的已投菜品要在整周面板中回显，而不是只出现在周一
        board = client.get(
            '/api/votes/board',
            params={'startDate': monday.isoformat()},
            headers=staff,
        ).json()['data']
        assert all(day['votedDishIds'] == [6, 7, 8] for day in board)

        # 再次提交覆盖整周，而不是只覆盖某一天
        assert client.post(
            '/api/votes',
            json={'startDate': tuesday.isoformat(), 'dishIds': [9]},
            headers=staff,
        ).json()['code'] == 0
        mine2 = client.get('/api/votes/mine', params={'startDate': monday.isoformat()}, headers=staff).json()
        assert mine2['data'][0]['dishIds'] == [9]


def test_vote_same_dish_once_per_week() -> None:
    with _client() as client:
        admin = _admin_headers(client)
        staff = _login(client, STAFF_PHONE)
        wednesday = LAST_MONDAY + timedelta(days=2)
        thursday = LAST_MONDAY + timedelta(days=3)
        _create_past_menu(client, admin, wednesday, [6])
        _create_past_menu(client, admin, thursday, [6])

        # 同一道菜出现在周三、周四，也只在周投票中计一次
        body = client.post(
            '/api/votes',
            json={'startDate': wednesday.isoformat(), 'dishIds': [6, 6]},
            headers=staff,
        ).json()
        assert body['code'] == 0

        mine = client.get('/api/votes/mine', params={'startDate': wednesday.isoformat()}, headers=staff).json()
        assert mine['data'][0]['weekStart'] == LAST_MONDAY.isoformat()
        assert mine['data'][0]['dishIds'] == [6]
        stats = client.get('/api/votes/stats', params={'startDate': LAST_MONDAY.isoformat()}, headers=admin).json()
        assert next(item for item in stats['data'] if item['dishId'] == 6)['count'] == 1


def test_vote_board_marks_finished_and_locks_future() -> None:
    with _client() as client:
        admin = _admin_headers(client)
        staff = _login(client, STAFF_PHONE)
        _create_past_menu(client, admin, LAST_MONDAY, [6, 7])

        # 过去的一周：已就餐，可投票
        past_board = client.get('/api/votes/board', params={'startDate': LAST_MONDAY.isoformat()}, headers=staff).json()
        past_day = next(item for item in past_board['data'] if item['date'] == LAST_MONDAY.isoformat())
        assert past_day['meals']['lunch']['finished'] is True
        assert [dish['name'] for dish in past_day['meals']['lunch']['dishes']] == ['红烧肉', '清炒时蔬']

        # 下周：全部未就餐
        next_board = client.get('/api/votes/board', params={'startDate': NEXT_MONDAY.isoformat()}, headers=staff).json()
        for day_item in next_board['data']:
            for meal in day_item['meals'].values():
                if meal:
                    assert meal['finished'] is False

        # 未就餐的菜品不可投票
        next_weekly = client.get('/api/menus/weekly', params={'startDate': NEXT_MONDAY.isoformat()}, headers=staff).json()
        future_dish_id = next_weekly['data']['days'][0]['meals']['lunch']['dishes'][0]['id']
        body = client.post(
            '/api/votes',
            json={'startDate': NEXT_MONDAY.isoformat(), 'dishIds': [future_dish_id]},
            headers=staff,
        ).json()
        assert body['code'] == 2001
        assert '尚未就餐' in body['message']


def test_vote_invalid_dish() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        body = client.post(
            '/api/votes',
            json={'startDate': CUR_MONDAY.isoformat(), 'dishIds': [9999]},
            headers=staff,
        ).json()
        assert body['code'] == 2001


# ===== 反馈与心愿 =====

def test_feedback_is_anonymous_in_admin_list() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        admin = _admin_headers(client)

        created = client.post('/api/feedback', json={'content': '希望增加辣菜'}, headers=staff).json()
        assert created['code'] == 0

        mine = client.get('/api/feedback/mine', headers=staff).json()
        assert mine['data'][0]['content'] == '希望增加辣菜'

        admin_list = client.get('/api/feedback', headers=admin).json()
        assert admin_list['code'] == 0
        item = admin_list['data']['list'][0]
        # 匿名：后台列表不得出现提交人字段
        assert 'userId' not in item and 'userName' not in item and 'phone' not in item


def test_wish_create_and_mine() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        assert client.post('/api/wishes', json={'dishName': '酸菜鱼', 'reason': '想吃'}, headers=staff).json()['code'] == 0
        mine = client.get('/api/wishes/mine', headers=staff).json()
        assert mine['data'][0]['dishName'] == '酸菜鱼'
        assert mine['data'][0]['status'] == 'pending'


def test_wish_admin_can_view_and_mark_read() -> None:
    with _client() as client:
        staff = _login(client, STAFF_PHONE)
        admin = _admin_headers(client)
        client.post('/api/wishes', json={'dishName': '毛血旺'}, headers=staff)

        listing = client.get('/api/wishes', headers=admin).json()
        assert listing['code'] == 0
        target = next(item for item in listing['data']['list'] if item['dishName'] == '毛血旺')
        # 后台可见提交人，便于查看
        assert target['userName'] == '张三'

        marked = client.put(f"/api/wishes/{target['id']}", json={'status': 'read'}, headers=admin).json()
        assert marked['code'] == 0

        mine = client.get('/api/wishes/mine', headers=staff).json()
        assert next(item for item in mine['data'] if item['dishName'] == '毛血旺')['status'] == 'read'
