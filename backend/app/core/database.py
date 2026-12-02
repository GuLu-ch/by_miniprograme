"""
database.py —— 数据库连接与基类
使用 SQLite，开启外键约束。
"""

import logging
from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

# 确保数据库目录存在
settings.db_file.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f'sqlite:///{settings.db_file}',
    connect_args={'check_same_thread': False},
    echo=False,
)


@event.listens_for(engine, 'connect')
def _enable_foreign_keys(dbapi_connection, _connection_record) -> None:
    """SQLite 默认不开启外键，这里手动开启"""
    cursor = dbapi_connection.cursor()
    cursor.execute('PRAGMA foreign_keys=ON')
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """所有模型的基类"""


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖：请求级数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _drop_column(table: str, column: str) -> None:
    """删除冗余字段；字段或表不存在时跳过，失败仅记录告警"""
    inspector = inspect(engine)
    if table not in inspector.get_table_names():
        return
    columns = {item['name'] for item in inspector.get_columns(table)}
    if column not in columns:
        return
    try:
        with engine.begin() as connection:
            # SQLite 不允许直接删除带索引的字段，先移除同名索引
            connection.exec_driver_sql(f'DROP INDEX IF EXISTS ix_{table}_{column}')
            connection.exec_driver_sql(f'ALTER TABLE {table} DROP COLUMN {column}')
        logger.info('删除冗余字段 %s.%s', table, column)
    except Exception:  # noqa: BLE001 - 旧库结构异常时保留字段，不影响启动
        logger.warning('删除冗余字段失败 %s.%s，已跳过', table, column)


def _rebuild_meal_menus() -> None:
    """删除 meal_menus.created_by：SQLite 无法直接删除外键字段，需重建表"""
    inspector = inspect(engine)
    if 'meal_menus' not in inspector.get_table_names():
        return
    columns = {item['name'] for item in inspector.get_columns('meal_menus')}
    if 'created_by' not in columns:
        return

    raw = engine.raw_connection()
    cursor = None
    try:
        cursor = raw.cursor()
        cursor.execute('PRAGMA foreign_keys=OFF')
        cursor.execute(
            '''
            CREATE TABLE meal_menus_new (
              id INTEGER NOT NULL PRIMARY KEY,
              menu_date DATE NOT NULL,
              meal_type VARCHAR(10) NOT NULL,
              created_at DATETIME NOT NULL,
              updated_at DATETIME NOT NULL,
              CONSTRAINT uq_menu_date_type UNIQUE (menu_date, meal_type)
            )
            '''
        )
        cursor.execute(
            '''
            INSERT INTO meal_menus_new (id, menu_date, meal_type, created_at, updated_at)
            SELECT id, menu_date, meal_type, created_at, updated_at FROM meal_menus
            '''
        )
        cursor.execute('DROP TABLE meal_menus')
        cursor.execute('ALTER TABLE meal_menus_new RENAME TO meal_menus')
        cursor.execute('CREATE INDEX ix_meal_menus_menu_date ON meal_menus (menu_date)')
        raw.commit()
        logger.info('删除冗余字段 meal_menus.created_by')
    except Exception:  # noqa: BLE001 - 旧库结构异常时保留字段，不影响启动
        raw.rollback()
        logger.warning('删除冗余字段 meal_menus.created_by 失败，已跳过')
    finally:
        # 事务结束后恢复外键约束，避免连接池复用关闭了外键的连接
        try:
            if cursor is not None:
                cursor.execute('PRAGMA foreign_keys=ON')
                raw.commit()
        except Exception:  # noqa: BLE001 - 连接已不可用时忽略
            pass
        raw.close()


