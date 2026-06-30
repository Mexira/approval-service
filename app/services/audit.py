from sqlalchemy.orm import Session

from app.core.sanitizer import sanitize_value
from app.db.models import ApprovalRequest, AuditAction, AuditLog


def snapshot(request: ApprovalRequest) -> dict:
    return sanitize_value(
        {
            "id": request.id,
            "status": request.status.value,
            "decidedBy": request.decided_by,
            "decisionComment": request.decision_comment,
            "decisionReason": request.decision_reason,
        }
    )


def add_audit_log(
    db: Session,
    *,
    request: ApprovalRequest,
    actor_user_id: str,
    action: AuditAction,
    before: dict | None,
    after: dict | None,
) -> None:
    db.add(
        AuditLog(
            workspace_id=request.workspace_id,
            request_id=request.id,
            actor_user_id=actor_user_id,
            action=action,
            before=sanitize_value(before),
            after=sanitize_value(after),
        )
    )
