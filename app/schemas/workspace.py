from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200, pattern=r".*\S.*")


class WorkspaceUpdate(WorkspaceCreate):
    pass


class WorkspaceMemberCreate(BaseModel):
    user_id: int = Field(gt=0)


class WorkspaceMemberResponse(BaseModel):
    workspace_id: int
    user_id: int

    model_config = ConfigDict(from_attributes=True)


class WorkspaceResponse(BaseModel):
    id: int
    owner_id: int
    name: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)