from dataclasses import dataclass

from fastapi import Header, HTTPException, status


@dataclass(frozen=True)
class AuthContext:
    workspace_id: str
    user_id: str
    actions: set[str]

    def require_workspace(self, workspace_id: str) -> None:
        if self.workspace_id != workspace_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="workspace mismatch")

    def require_action(self, action: str) -> None:
        if action not in self.actions:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"missing action: {action}")


def get_auth_context(
    x_workspace_id: str = Header(..., alias="X-Workspace-Id"),
    x_user_id: str = Header(..., alias="X-User-Id"),
    x_actions: str = Header("", alias="X-Actions"),
) -> AuthContext:
    actions = {item.strip() for item in x_actions.split(",") if item.strip()}
    return AuthContext(workspace_id=x_workspace_id, user_id=x_user_id, actions=actions)
