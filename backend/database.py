"""Database connection pool, readiness wait loop, and schema safety net."""

import logging
import os
import time
import mysql.connector
from mysql.connector import Error, pooling

logger = logging.getLogger(__name__)

_pool = None


def get_db_config():
    """Read MySQL connection settings from environment variables."""
    return {
        "host": os.environ.get("DB_HOST", "database"),
        "port": int(os.environ.get("DB_PORT", "3306")),
        "user": os.environ.get("DB_USER", "student_user"),
        "password": os.environ.get("DB_PASSWORD", ""),
        "database": os.environ.get("DB_NAME", "student_db"),
    }


def wait_for_db(max_retries=15, delay_seconds=2):
    """Wait until MySQL accepts connections, handling startup race conditions."""
    config = get_db_config()
    for attempt in range(1, max_retries + 1):
        try:
            conn = mysql.connector.connect(
                host=config["host"],
                port=config["port"],
                user=config["user"],
                password=config["password"],
                database=config["database"],
                connection_timeout=5,
            )
            conn.close()
            logger.info("Successfully connected to MySQL at %s:%s", config["host"], config["port"])
            return True
        except Error as exc:
            logger.warning(
                "MySQL not ready (attempt %d/%d): %s", attempt, max_retries, exc
            )
            time.sleep(delay_seconds)
    raise RuntimeError("Could not connect to MySQL after %d attempts" % max_retries)


def init_pool():
    """Initialize the MySQL connection pool once."""
    global _pool
    if _pool is not None:
        return _pool

    config = get_db_config()
    _pool = pooling.MySQLConnectionPool(
        pool_name="student_pool",
        pool_size=5,
        pool_reset_session=True,
        **config,
    )
    return _pool


def get_connection():
    """Borrow a connection from the pool, lazily initializing if needed."""
    pool = init_pool()
    return pool.get_connection()


def ensure_schema():
    """Create the students table if it does not yet exist."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id VARCHAR(20) NOT NULL UNIQUE,
                full_name VARCHAR(100) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                department VARCHAR(80) NOT NULL,
                year TINYINT UNSIGNED NOT NULL,
                phone_number VARCHAR(20) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT chk_student_year CHECK (year BETWEEN 1 AND 6)
            )
            """
        )
        conn.commit()
        cursor.close()
    finally:
        conn.close()


def check_db_health():
    """Verify the database responds to a lightweight ping query."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        return True
    finally:
        conn.close()
