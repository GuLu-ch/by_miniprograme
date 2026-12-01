"""
seed.py —— 初始化演示数据
首次启动时创建部门、账号、菜品、系统设置，以及本周 / 下周的菜单。
可重复执行（存在即跳过）。
"""

from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.canteen import Dish, MealMenu, MealRating, MenuItem
from app.models.checkin import ExerciseTask, QuarterlyTask, SportType
from app.models.enums import MealType, UserRole
from app.models.system import DEFAULT_SETTINGS, SystemSetting
from app.models.user import Department, User
from app.utils.date_utils import monday_of, today_cn, week_key_of

# 部门
DEPARTMENTS = ['研发部', '市场部', '行政部']

# 账号：(姓名, 手机号, 角色, 密码, 性别, 部门名)
USERS: list[tuple[str, str, str, str | None, str, str]] = [
    ('系统管理员', '13800000001', UserRole.ADMIN, 'admin123', 'male', '行政部'),
    ('食堂厨师', '13800000002', UserRole.CHEF, 'chef123', 'male', '行政部'),
    ('张三', '13800000003', UserRole.STAFF, None, 'male', '研发部'),
    ('李四', '13800000004', UserRole.STAFF, None, 'male', '市场部'),
    ('王五', '13800000005', UserRole.STAFF, None, 'female', '行政部'),
]

# 菜品：(名称, 分类)
DISHES: list[tuple[str, str]] = [
    ('鲜肉包', '主食'),
    ('豆浆', '饮品'),
    ('小米粥', '主食'),
    ('鸡蛋灌饼', '主食'),
    ('茶叶蛋', '小吃'),
    ('红烧肉', '荤菜'),
    ('清炒时蔬', '素菜'),
    ('番茄炒蛋', '荤菜'),
    ('宫保鸡丁', '荤菜'),
    ('酸辣土豆丝', '素菜'),
    ('米饭', '主食'),
    ('冬瓜排骨汤', '汤'),
    ('紫菜蛋花汤', '汤'),
    ('清蒸鲈鱼', '荤菜'),
    ('麻婆豆腐', '素菜'),
    ('蒜蓉西兰花', '素菜'),
]

# 各餐次的菜品池（按名称引用）
MEAL_DISHES: dict[str, list[str]] = {
    MealType.BREAKFAST: ['鲜肉包', '豆浆', '小米粥', '鸡蛋灌饼', '茶叶蛋'],
    MealType.LUNCH: ['红烧肉', '清炒时蔬', '番茄炒蛋', '宫保鸡丁', '米饭'],
    MealType.DINNER: ['清蒸鲈鱼', '麻婆豆腐', '蒜蓉西兰花', '冬瓜排骨汤', '米饭'],
}


def _seed_departments(db: Session) -> dict[str, Department]:
    """创建部门，返回名称到对象的映射"""
    result: dict[str, Department] = {}
    for name in DEPARTMENTS:
        department = db.query(Department).filter(Department.name == name).first()
        if not department:
            department = Department(name=name)
            db.add(department)
            db.flush()
        result[name] = department
    return result


def _seed_users(db: Session, departments: dict[str, Department]) -> None:
    """创建演示账号"""
    for name, phone, role, password, gender, department_name in USERS:
        if db.query(User).filter(User.phone == phone).first():
            continue
        user = User(
            name=name,
            phone=phone,
            role=role,
            gender=gender,
            password_hash=hash_password(password) if password else None,
        )
        if department_name in departments:
            user.departments = [departments[department_name]]
        db.add(user)


def _seed_dishes(db: Session) -> dict[str, Dish]:
    """创建菜品库"""
    result: dict[str, Dish] = {}
    for name, category in DISHES:
        dish = db.query(Dish).filter(Dish.name == name).first()
        if not dish:
            dish = Dish(name=name, category=category)
            db.add(dish)
            db.flush()
        result[name] = dish
    return result


def _seed_settings(db: Session) -> None:
    """写入默认系统设置"""
    for key, (value, description) in DEFAULT_SETTINGS.items():
        if db.query(SystemSetting).filter(SystemSetting.key == key).first():
            continue
        db.add(SystemSetting(key=key, value=value, description=description))


