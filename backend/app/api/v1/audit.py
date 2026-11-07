"""Reading the audit trail (FR-SEC-003): administrators and auditors, all funds, read-only."""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.identity import User, UserRole
from app.schemas.audit import AuditFilters, AuditPage
from app.services import audit_trail

router = APIRouter(prefix="/audit", tags=["audit"])

admin_or_auditor = require_roles(UserRole.admin, UserRole.auditor)


@router.get("", response_model=AuditPage)
def search_audit(
    person: str | None = None,
    entity_type: str | None = None,
    action: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(admin_or_auditor),
) -> AuditPage:
    return audit_trail.search(db, person=person, entity_type=entity_type, action=action, date_from=date_from, date_to=date_to,
                              offset=offset, limit=limit)


@router.get("/filters", response_model=AuditFilters)
def audit_filters(db: Session = Depends(get_db), _: User = Depends(admin_or_auditor)) -> AuditFilters:
    return audit_trail.filters(db)
