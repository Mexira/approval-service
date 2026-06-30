from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ApprovalRequest, ApprovalStatus, AuditAction
from app.schemas.approval import ApproveIn, CancelIn, CreateApprovalRequestIn, RejectIn
from app.services.audit import add_audit_log, snapshot
from app.services.events import add_outbox_event


def get_request_or_404(db: Session, *, workspace_id: str, request_id: str) -> ApprovalRequest:
    request = db.scalar(
        select(ApprovalRequest).where(
            ApprovalRequest.id == request_id,
            ApprovalRequest.workspace_id == workspace_id,
        )
    )
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="approval request not found")
    return request


def create_request(
    db: Session, *, workspace_id: str, actor_user_id: str, data: CreateApprovalRequestIn
) -> ApprovalRequest:
    request = ApprovalRequest(
        workspace_id=workspace_id,
        source_type=data.source_type,
        source_id=data.source_id,
        title=data.title,
        description=data.description,
        reviewer_user_ids=data.reviewer_user_ids,
        created_by=actor_user_id,
    )
    db.add(request)
    db.flush()
    add_audit_log(
        db,
        request=request,
        actor_user_id=actor_user_id,
        action=AuditAction.created,
        before=None,
        after=snapshot(request),
    )
    add_outbox_event(db, "approval_request.created", request)
    return request


def list_requests(db: Session, *, workspace_id: str, limit: int, offset: int) -> list[ApprovalRequest]:
    return list(
        db.scalars(
            select(ApprovalRequest)
            .where(ApprovalRequest.workspace_id == workspace_id)
            .order_by(ApprovalRequest.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    )


def _ensure_pending(request: ApprovalRequest) -> None:
    if request.status != ApprovalStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"approval request already finalized as {request.status.value}",
        )


def approve_request(db: Session, *, request: ApprovalRequest, actor_user_id: str, data: ApproveIn) -> ApprovalRequest:
    _ensure_pending(request)
    before = snapshot(request)
    request.status = ApprovalStatus.approved
    request.decided_by = actor_user_id
    request.decision_comment = data.comment
    request.decided_at = datetime.now(timezone.utc)
    db.flush()
    add_audit_log(
        db,
        request=request,
        actor_user_id=actor_user_id,
        action=AuditAction.approved,
        before=before,
        after=snapshot(request),
    )
    add_outbox_event(db, "approval_request.approved", request)
    return request


def reject_request(db: Session, *, request: ApprovalRequest, actor_user_id: str, data: RejectIn) -> ApprovalRequest:
    _ensure_pending(request)
    before = snapshot(request)
    request.status = ApprovalStatus.rejected
    request.decided_by = actor_user_id
    request.decision_reason = data.reason
    request.decided_at = datetime.now(timezone.utc)
    db.flush()
    add_audit_log(
        db,
        request=request,
        actor_user_id=actor_user_id,
        action=AuditAction.rejected,
        before=before,
        after=snapshot(request),
    )
    add_outbox_event(db, "approval_request.rejected", request)
    return request


def cancel_request(db: Session, *, request: ApprovalRequest, actor_user_id: str, data: CancelIn) -> ApprovalRequest:
    _ensure_pending(request)
    before = snapshot(request)
    request.status = ApprovalStatus.cancelled
    request.decided_by = actor_user_id
    request.decision_reason = data.reason
    request.decided_at = datetime.now(timezone.utc)
    db.flush()
    add_audit_log(
        db,
        request=request,
        actor_user_id=actor_user_id,
        action=AuditAction.cancelled,
        before=before,
        after=snapshot(request),
    )
    add_outbox_event(db, "approval_request.cancelled", request)
    return request
