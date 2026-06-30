from fastapi import APIRouter, Depends, Header, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.auth import AuthContext, get_auth_context
from app.db.session import get_db
from app.schemas.approval import (
    ApprovalRequestListOut,
    ApprovalRequestOut,
    ApproveIn,
    CancelIn,
    CreateApprovalRequestIn,
    RejectIn,
)
from app.services import approvals
from app.services.idempotency import get_saved_response, save_response

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict[str, str]:
    from sqlalchemy import text
    db.execute(text("SELECT 1"))
    return {"status": "ready"}


@router.post(
    "/api/v1/workspaces/{workspace_id}/approval-requests",
    response_model=ApprovalRequestOut,
    status_code=status.HTTP_201_CREATED,
)
def create_approval_request(
    workspace_id: str,
    payload: CreateApprovalRequestIn,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:create")
    body = payload.model_dump(mode="json", by_alias=True)
    saved = get_saved_response(
        db,
        workspace_id=workspace_id,
        key=idempotency_key,
        method=request.method,
        path=request.url.path,
        body=body,
    )
    if saved:
        response.status_code = saved.status_code
        return saved.response_body

    item = approvals.create_request(db, workspace_id=workspace_id, actor_user_id=auth.user_id, data=payload)
    out = ApprovalRequestOut.model_validate(item).model_dump(mode="json", by_alias=True)
    save_response(
        db,
        workspace_id=workspace_id,
        key=idempotency_key,
        request=request,
        body=body,
        status_code=status.HTTP_201_CREATED,
        response_body=out,
    )
    db.commit()
    return out


@router.get("/api/v1/workspaces/{workspace_id}/approval-requests", response_model=ApprovalRequestListOut)
def list_approval_requests(
    workspace_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:read")
    items = approvals.list_requests(db, workspace_id=workspace_id, limit=limit, offset=offset)
    return {"items": items, "limit": limit, "offset": offset}


@router.get("/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}", response_model=ApprovalRequestOut)
def get_approval_request(
    workspace_id: str,
    request_id: str,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:read")
    return approvals.get_request_or_404(db, workspace_id=workspace_id, request_id=request_id)


@router.post("/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/approve", response_model=ApprovalRequestOut)
def approve(
    workspace_id: str,
    request_id: str,
    payload: ApproveIn,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:decide")
    item = approvals.get_request_or_404(db, workspace_id=workspace_id, request_id=request_id)
    item = approvals.approve_request(db, request=item, actor_user_id=auth.user_id, data=payload)
    db.commit()
    return item


@router.post("/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/reject", response_model=ApprovalRequestOut)
def reject(
    workspace_id: str,
    request_id: str,
    payload: RejectIn,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:decide")
    item = approvals.get_request_or_404(db, workspace_id=workspace_id, request_id=request_id)
    item = approvals.reject_request(db, request=item, actor_user_id=auth.user_id, data=payload)
    db.commit()
    return item


@router.post("/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/cancel", response_model=ApprovalRequestOut)
def cancel(
    workspace_id: str,
    request_id: str,
    payload: CancelIn,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:cancel")
    item = approvals.get_request_or_404(db, workspace_id=workspace_id, request_id=request_id)
    item = approvals.cancel_request(db, request=item, actor_user_id=auth.user_id, data=payload)
    db.commit()
    return item
