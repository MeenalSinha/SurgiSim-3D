"""Explicit, fail-safe administrator bootstrap provisioning (TD-001 resolved)."""
from __future__ import annotations

import argparse
import asyncio
import logging

from core.config import Settings, get_settings
from core.database import close_db, create_user, get_user, init_db
from core.security import get_password_hash

logger = logging.getLogger("surgisim.seeding")

_MIN_ADMIN_PASSWORD_LEN = 12


async def seed_production_data(settings: Settings | None = None) -> bool:
    """
    Bootstrap initial administrator ONLY when BOOTSTRAP_ADMIN_PASSWORD (>=12 chars)
    is explicitly provided and the admin account does not yet exist.
    Never falls back to hardcoded default credentials.
    """
    cfg = settings or get_settings()
    username = cfg.bootstrap_admin_username

    if await get_user(username):
        logger.info("Admin bootstrap skipped: administrator account already exists.")
        return False

    secret = cfg.bootstrap_admin_password
    if secret is None:
        logger.warning(
            "Initial administrator not provisioned: set BOOTSTRAP_ADMIN_PASSWORD (>=12 chars) "
            "or run 'python -m core.seeding --bootstrap' to provision initial admin."
        )
        return False

    raw_pwd = secret.get_secret_value()
    if len(raw_pwd) < _MIN_ADMIN_PASSWORD_LEN:
        raise ValueError(
            f"BOOTSTRAP_ADMIN_PASSWORD must be at least {_MIN_ADMIN_PASSWORD_LEN} characters."
        )

    hashed = get_password_hash(raw_pwd)
    try:
        await create_user(
            username=username,
            hashed_password=hashed,
            full_name="System Administrator",
            role="admin",
        )
    except Exception:
        # Handle concurrent bootstrap race idempotently if another worker inserted first
        if await get_user(username):
            logger.info("Admin bootstrap skipped after concurrent insert.")
            return False
        raise
    logger.info("Initial administrator account provisioned via explicit bootstrap secret.")
    return True


async def _cli_bootstrap() -> None:
    cfg = get_settings()
    await init_db(settings=cfg, run_migrations=True)
    try:
        created = await seed_production_data(cfg)
        if not created and not await get_user(cfg.bootstrap_admin_username):
            raise RuntimeError(
                "BOOTSTRAP_ADMIN_PASSWORD environment variable (>=12 chars) is required for bootstrap."
            )
    finally:
        await close_db()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SurgiSim-RT Administrator Provisioning")
    parser.add_argument("--bootstrap", action="store_true", help="Provision initial admin from BOOTSTRAP_ADMIN_PASSWORD")
    args = parser.parse_args()
    if args.bootstrap:
        asyncio.run(_cli_bootstrap())
