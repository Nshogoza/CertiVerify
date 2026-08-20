from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models.enums import AuditAction


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None
    action: AuditAction
    entity_type: str | None
    entity_id: str | None
    audit_metadata: dict[str, Any] | None
    ip_address: str | None
    created_at: datetime
