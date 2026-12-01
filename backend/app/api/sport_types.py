"""
api/sport_types.py —— 运动项目
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.checkin import SportTypeIn
from app.schemas.common import dump
from app.services import sport_service

router = APIRouter(prefix='/sport-types', tags=['运动项目'])


@router.get('', summary='运动项目列表')
def list_types(_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    return ok([dump(item) for item in sport_service.list_types(db)])


@router.post('', summary='新增运动项目')
def create_type(
    payload: SportTypeIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    sport_service.create_type(db, payload)
    return ok()


@router.put('/{type_id}', summary='修改运动项目')
def update_type(
    type_id: int,
    payload: SportTypeIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    sport_service.update_type(db, type_id, payload)
    return ok()


@router.delete('/{type_id}', summary='删除运动项目')
def delete_type(
    type_id: int,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    sport_service.delete_type(db, type_id)
    return ok()
