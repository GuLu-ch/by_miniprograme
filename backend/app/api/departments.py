"""
api/departments.py —— 部门接口
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import DepartmentOut
from app.schemas.common import CamelModel, dump
from app.services import department_service

router = APIRouter(prefix='/departments', tags=['部门'])


class DepartmentIn(CamelModel):
    """部门入参"""

    name: str = Field(min_length=1, max_length=50)


@router.get('', summary='部门列表')
def list_departments(_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    rows = department_service.list_departments(db)
    return ok([dump(DepartmentOut(id=row.id, name=row.name)) for row in rows])


@router.post('', summary='新增部门')
def create_department(
    payload: DepartmentIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    department_id = department_service.create_department(db, payload.name)
    return ok({'id': department_id})


@router.put('/{department_id}', summary='修改部门')
def update_department(
    department_id: int,
    payload: DepartmentIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    department_service.update_department(db, department_id, payload.name)
    return ok()


@router.delete('/{department_id}', summary='删除部门')
def delete_department(
    department_id: int,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    department_service.delete_department(db, department_id)
    return ok()
