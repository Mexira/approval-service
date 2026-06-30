import hashlib
import json

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db.models import IdempotencyKey


def request_hash(body: dict) -> str:
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get_saved_response(
    db: Session, *, workspace_id: str, key: str | None, method: str, path: str, body: dict
) -> IdempotencyKey | None:
    if not key:
        return None
    saved = (
        db.query(IdempotencyKey)
        .filter_by(workspace_id=workspace_id, key=key, method=method, path=path)
        .one_or_none()
    )
    if saved and saved.request_hash != request_hash(body):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="idempotency key reused with different request body",
        )
    return saved


def save_response(
    db: Session,
    *,
    workspace_id: str,
    key: str | None,
    request: Request,
    body: dict,
    status_code: int,
    response_body: dict,
) -> None:
    if not key:
        return
    db.add(
        IdempotencyKey(
            workspace_id=workspace_id,
            key=key,
            method=request.method,
            path=request.url.path,
            request_hash=request_hash(body),
            status_code=status_code,
            response_body=response_body,
        )
    )
