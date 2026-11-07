"""Searching the audit trail for the Audit screen. Writing stays in services/audit.py.

ID and bank numbers are masked and secrets hidden on the way out (FR-SEC-005): the screen shows that a value
changed without becoming another place to read it."""
import re
import uuid
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.core.config import settings
from app.models.audit import AuditEvent
from app.models.fund import Fund
from app.models.identity import User
from app.models.member import Member
from app.models.scheme import Scheme
from app.schemas.audit import AuditEventOut, AuditFilters, AuditPage

_SECRET = re.compile(r"password|token|secret|hash|otp", re.I)
_SENSITIVE = re.compile(r"account_n|national_id|id_number|passport|tpin", re.I)


def _masked(key: str, value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _masked(k, v) for k, v in value.items()}
    if isinstance(value, list):
        return [_masked(key, v) for v in value]
    if value is None or value == "":
        return value
    if _SECRET.search(key):
        return "••••"
    if _SENSITIVE.search(key):
        return f"••••{str(value)[-4:]}"
    return value


def _mask_values(values: dict | None) -> dict | None:
    return None if values is None else {k: _masked(k, v) for k, v in values.items()}


def _start_of(day: date) -> datetime:
    """Staff choose dates in business time; audit events are stored as instants."""
    return datetime.combine(day, time.min, tzinfo=ZoneInfo(settings.business_timezone))


def _ids(values: set[str]) -> list[uuid.UUID]:
    found = []
    for value in values:
        try:
            found.append(uuid.UUID(value))
        except ValueError:
            continue  # some records are keyed by name, e.g. a regulatory parameter
    return found


def _labels(db: Session, events: list[AuditEvent]) -> dict[tuple[str, str], str]:
    """What people recognise a record by, for the kinds looked up most."""
    wanted: dict[str, set[str]] = {}
    for event in events:
        wanted.setdefault(event.entity_type, set()).add(event.entity_id)
    labels: dict[tuple[str, str], str] = {}
    if wanted.get("user"):
        for row in db.execute(select(User).where(User.id.in_(_ids(wanted["user"])))).scalars():
            labels[("user", str(row.id))] = row.email
    if wanted.get("member"):
        for row in db.execute(select(Member).where(Member.id.in_(_ids(wanted["member"])))).scalars():
            labels[("member", str(row.id))] = row.full_name
    if wanted.get("fund"):
        for row in db.execute(select(Fund).where(Fund.id.in_(_ids(wanted["fund"])))).scalars():
            labels[("fund", str(row.id))] = row.code
    if wanted.get("scheme"):
        for row in db.execute(select(Scheme).where(Scheme.id.in_(_ids(wanted["scheme"])))).scalars():
            labels[("scheme", str(row.id))] = f"{row.code} {row.name}"
    return labels


def search(db: Session, *, person: str | None, entity_type: str | None, action: str | None, date_from: date | None,
           date_to: date | None, offset: int, limit: int) -> AuditPage:
    actor = aliased(User)
    target = aliased(User)
    # Outer joins: events with no signed-in actor, and events about something other than a user, must still show.
    query = (
        select(AuditEvent, actor)
        .outerjoin(actor, actor.id == AuditEvent.actor_user_id)
        .outerjoin(target, (AuditEvent.entity_type == "user") & (AuditEvent.entity_id == cast(target.id, String)))
    )
    if person and person.strip():
        like = f"%{person.strip().lower()}%"
        query = query.where(or_(func.lower(actor.email).like(like), func.lower(actor.full_name).like(like),
                                func.lower(target.email).like(like), func.lower(target.full_name).like(like)))
    if entity_type:
        query = query.where(AuditEvent.entity_type == entity_type)
    if action:
        query = query.where(AuditEvent.action == action)
    if date_from:
        query = query.where(AuditEvent.created_at >= _start_of(date_from))
    if date_to:
        query = query.where(AuditEvent.created_at < _start_of(date_to + timedelta(days=1)))
    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    rows = db.execute(query.order_by(AuditEvent.created_at.desc(), AuditEvent.id).offset(offset).limit(limit)).all()
    labels = _labels(db, [event for event, _ in rows])
    return AuditPage(total=total, items=[AuditEventOut(
        id=event.id, created_at=event.created_at, actor_name=who.full_name if who else None, actor_email=who.email if who else None,
        entity_type=event.entity_type, entity_id=event.entity_id, entity_label=labels.get((event.entity_type, event.entity_id)),
        action=event.action, before=_mask_values(event.before), after=_mask_values(event.after), ip_address=event.ip_address,
    ) for event, who in rows])


def filters(db: Session) -> AuditFilters:
    return AuditFilters(
        entity_types=list(db.execute(select(AuditEvent.entity_type).distinct().order_by(AuditEvent.entity_type)).scalars()),
        actions=list(db.execute(select(AuditEvent.action).distinct().order_by(AuditEvent.action)).scalars()),
    )
