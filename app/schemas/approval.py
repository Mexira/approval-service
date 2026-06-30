from datetime import datetime

from pydantic import BaseModel, Field

from app.db.models import ApprovalStatus, SourceType


class CreateApprovalRequestIn(BaseModel):
    source_type: SourceType = Field(alias="sourceType")
    source_id: str = Field(min_length=1, max_length=255, alias="sourceId")
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    reviewer_user_ids: list[str] = Field(default_factory=list, alias="reviewerUserIds")

    model_config = {"populate_by_name": True}


class ApproveIn(BaseModel):
    comment: str | None = Field(default=None, max_length=5000)


class RejectIn(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)


class CancelIn(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)


class ApprovalRequestOut(BaseModel):
    id: str
    workspace_id: str = Field(alias="workspaceId")
    source_type: SourceType = Field(alias="sourceType")
    source_id: str = Field(alias="sourceId")
    title: str
    description: str | None
    reviewer_user_ids: list[str] = Field(alias="reviewerUserIds")
    status: ApprovalStatus
    created_by: str = Field(alias="createdBy")
    decided_by: str | None = Field(alias="decidedBy")
    decision_comment: str | None = Field(alias="decisionComment")
    decision_reason: str | None = Field(alias="decisionReason")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    decided_at: datetime | None = Field(alias="decidedAt")

    model_config = {"from_attributes": True, "populate_by_name": True}


class ApprovalRequestListOut(BaseModel):
    items: list[ApprovalRequestOut]
    limit: int
    offset: int
