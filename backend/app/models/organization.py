from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.certificate import Certificate
    from app.models.user import User


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        # Named explicitly (matches the Alembic migration's `use_alter`-style
        # deferred FK) so SQLAlchemy can `DROP CONSTRAINT` to break the
        # organizations<->users circular FK when dropping tables (as the test
        # suite does) instead of failing with CircularDependencyError.
        ForeignKey("users.id", ondelete="SET NULL", name="fk_organizations_created_by_users", use_alter=True),
        nullable=True,
    )

    members: Mapped[list[User]] = relationship(
        "User", back_populates="organization", foreign_keys="User.organization_id"
    )
    certificates: Mapped[list[Certificate]] = relationship("Certificate", back_populates="organization")
