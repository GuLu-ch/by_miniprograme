"""
sport_service.py —— 运动项目维护
后台可增删改，小程序打卡时从接口读取。
"""

import logging

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.checkin import SportType
from app.schemas.checkin import SportTypeIn, SportTypeOut

logger = logging.getLogger(__name__)


def _out(item: SportType) -> SportTypeOut:
    return SportTypeOut(id=item.id, name=item.name, sort_order=item.sort_order)


def list_types(db: Session) -> list[SportTypeOut]:
    """全部启用中的运动项目（按排序值）"""
    rows = (
        db.query(SportType)
        .filter(SportType.is_active.is_(True))
        .order_by(SportType.sort_order, SportType.id)
        .all()
    )
    return [_out(row) for row in rows]


def create_type(db: Session, payload: SportTypeIn) -> None:
    """新增运动项目"""
    exists = db.query(SportType).filter(SportType.name == payload.name).first()
    if exists:
        raise bad_request(2001, '该项目已存在')
    db.add(SportType(name=payload.name.strip(), sort_order=payload.sort_order))
    db.commit()
    logger.info('新增运动项目 name=%s', payload.name)


def update_type(db: Session, type_id: int, payload: SportTypeIn) -> None:
    """修改运动项目"""
    item = db.get(SportType, type_id)
    if not item:
        raise not_found('运动项目不存在')
    duplicated = (
        db.query(SportType)
        .filter(SportType.name == payload.name, SportType.id != type_id)
        .first()
    )
    if duplicated:
        raise bad_request(2001, '该项目已存在')
    item.name = payload.name.strip()
    item.sort_order = payload.sort_order
    db.commit()
    logger.info('修改运动项目 type_id=%s name=%s', type_id, item.name)


def delete_type(db: Session, type_id: int) -> None:
    """删除运动项目（软删除，保留历史打卡记录中的名称）"""
    item = db.get(SportType, type_id)
    if not item:
        raise not_found('运动项目不存在')
    item.is_active = False
    db.commit()
    logger.info('删除运动项目 type_id=%s name=%s', type_id, item.name)


def exists_active(db: Session, name: str) -> bool:
    """校验名称是否为启用中的运动项目"""
    return (
        db.query(SportType)
        .filter(SportType.name == name, SportType.is_active.is_(True))
        .first()
        is not None
    )
