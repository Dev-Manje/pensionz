import uuid
from datetime import datetime

from pydantic import BaseModel


class AuditEventOut(BaseModel):
    id: uuid.UUID
    created_at: datetime
    actor_name: str | None = None  # None: the system, or nobody signed in (e.g. a lockout)
    actor_email: str | None = None
    entity_type: str
    entity_id: str
    entity_label: str | None = None
    action: str
    before: dict | None = None
    after: dict | None = None
    ip_address: str | None = None


class AuditPage(BaseModel):
    items: list[AuditEventOut]
    total: int


class AuditFilters(BaseModel):
    entity_types: list[str]
    actions: list[str]
