"""
database.py —— 数据库连接与基类
使用 SQLite，开启外键约束。
"""

from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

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


def _migrate_schema() -> None:
    """
    建表前的一次性结构迁移。
    - 旧版 dish_votes 曾按天记录；新版按周记录，同一道菜一周一票。
    - 旧版 exercise_checkins 用 morning/afternoon/evening 记录时段；新版用开始/结束小时。
    开发阶段允许重建结构；产生正式数据前必须切换 Alembic。
    """
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    if 'dish_votes' in tables:
        columns = {column['name'] for column in inspector.get_columns('dish_votes')}
        if 'vote_date' not in columns:
            with engine.begin() as connection:
                connection.exec_driver_sql('DROP TABLE dish_votes')

    if 'exercise_checkins' in tables:
        columns = {column['name'] for column in inspector.get_columns('exercise_checkins')}
        if 'start_hour' not in columns:
            with engine.begin() as connection:
                connection.exec_driver_sql('DROP TABLE exercise_checkins')

    # 多图字段：旧表只有 image_url，新增 image_urls 并回填
    inspector = inspect(engine)
    for table in ('exercise_checkins', 'task_checkins', 'certificates'):
        if table not in inspector.get_table_names():
            continue
        columns = {column['name'] for column in inspector.get_columns(table)}
        if 'image_urls' in columns:
            continue
        with engine.begin() as connection:
            connection.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN image_urls TEXT')
            connection.exec_driver_sql(f"UPDATE {table} SET image_urls = COALESCE(image_url, '')")

    # 增量字段：开发库直接补列，避免 create_all 无法修改既有表。
    # 正式环境引入 Alembic 后必须改为迁移脚本。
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
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    for table, columns_to_add in additions.items():
        if table not in existing_tables:
            continue
        existing_columns = {column['name'] for column in inspector.get_columns(table)}
        for name, ddl in columns_to_add.items():
            if name in existing_columns:
                continue
            with engine.begin() as connection:
                connection.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN {name} {ddl}')

    # 请假每月一次：旧库补唯一索引；若已有历史重复数据，保留数据并记录告警。
    if 'leave_applications' in existing_tables:
        indexes = {item['name'] for item in inspect(engine).get_indexes('leave_applications')}
        if 'uq_leave_user_month' not in indexes:
            try:
                with engine.begin() as connection:
                    connection.exec_driver_sql(
                        'CREATE UNIQUE INDEX uq_leave_user_month ON leave_applications (user_id, month)'
                    )
            except Exception:  # noqa: BLE001 - 旧数据重复时由人工清理后再建索引
                import logging

                logging.getLogger(__name__).warning('请假历史数据存在重复，暂未创建 uq_leave_user_month 索引')

    # 投票改为按周。旧表唯一约束是 (user_id, dish_id, vote_date)，
    # SQLite 无法直接改约束，因此按周去重后重建表，保留每人每菜每周一条记录。
    if 'dish_votes' in existing_tables:
        inspector = inspect(engine)
        unique_names = {item['name'] for item in inspector.get_unique_constraints('dish_votes')}
        if 'uq_vote_user_dish_date' in unique_names:
            try:
                with engine.begin() as connection:
                    connection.exec_driver_sql(
                        '''
                        CREATE TABLE dish_votes_new (
                          id INTEGER NOT NULL PRIMARY KEY,
                          user_id INTEGER NOT NULL REFERENCES users(id),
                          dish_id INTEGER NOT NULL REFERENCES dishes(id),
                          vote_date DATE NOT NULL,
                          week_key VARCHAR(10) NOT NULL,
                          created_at DATETIME NOT NULL,
                          CONSTRAINT uq_vote_user_dish_week UNIQUE (user_id, dish_id, week_key)
                        )
                        '''
                    )
                    connection.exec_driver_sql(
                        '''
                        INSERT INTO dish_votes_new (id, user_id, dish_id, vote_date, week_key, created_at)
                        SELECT MIN(id), user_id, dish_id,
                               date(MIN(vote_date), '-' ||
                                 ((CAST(strftime('%w', MIN(vote_date)) AS INTEGER) + 6) % 7) || ' days'),
                               week_key, MIN(created_at)
                        FROM dish_votes
                        GROUP BY user_id, dish_id, week_key
                        '''
                    )
                    connection.exec_driver_sql('DROP TABLE dish_votes')
                    connection.exec_driver_sql('ALTER TABLE dish_votes_new RENAME TO dish_votes')
                    connection.exec_driver_sql(
                        'CREATE INDEX ix_dish_votes_vote_date ON dish_votes (vote_date)'
                    )
                    connection.exec_driver_sql(
                        'CREATE INDEX ix_dish_votes_week_key ON dish_votes (week_key)'
                    )
            except Exception:  # noqa: BLE001 - 旧数据异常时保留数据
                import logging

                logging.getLogger(__name__).warning('投票历史数据无法自动归档，暂未重建按周投票表')


def init_db() -> None:
    """建表（开发阶段使用，后续引入 Alembic 迁移）"""
    # 导入模型以便注册到 Base.metadata
    from app import models  # noqa: F401

    _migrate_schema()
    Base.metadata.create_all(bind=engine)