def _seed_menus(db: Session, dishes: dict[str, Dish]) -> None:
    """生成本周与下周的菜单（周一到周五，早中晚）"""
    monday = monday_of(today_cn())
    for week_offset in (0, 1):
        week_monday = monday + timedelta(days=7 * week_offset)
        for day_offset in range(5):
            menu_date = week_monday + timedelta(days=day_offset)
            for meal_type, dish_names in MEAL_DISHES.items():
                exists = (
                    db.query(MealMenu)
                    .filter(MealMenu.menu_date == menu_date, MealMenu.meal_type == meal_type)
                    .first()
                )
                if exists:
                    continue
                menu = MealMenu(menu_date=menu_date, meal_type=meal_type)
                db.add(menu)
                db.flush()
                for index, dish_name in enumerate(dish_names):
                    dish = dishes.get(dish_name)
                    if dish:
                        db.add(MenuItem(meal_menu_id=menu.id, dish_id=dish.id, sort_order=index))


# 默认运动项目
SPORT_TYPES = ['跑步', '健走', '骑行', '游泳', '健身', '球类运动', '其他']


def _seed_sport_types(db: Session) -> None:
    """写入默认运动项目（后台可再增删改）"""
    for index, name in enumerate(SPORT_TYPES):
        exists = db.query(SportType).filter(SportType.name == name).first()
        if exists:
            continue
        db.add(SportType(name=name, sort_order=index))


def _seed_checkin_tasks(db: Session) -> None:
    """生成本周运动任务与本月季度任务（幂等）"""
    monday = monday_of(today_cn())
    friday = monday + timedelta(days=4)
    week_key = week_key_of(monday)

    exists = (
        db.query(ExerciseTask)
        .filter(ExerciseTask.week_key == week_key, ExerciseTask.title == '每周运动打卡')
        .first()
    )
    if not exists:
        db.add(
            ExerciseTask(
                title='每周运动打卡',
                week_key=week_key,
                start_date=monday,
                end_date=friday,
                target_value=3,
            )
        )

    month = today_cn().strftime('%Y-%m')
    month_start = today_cn().replace(day=1)
    next_month = (month_start + timedelta(days=32)).replace(day=1)
    month_end = next_month - timedelta(days=1)
    quarterly_items = [
        ('打卡城市公园', 'location', '前往指定公园拍照打卡，上传现场照片', None),
        ('每日两万步', 'sport', '当天步数达到 2 万步，上传步数截图', 20000),
        ('德艺打卡', 'art', '读书、练字、乐器等均可，上传照片或笔记', None),
    ]
    for title, task_type, description, target_value in quarterly_items:
        exists = (
            db.query(QuarterlyTask)
            .filter(QuarterlyTask.month == month, QuarterlyTask.title == title)
            .first()
        )
        if exists:
            continue
        db.add(
            QuarterlyTask(
                title=title,
                task_type=task_type,
                month=month,
                description=description,
                target_value=target_value,
                start_date=month_start,
                end_date=month_end,
            )
        )


def _migrate_rating_scale(db: Session) -> None:
    """
    评分改为按半星存储（1–10）后的一次性迁移。
    历史数据是整数星级（1–5），乘以 2 即为正确的半星单位。
    通过 system_settings 中的标记保证只执行一次。
    """
    marker = db.query(SystemSetting).filter(SystemSetting.key == 'rating_scale_v2').first()
    if marker:
        return
    db.query(MealRating).update({MealRating.rating: MealRating.rating * 2})
    db.add(SystemSetting(key='rating_scale_v2', value='true', description='评分按半星（1-10）存储'))
    db.commit()


def seed_data() -> None:
    """初始化演示数据（幂等）"""
    db = SessionLocal()
    try:
        departments = _seed_departments(db)
        _seed_users(db, departments)
        dishes = _seed_dishes(db)
        _seed_settings(db)
        _seed_menus(db, dishes)
        _seed_sport_types(db)
        _seed_checkin_tasks(db)
        db.commit()
        _migrate_rating_scale(db)
    except Exception:  # noqa: BLE001 - 初始化失败需回滚并抛出
        db.rollback()
        raise
    finally:
        db.close()
