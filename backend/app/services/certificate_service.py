"""
certificate_service.py —— 从业证书
"""

import logging

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.checkin import Certificate
from app.models.enums import ReviewStatus
from app.models.user import User
from app.schemas.checkin import CertificateIn, CertificateOut
from app.utils.date_utils import now_cn
from app.utils.images import dump_images, load_images, validate_owned_images

logger = logging.getLogger(__name__)


def _out(certificate: Certificate, user_name: str | None = None) -> CertificateOut:
    return CertificateOut(
        id=certificate.id,
        certificate_name=certificate.certificate_name,
        image_urls=load_images(certificate.image_urls, certificate.image_url),
        issued_date=certificate.issued_date,
        issuer=certificate.issuer,
        status=certificate.status,
        reject_reason=certificate.reject_reason,
        user_name=user_name,
        created_at=certificate.created_at,
    )


def create(db: Session, user: User, payload: CertificateIn) -> None:
    """提交证书"""
    validate_owned_images(db, user, payload.image_urls)
    db.add(
        Certificate(
            user_id=user.id,
            certificate_name=payload.certificate_name,
            image_url=payload.image_urls[0],
            image_urls=dump_images(payload.image_urls),
            issued_date=payload.issued_date,
            issuer=payload.issuer,
            status=ReviewStatus.PENDING,
        )
    )
    db.commit()
    logger.info('提交证书 user_id=%s name=%s', user.id, payload.certificate_name)


def mine(db: Session, user: User) -> list[CertificateOut]:
    """我的证书"""
    rows = (
        db.query(Certificate)
        .filter(Certificate.user_id == user.id)
        .order_by(Certificate.created_at.desc())
        .all()
    )
    return [_out(row) for row in rows]


def list_for_review(
    db: Session, status: str | None, page: int, page_size: int
) -> tuple[int, list[CertificateOut]]:
    """后台证书审核列表"""
    query = db.query(Certificate, User.name).join(User, Certificate.user_id == User.id)
    if status:
        query = query.filter(Certificate.status == status)
    query = query.order_by(Certificate.created_at.desc())
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    return total, [_out(certificate, name) for certificate, name in rows]


def review(
    db: Session,
    certificate_id: int,
    status: str,
    reject_reason: str | None,
    reviewer_id: int,
) -> None:
    """审核证书；已审核记录不允许重复覆盖"""
    certificate = db.get(Certificate, certificate_id)
    if not certificate:
        raise not_found('证书不存在')
    if certificate.status != ReviewStatus.PENDING:
        raise bad_request(2001, '该证书已审核，不能重复审核')
    certificate.status = status
    certificate.reject_reason = reject_reason if status == ReviewStatus.REJECTED else None
    certificate.reviewed_by = reviewer_id
    certificate.reviewed_at = now_cn()
    logger.info('审核证书 id=%s status=%s reviewer=%s', certificate_id, status, reviewer_id)
    db.commit()
