"""Centralized Role-Based Access Control (RBAC) policy and dependencies."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable

from fastapi import Depends, HTTPException, status

from api.auth import get_current_user_record


class Role(str, Enum):
    ADMIN = "admin"
    RESEARCHER = "researcher"
    AUDITOR = "auditor"


class Permission(str, Enum):
    USER_MANAGE = "user:manage"
    SYSTEM_DIAGNOSTICS = "system:diagnostics"
    SESSION_CREATE = "session:create"
    SESSION_READ = "session:read"
    SESSION_DELETE = "session:delete"
    SIMULATE_EXECUTE = "simulate:execute"
    AUDIT_READ = "audit:read"
    REPORT_EXPORT = "report:export"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.ADMIN: frozenset(Permission),
    Role.RESEARCHER: frozenset({
        Permission.SESSION_CREATE,
        Permission.SESSION_READ,
        Permission.SESSION_DELETE,
        Permission.SIMULATE_EXECUTE,
        Permission.AUDIT_READ,
        Permission.REPORT_EXPORT,
    }),
    Role.AUDITOR: frozenset({
        Permission.SESSION_READ,
        Permission.AUDIT_READ,
        Permission.REPORT_EXPORT,
        Permission.SYSTEM_DIAGNOSTICS,
    }),
}


@dataclass(frozen=True)
class UserContext:
    user_id: str
    username: str
    role: Role
    full_name: str = ""
    permissions: frozenset[Permission] = frozenset()

    def has_permission(self, perm: Permission) -> bool:
        return perm in self.permissions


def permissions_for_role(role_str: str) -> tuple[Role, frozenset[Permission]]:
    try:
        role = Role(role_str.lower())
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unsupported user role",
        ) from exc
    return role, ROLE_PERMISSIONS[role]


def require_permission(perm: Permission) -> Callable[..., UserContext]:
    """FastAPI dependency enforcing RBAC permission membership."""

    async def _dependency(
        user_record: dict = Depends(get_current_user_record),
    ) -> UserContext:
        if not user_record.get("is_active", False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated",
            )
        role, perms = permissions_for_role(str(user_record.get("role", "")))
        ctx = UserContext(
            user_id=str(user_record["id"]),
            username=str(user_record["username"]),
            role=role,
            full_name=str(user_record.get("full_name", "")),
            permissions=perms,
        )
        if not ctx.has_permission(perm):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: requires {perm.value}",
            )
        return ctx

    return _dependency
