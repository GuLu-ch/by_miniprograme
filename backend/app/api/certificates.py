"""
api/certificates.py —— 从业证书
对应 doc/API接口文档.md 第 6.15–6.18 节。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.checkin import CertificateIn, ReviewIn
from app.schemas.common import dump
from app.services import certificate_service

router = APIRouter(prefix='/certificates', tags=['从业证书'])


@router.post('', summary='提交证书')
def create_certificate(
    payload: CertificateIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    certificate_service.create(db, user, payload)
    return ok()


@router.get('/mine', summary='我的证书')
def my_certificates(
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in certificate_service.mine(db, user)])


@router.get('', summary='证书审核列表')
def list_certificates(
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = certificate_service.list_for_review(db, status, page, page_size)
    return ok({'total': total, 'list': [dump(item) for item in items]})


@router.put('/{certificate_id}/review', summary='审核证书')
def review_certificate(
    certificate_id: int,
    payload: ReviewIn,
    user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    certificate_service.review(db, certificate_id, payload.status, payload.reject_reason, user.id)
    return ok()
