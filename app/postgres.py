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


# ---------- Calls and customers ----------

def get_tomorrow_visits():
    """The visits to call, with customer and booked slot."""
    query = """
        SELECT v.id AS visit_id, c.id AS customer_id, c.name AS customer, v.appliance, s.label AS slot
        FROM visits v
        JOIN customers c ON c.id = v.customer_id
        JOIN schedule sc ON sc.visit_id = v.id AND sc.active
        JOIN slots s     ON s.id = sc.slot_id
        WHERE v.visit_date = CURRENT_DATE + 1
        ORDER BY v.id
    """
    with connect() as conn:
        return conn.execute(query).fetchall()


def is_do_not_call(customer_id):
    with connect() as conn:
        row = conn.execute("SELECT do_not_call FROM customers WHERE id = %s", [customer_id]).fetchone()
        return row["do_not_call"]


def set_do_not_call(customer_id):
    with connect() as conn:
        conn.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", [customer_id])


def save_call_response(visit_id, attempt, key_pressed, outcome):
    with connect() as conn:
        conn.execute(
            "INSERT INTO call_responses (visit_id, attempt, key_pressed, outcome) VALUES (%s, %s, %s, %s)",
            [visit_id, attempt, key_pressed, outcome],
        )


def set_visit_status(visit_id, status):
    with connect() as conn:
        conn.execute("UPDATE visits SET status = %s WHERE id = %s", [status, visit_id])


def save_decision(visit_id, status, reason):
    """Save the final status, and show the reason in the schedule if the visit has a place."""
    with connect() as conn:
        conn.execute("UPDATE visits SET status = %s WHERE id = %s", [status, visit_id])
        conn.execute("UPDATE schedule SET reason = %s WHERE visit_id = %s AND active", [reason, visit_id])


def save_details(visit_id, problem, landmark):
    """Save new details. A null value does not erase what we already know."""
    with connect() as conn:
        conn.execute(
            "UPDATE visits SET problem = COALESCE(%s, problem), landmark = COALESCE(%s, landmark) WHERE id = %s",
            [problem, landmark, visit_id],
        )


# ---------- Slots ----------

class SlotFullError(Exception):
    """Every technician is already booked in this slot."""


def get_free_slots():
    """Labels of tomorrow's slots that have at least one free technician."""
    query = """
        SELECT s.label FROM slots s
        WHERE (SELECT COUNT(*) FROM schedule sc
               WHERE sc.slot_id = s.id AND sc.active AND sc.visit_date = CURRENT_DATE + 1)
            < (SELECT COUNT(*) FROM technicians)
        ORDER BY s.start_time
    """
    with connect() as conn:
        return [row["label"] for row in conn.execute(query)]


def release_slot(visit_id, reason):
    """Free the visit's place. The row stays as history, but no longer counts as booked."""
    with connect() as conn:
        conn.execute("UPDATE schedule SET active = FALSE, reason = %s WHERE visit_id = %s AND active", [reason, visit_id])


def _insert_booking(conn, visit_id, technician_id, slot_id, reason):
    """Try to book one place. Returns False if somebody else already has it."""
    try:
        with conn.transaction():     # a failed insert only undoes this small step
            conn.execute(
                "INSERT INTO schedule (visit_id, technician_id, visit_date, slot_id, reason) "
                "VALUES (%s, %s, CURRENT_DATE + 1, %s, %s)",
                [visit_id, technician_id, slot_id, reason],
            )
        return True
    except psycopg.errors.UniqueViolation:
        return False


def move_visit(visit_id, slot_label, reason):
    """Move a visit to another slot. If the slot is full, the old booking is kept."""
    with connect() as conn:          # everything here succeeds together or not at all
        slot_id = conn.execute("SELECT id FROM slots WHERE label = %s", [slot_label]).fetchone()["id"]
        conn.execute(
            "UPDATE schedule SET active = FALSE, reason = %s WHERE visit_id = %s AND active",
            [f"Moved to {slot_label}", visit_id],
        )
        for technician in conn.execute("SELECT id FROM technicians ORDER BY id").fetchall():
            if _insert_booking(conn, visit_id, technician["id"], slot_id, reason):
                return
        raise SlotFullError(f"{slot_label} is full")


# ---------- Waiting list ----------

def get_freed_places():
    """Places that were booked and then freed. A held place is still active, so it is not here."""
    query = """
        SELECT DISTINCT sc.technician_id, t.name AS technician, sc.slot_id, s.label AS slot
        FROM schedule sc
        JOIN technicians t ON t.id = sc.technician_id
        JOIN slots s       ON s.id = sc.slot_id
        WHERE NOT sc.active AND sc.visit_date = CURRENT_DATE + 1
          AND NOT EXISTS (SELECT 1 FROM schedule taken
                          WHERE taken.active AND taken.technician_id = sc.technician_id
                            AND taken.visit_date = sc.visit_date AND taken.slot_id = sc.slot_id)
        ORDER BY sc.slot_id, sc.technician_id
    """
    with connect() as conn:
        return conn.execute(query).fetchall()


def get_waiting_customers():
    """Customers still waiting, first come first served."""
    query = """
        SELECT w.id AS waiting_id, w.customer_id, c.name AS customer, w.appliance, s.label AS preferred_slot
        FROM waiting_list w
        JOIN customers c ON c.id = w.customer_id
        LEFT JOIN slots s ON s.id = w.preferred_slot_id
        WHERE w.status = 'waiting' AND NOT c.do_not_call
        ORDER BY w.id
    """
    with connect() as conn:
        return conn.execute(query).fetchall()


def assign_waiting_customer(waiting, place, reason):
    """Create a visit for a waiting customer in a freed place. Returns the visit id, or None if taken."""
    with connect() as conn:
        visit_id = conn.execute(
            "INSERT INTO visits (customer_id, visit_date, appliance, status) "
            "VALUES (%s, CURRENT_DATE + 1, %s, 'needs_confirmation') RETURNING id",
            [waiting["customer_id"], waiting["appliance"]],
        ).fetchone()["id"]
        if not _insert_booking(conn, visit_id, place["technician_id"], place["slot_id"], reason):
            conn.rollback()
            return None
        conn.execute("UPDATE waiting_list SET status = 'assigned' WHERE id = %s", [waiting["waiting_id"]])
        return visit_id


# ---------- For the web page ----------

def get_visit_overview():
    """All of tomorrow's visits, including the ones that lost their slot."""
    query = """
        SELECT v.id AS visit_id, c.name AS customer, v.appliance, v.status, c.do_not_call, s.label AS slot
        FROM visits v
        JOIN customers c      ON c.id = v.customer_id
        LEFT JOIN schedule sc ON sc.visit_id = v.id AND sc.active
        LEFT JOIN slots s     ON s.id = sc.slot_id
        WHERE v.visit_date = CURRENT_DATE + 1
        ORDER BY v.id
    """
    with connect() as conn:
        return conn.execute(query).fetchall()


def get_technician_names():
    with connect() as conn:
        return [row["name"] for row in conn.execute("SELECT name FROM technicians ORDER BY name")]
