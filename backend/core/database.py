import aiosqlite
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Optional

DB_PATH = os.environ.get("DB_PATH", "surgisim.db")

@asynccontextmanager
async def get_db():
    conn = await aiosqlite.connect(DB_PATH)
    conn.row_factory = aiosqlite.Row
    try:
        yield conn
    finally:
        await conn.close()

async def init_db():
    async with get_db() as conn:
        # User storage
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                hashed_password TEXT,
                full_name TEXT,
                created_at TIMESTAMP
            )
        """)
        
        # Session storage
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                data TEXT,
                updated_at TIMESTAMP
            )
        """)
        
        # Audit log persistence
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_entries (
                entry_id TEXT PRIMARY KEY,
                session_id TEXT,
                timestamp TEXT,
                action_number INTEGER,
                data TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions (session_id)
            )
        """)
        
        await conn.commit()

async def save_session(session_id: str, data: dict):
    async with get_db() as conn:
        await conn.execute(
            "INSERT OR REPLACE INTO sessions (session_id, data, updated_at) VALUES (?, ?, ?)",
            (session_id, json.dumps(data), datetime.utcnow().isoformat())
        )
        await conn.commit()

async def load_session(session_id: str) -> Optional[dict]:
    async with get_db() as conn:
        cursor = await conn.execute("SELECT data FROM sessions WHERE session_id = ?", (session_id,))
        row = await cursor.fetchone()
        return json.loads(row["data"]) if row else None

async def save_audit_entry(entry: dict):
    async with get_db() as conn:
        await conn.execute(
            "INSERT OR REPLACE INTO audit_entries (entry_id, session_id, timestamp, action_number, data) VALUES (?, ?, ?, ?, ?)",
            (entry["entry_id"], entry["session_id"], entry["timestamp"], entry["action_number"], json.dumps(entry))
        )
        await conn.commit()

async def create_user(username: str, hashed_password: str, full_name: str = ""):
    async with get_db() as conn:
        await conn.execute(
            "INSERT OR REPLACE INTO users (username, hashed_password, full_name, created_at) VALUES (?, ?, ?, ?)",
            (username, hashed_password, full_name, datetime.utcnow().isoformat())
        )
        await conn.commit()

async def get_user(username: str) -> Optional[dict]:
    async with get_db() as conn:
        cursor = await conn.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = await cursor.fetchone()
        return dict(row) if row else None
