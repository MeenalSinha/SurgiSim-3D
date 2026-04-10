import logging
from core.database import create_user, get_user
from core.security import get_password_hash

logger = logging.getLogger("surgisim.seeding")

async def seed_production_data():
    """Seed initial production data if not already present."""
    # Check for admin user
    if not await get_user("admin"):
        logger.info("Seeding initial admin user...")
        import os
        pwd = os.environ.get("INITIAL_ADMIN_PASSWORD", "surgisim_admin")
        hashed = get_password_hash(pwd)
        await create_user("admin", hashed, "System Administrator")
        logger.info("Admin user created.")
    else:
        logger.info("Seeding skipped: Admin user already exists.")