def _migrate_schema() -> None:
    """
    开发阶段的一次性结构迁移。
    正式环境引入 Alembic 后，本节应改为迁移脚本。
    """
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    # 旧版投票表没有 week_key，无法安全回填，直接重建（仅开发阶段）
    if 'dish_votes' in tables:
        columns = {item['name'] for item in inspector.get_columns('dish_votes')}
        if 'week_key' not in columns:
            with engine.begin() as connection:
                connection.exec_driver_sql('DROP TABLE dish_votes')
            tables.discard('dish_votes')

    # 旧版运动打卡使用 morning/afternoon/evening，无法映射到小时区间，直接重建
    if 'exercise_checkins' in tables:
        columns = {item['name'] for item in inspector.get_columns('exercise_checkins')}
        if 'start_hour' not in columns:
            with engine.begin() as connection:
                connection.exec_driver_sql('DROP TABLE exercise_checkins')
            tables.discard('exercise_checkins')

    # 多图字段：旧表只有 image_url，新增 image_urls 并回填
    for table in ('exercise_checkins', 'task_checkins', 'certificates'):
        if table not in tables:
            continue
        columns = {item['name'] for item in inspect(engine).get_columns(table)}
        if 'image_urls' in columns:
            continue
        with engine.begin() as connection:
            connection.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN image_urls TEXT')
            if 'image_url' in columns:
                connection.exec_driver_sql(
                    f"UPDATE {table} SET image_urls = COALESCE(image_url, '')"
                )
            else:
                connection.exec_driver_sql(f"UPDATE {table} SET image_urls = ''")

    # 增量字段：开发库直接补列，避免 create_all 无法修改既有表
    additions = {
        'users': {
            'token_version': 'INTEGER NOT NULL DEFAULT 0',
        },
        'exercise_checkins': {
            'reviewed_by': 'INTEGER REFERENCES users(id)',
            'reviewed_at': 'DATETIME',
        },
        'task_checkins': {
            'reviewed_by': 'INTEGER REFERENCES users(id)',
            'reviewed_at': 'DATETIME',
        },
        'certificates': {
            'reviewed_by': 'INTEGER REFERENCES users(id)',
            'reviewed_at': 'DATETIME',
        },
        'leave_applications': {
            'reject_reason': 'VARCHAR(200)',
            'reviewed_by': 'INTEGER REFERENCES users(id)',
            'reviewed_at': 'DATETIME',
        },
    }
    existing_tables = set(inspect(engine).get_table_names())
    for table, columns_to_add in additions.items():
        if table not in existing_tables:
            continue
        existing_columns = {item['name'] for item in inspect(engine).get_columns(table)}
        for name, ddl in columns_to_add.items():
            if name in existing_columns:
                continue
            with engine.begin() as connection:
                connection.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN {name} {ddl}')

    # 请假每月一次：旧库补唯一索引；若已有历史重复数据，保留数据并记录告警
    if 'leave_applications' in existing_tables:
        indexes = {item['name'] for item in inspect(engine).get_indexes('leave_applications')}
        if 'uq_leave_user_month' not in indexes:
            try:
                with engine.begin() as connection:
                    connection.exec_driver_sql(
                        'CREATE UNIQUE INDEX uq_leave_user_month ON leave_applications (user_id, month)'
                    )
            except Exception:  # noqa: BLE001 - 旧数据重复时由人工清理后再建索引
                logger.warning('请假历史数据存在重复，暂未创建 uq_leave_user_month 索引')

    # 删除已废弃的冗余字段
    _rebuild_meal_menus()
    for table, column in (
        ('dishes', 'image_url'),
        ('dish_votes', 'vote_date'),
        ('system_settings', 'description'),
        ('exercise_checkins', 'image_url'),
        ('task_checkins', 'image_url'),
        ('certificates', 'image_url'),
    ):
        _drop_column(table, column)

    # 清理历史遗留设置项（提醒功能尚未实现，评分迁移标记已失效）
    if 'system_settings' in inspect(engine).get_table_names():
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "DELETE FROM system_settings WHERE key IN "
                "('remind_enabled', 'remind_time', 'remind_template_id', 'rating_scale_v2')"
            )


def init_db() -> None:
    """建表（开发阶段使用，后续引入 Alembic 迁移）"""
    # 导入模型以便注册到 Base.metadata
    from app import models  # noqa: F401

    _migrate_schema()
    Base.metadata.create_all(bind=engine)
