from sqlalchemy.orm import Session

from app.core.sanitizer import sanitize_value
from app.db.models import ApprovalRequest, OutboxEvent


def add_outbox_event(db: Session, event_type: str, request: ApprovalRequest) -> None:
    payload = sanitize_value(
        {
            "requestId": request.id,
            "workspaceId": request.workspace_id,
            "sourceType": request.source_type.value,
            "sourceId": request.source_id,
            "title": request.title,
            "status": request.status.value,
            "reviewerUserIds": request.reviewer_user_ids,
        }
    )
    db.add(
        OutboxEvent(
            workspace_id=request.workspace_id,
            aggregate_type="approval_request",
            aggregate_id=request.id,
            event_type=event_type,
            payload=payload,
        )
    )
