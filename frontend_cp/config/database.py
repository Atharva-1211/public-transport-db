"""
Database Connection & Query Execution Manager
Intelligent Public Transport Management System

Handles MySQL connection pooling, parameterized query execution,
transaction management, and graceful error handling.
"""

import os
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Tuple
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "transport_app")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "public_transport_db")
DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "5"))

_pool = None


def get_db_config() -> Dict[str, Any]:
    """Returns safe connection configuration dictionary (without revealing password in logs)."""
    return {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "database": DB_NAME,
        "pool_name": "transit_pool",
        "pool_size": DB_POOL_SIZE,
        "autocommit": False,
        "charset": "utf8mb4",
        "use_unicode": True,
    }


def get_connection_status() -> Tuple[bool, str]:
    """
    Tests database connectivity without crashing.
    Returns: (is_connected: bool, message: str)
    """
    try:
        import mysql.connector
        from mysql.connector import Error

        conn = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            connection_timeout=3,
        )
        if conn.is_connected():
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            conn.close()
            return True, f"Connected to MySQL database '{DB_NAME}' at {DB_HOST}:{DB_PORT}."
    except ImportError:
        return False, "mysql-connector-python is not installed. Run 'pip install -r requirements.txt'."
    except Exception as err:
        return False, f"Could not connect to MySQL server: {err}"

    return False, "Database connection could not be established."


@contextmanager
def get_connection():
    """Context manager yielding an active MySQL database connection."""
    import mysql.connector
    from mysql.connector import Error

    conn = None
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            connection_timeout=5,
            autocommit=False,
            charset="utf8mb4",
        )
        yield conn
    except Exception as err:
        if conn and conn.is_connected():
            conn.rollback()
        raise err
    finally:
        if conn and conn.is_connected():
            conn.close()


def execute_query(
    sql: str, params: Optional[Tuple[Any, ...]] = None, dictionary: bool = True
) -> List[Dict[str, Any]]:
    """
    Executes a SELECT query with parameterized inputs and returns a list of dictionaries.
    """
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=dictionary)
        try:
            cursor.execute(sql, params or ())
            results = cursor.fetchall()
            return results
        finally:
            cursor.close()


def execute_scalar(sql: str, params: Optional[Tuple[Any, ...]] = None) -> Any:
    """Executes a query and returns the single scalar value of the first column of the first row."""
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params or ())
            row = cursor.fetchone()
            return row[0] if row else None
        finally:
            cursor.close()


def execute_dml(sql: str, params: Optional[Tuple[Any, ...]] = None) -> int:
    """
    Executes an INSERT, UPDATE, or DELETE query and commits the transaction.
    Returns: lastrowid (for INSERT) or rowcount (for UPDATE/DELETE).
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params or ())
            conn.commit()
            return cursor.lastrowid if cursor.lastrowid else cursor.rowcount
        except Exception as err:
            conn.rollback()
            raise err
        finally:
            cursor.close()


def call_procedure(proc_name: str, args: Tuple[Any, ...]) -> List[List[Dict[str, Any]]]:
    """Calls a stored procedure and returns all result sets."""
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.callproc(proc_name, args)
            results = []
            for result_set in cursor.stored_results():
                results.append(result_set.fetchall())
            return results
        finally:
            cursor.close()
