from hashlib import sha256

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import _set_db_security_context, get_current_active_user
from app.db.session import get_db
from app.models.subscription import Subscription
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember


def active_agency(db: Session, owner_id: int, lock: bool = False) -> Subscription:
    query = db.query(Subscription).filter_by(user_id=owner_id)
    subscription = (query.with_for_update() if lock else query).first()
    if not subscription or subscription.tier != "agency" or subscription.status != "active":
        raise HTTPException(status_code=403, detail="An active agency subscription is required")
    return subscription


def accessible_workspace(db: Session, user_id: int, workspace_id: int) -> Workspace:
    member = db.query(WorkspaceMember.workspace_id).filter_by(user_id=user_id)
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.is_deleted.is_(False),
        (Workspace.owner_id == user_id) | Workspace.id.in_(member),
    ).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


def workspace_context(
    workspace_id: int | None = Header(default=None, alias="X-Workspace-ID", gt=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> tuple[int, int | None]:
    if workspace_id is None:
        db.info["workspace_id"] = None
        return current_user.id, None
    workspace = accessible_workspace(db, current_user.id, workspace_id)
    owner_id = workspace.owner_id
    _set_db_security_context(db, owner_id, False)
    active_agency(db, owner_id)
    db.info["workspace_id"] = workspace_id
    return owner_id, workspace_id


def scoped_request_id(request_id: str, workspace_id: int | None) -> str:
    if workspace_id is None:
        return request_id
    return sha256(f"workspace:{workspace_id}:{request_id}".encode()).hexdigest()