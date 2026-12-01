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
    - 旧版 dish_votes 按「周」记录，无法区分具体日期；新版按「天」记录。
    - 旧版 exercise_checkins 用 morning/afternoon/evening 记录时段；新版用开始/结束小时。
    开发阶段直接重建这些表（仅丢失测试数据）。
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


def init_db() -> None:
    """建表（开发阶段使用，后续引入 Alembic 迁移）"""
    # 导入模型以便注册到 Base.metadata
    from app import models  # noqa: F401

    _migrate_schema()
    Base.metadata.create_all(bind=engine)
