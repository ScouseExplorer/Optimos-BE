from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import _set_db_security_context, get_current_active_user
from app.db.session import get_db
from app.models.subscription import Subscription
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember
from app.schemas.workspace import (
    WorkspaceCreate, WorkspaceMemberCreate, WorkspaceMemberResponse, WorkspaceResponse, WorkspaceUpdate,
)
from app.services.workspace_service import active_agency

router = APIRouter(prefix="/api/workspaces", tags=["workspaces"])


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    user_id, is_admin = current_user.id, current_user.is_admin
    member = db.query(WorkspaceMember.workspace_id).filter_by(user_id=user_id)
    workspaces = db.query(Workspace).filter(
        Workspace.is_deleted.is_(False),
        (Workspace.owner_id == user_id) | Workspace.id.in_(member),
    ).order_by(Workspace.id).all()
    visible = []
    for workspace in workspaces:
        _set_db_security_context(db, workspace.owner_id, False)
        subscription = db.query(Subscription).filter_by(user_id=workspace.owner_id).first()
        if subscription and subscription.tier == "agency" and subscription.status == "active":
            visible.append(workspace)
        _set_db_security_context(db, user_id, is_admin)
    return visible


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    data: WorkspaceCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    active_agency(db, current_user.id, lock=True)
    count = db.query(Workspace).filter_by(owner_id=current_user.id, is_deleted=False).count()
    if count >= 5:
        raise HTTPException(status_code=409, detail="Workspace limit reached")
    workspace = Workspace(owner_id=current_user.id, name=data.name.strip())
    db.add(workspace)
    db.commit()
    db.refresh(workspace)
    return workspace


def owned_workspace(db: Session, user_id: int, workspace_id: int) -> Workspace:
    active_agency(db, user_id, lock=True)
    workspace = db.query(Workspace).filter_by(id=workspace_id, owner_id=user_id, is_deleted=False).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    workspace_id: int,
    data: WorkspaceUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    workspace = owned_workspace(db, current_user.id, workspace_id)
    workspace.name = data.name.strip()
    db.commit()
    db.refresh(workspace)
    return workspace


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(
    workspace_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    workspace = owned_workspace(db, current_user.id, workspace_id)
    workspace.is_deleted = True
    db.commit()


@router.post("/{workspace_id}/users", response_model=WorkspaceMemberResponse, status_code=status.HTTP_201_CREATED)
async def add_workspace_user(
    workspace_id: int,
    data: WorkspaceMemberCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    owner_id = current_user.id
    owned_workspace(db, owner_id, workspace_id)
    if data.user_id == owner_id:
        raise HTTPException(status_code=400, detail="The owner already has access")
    existing = db.query(WorkspaceMember).filter_by(workspace_id=workspace_id, user_id=data.user_id).first()
    if existing:
        return existing
    team = db.query(WorkspaceMember.user_id).join(Workspace).filter(
        Workspace.owner_id == owner_id, Workspace.is_deleted.is_(False)
    ).distinct()
    team_ids = {row[0] for row in team.all()}
    if data.user_id not in team_ids and len(team_ids) >= 2:
        raise HTTPException(status_code=409, detail="Team user limit reached")
    member = WorkspaceMember(workspace_id=workspace_id, owner_id=owner_id, user_id=data.user_id)
    db.add(member)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=404, detail="User not found")
    db.refresh(member)
    return member


@router.get("/{workspace_id}/users", response_model=list[WorkspaceMemberResponse])
async def list_workspace_users(
    workspace_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    owned_workspace(db, current_user.id, workspace_id)
    return db.query(WorkspaceMember).filter_by(workspace_id=workspace_id).order_by(WorkspaceMember.user_id).all()


@router.delete("/{workspace_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_workspace_user(
    workspace_id: int,
    user_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    owned_workspace(db, current_user.id, workspace_id)
    member = db.query(WorkspaceMember).filter_by(workspace_id=workspace_id, user_id=user_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Workspace user not found")
    db.delete(member)
    db.commit()