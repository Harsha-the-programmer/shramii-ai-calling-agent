"""All PostgreSQL access goes through this file."""
import psycopg
from psycopg.rows import dict_row

from app.config import POSTGRES_URL, PROJECT_FOLDER

SQL_FOLDER = PROJECT_FOLDER / "db"


def connect():
    """Open a connection. Rows come back as dictionaries."""
    return psycopg.connect(POSTGRES_URL, row_factory=dict_row, connect_timeout=5)


def reset():
    """Recreate the tables and mock data. If any step fails, nothing changes."""
    with connect() as conn:
        conn.execute((SQL_FOLDER / "schema.sql").read_text())
        conn.execute((SQL_FOLDER / "seed.sql").read_text())


def get_tomorrow_schedule():
    with connect() as conn:
        return conn.execute((SQL_FOLDER / "tomorrow_schedule.sql").read_text()).fetchall()


def get_waiting_list():
    query = """
        SELECT c.name AS customer, w.appliance, COALESCE(s.label, 'any') AS preferred_slot, w.status
        FROM waiting_list w
        JOIN customers c ON c.id = w.customer_id
        LEFT JOIN slots s ON s.id = w.preferred_slot_id
        ORDER BY w.id
    """
    with connect() as conn:
        return conn.execute(query).fetchall()
