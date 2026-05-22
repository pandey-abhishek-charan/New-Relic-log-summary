"""
Database module for managing SQLite connections and schema initialization.
Handles user registration and database operations.
"""

import sqlite3
from contextlib import contextmanager
from typing import Optional
import logging

logger = logging.getLogger(__name__)

DATABASE_PATH = "local_project.db"


def initialize_database() -> None:
    """
    Initialize the SQLite database and create the users table if it doesn't exist.
    Table structure: id (INTEGER PRIMARY KEY), name (TEXT), email (TEXT UNIQUE).
    """
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        logger.info("Database initialized successfully")
    except sqlite3.Error as e:
        logger.error(f"Database initialization error: {e}")
        raise
    finally:
        conn.close()


@contextmanager
def get_db_connection():
    """
    Context manager for database connections.
    Ensures connections are properly closed.
    """
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def register_user(name: str, email: str) -> Optional[dict]:
    """
    Register a new user in the database.
    
    Args:
        name: User's full name
        email: User's email address
        
    Returns:
        Dictionary with user data if successful, raises Exception on duplicate email.
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (name, email) VALUES (?, ?)",
                (name, email)
            )
            conn.commit()
            
            user_id = cursor.lastrowid
            logger.info(f"User registered successfully: {email}")
            return {"id": user_id, "name": name, "email": email}
            
    except sqlite3.IntegrityError as e:
        if "UNIQUE constraint failed" in str(e):
            raise ValueError(f"Email already exists: {email}")
        raise
    except sqlite3.Error as e:
        logger.error(f"Database error during registration: {e}")
        raise


def get_user_by_email(email: str) -> Optional[dict]:
    """
    Retrieve a user by email address.
    
    Args:
        email: User's email address
        
    Returns:
        Dictionary with user data or None if not found.
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, email FROM users WHERE email = ?", (email,))
            row = cursor.fetchone()
            return dict(row) if row else None
    except sqlite3.Error as e:
        logger.error(f"Database error retrieving user: {e}")
        raise
