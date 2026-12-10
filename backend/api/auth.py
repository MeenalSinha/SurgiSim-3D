"""Authentication & token introspection endpoints (Phase 12 hardened)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

from core.database import get_user
from core.logging import get_logger
from core.security import create_access_token, decode_access_token, verify_password
from middleware.request_id import get_request_id

log = get_logger("surgisim.auth")
router = APIRouter(tags=["authentication"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/v1/token")


async def get_current_user_record(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        log.warning("auth.invalid_token", extra={"request_id": get_request_id()})
        raise credentials_exception
    username = payload.get("sub")
    if not isinstance(username, str) or not username:
        raise credentials_exception
    user = await get_user(username)
    if user is None or not user.get("is_active", False):
        raise credentials_exception
    return user


async def get_current_user(user: dict = Depends(get_current_user_record)) -> str:
    return str(user["username"])


@router.post("/token")
async def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends()):
    user = await get_user(form_data.username)
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        log.warning(
            "auth.login_failed",
            extra={"username": form_data.username, "request_id": get_request_id()},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.get("is_active", False):
        log.warning(
            "auth.account_inactive",
            extra={"username": form_data.username, "request_id": get_request_id()},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )
    access_token = create_access_token(
        data={"sub": user["username"], "role": user["role"]}
    )
    log.info(
        "auth.login_success",
        extra={"username": user["username"], "role": user["role"], "request_id": get_request_id()},
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": user["username"],
        "role": user["role"],
        "full_name": user.get("full_name", ""),
    }


@router.get("/auth/me")
async def auth_me(user: dict = Depends(get_current_user_record)):
    from core.rbac import permissions_for_role

    role, perms = permissions_for_role(str(user["role"]))
    return {
        "id": user["id"],
        "username": user["username"],
        "full_name": user.get("full_name", ""),
        "role": role.value,
        "permissions": sorted(p.value for p in perms),
    }
