from sqlalchemy import Boolean, Column, ForeignKey, ForeignKeyConstraint, Integer, String, UniqueConstraint

from app.db.base import Base
from app.db.mixins import AuditMixin


class Workspace(Base, AuditMixin):
    __tablename__ = "workspaces"
    __table_args__ = (UniqueConstraint("id", "owner_id"),)

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    is_deleted = Column(Boolean, nullable=False, default=False)


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"
    __table_args__ = (
        ForeignKeyConstraint(["workspace_id", "owner_id"], ["workspaces.id", "workspaces.owner_id"]),
        UniqueConstraint("workspace_id", "user_id"),
    )

    id = Column(Integer, primary_key=True)
    workspace_id = Column(Integer, nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)