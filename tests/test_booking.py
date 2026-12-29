"""Double booking, held slots and the waiting list."""
from threading import Barrier, Thread

import psycopg
import pytest

from app import postgres
from app.decision_agent import fill_from_waiting_list


def count_active(slot):
    with postgres.connect() as conn:
        return conn.execute(
            "SELECT COUNT(*) AS n FROM schedule sc JOIN slots s ON s.id = sc.slot_id WHERE sc.active AND s.label = %s",
            [slot],
        ).fetchone()["n"]


def test_database_refuses_a_double_booking():
    with pytest.raises(psycopg.errors.UniqueViolation), postgres.connect() as conn:
        conn.execute("UPDATE schedule SET active = FALSE WHERE visit_id = 2")
        conn.execute(
            "INSERT INTO schedule (visit_id, technician_id, visit_date, slot_id, reason) "
            "VALUES (2, 1, CURRENT_DATE + 1, 1, 'same place as visit 1')"
        )


def test_two_bookings_at_the_same_time_only_one_wins():
    """2-4 has one free place. Visits 1 and 2 both try to take it at the same moment."""
    start_together = Barrier(2)
    results = {}

    def try_to_move(visit_id):
        start_together.wait()
        try:
            postgres.move_visit(visit_id, "2-4", "race test")
            results[visit_id] = "booked"
        except postgres.SlotFullError:
            results[visit_id] = "full"

    threads = [Thread(target=try_to_move, args=[visit_id]) for visit_id in (1, 2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    assert sorted(results.values()) == ["booked", "full"]
    assert count_active("2-4") == 3      # three technicians, three bookings
    assert count_active("9-11") == 2     # the loser kept the old place


def test_waiting_list_gets_only_freed_slots():
    postgres.set_visit_status(5, "needs_human")          # held: its place stays active
    postgres.release_slot(3, "cancelled")                # frees 9-11
    results = {row["customer"]: row["result"] for row in fill_from_waiting_list()}
    # Two places were never booked, but only the one freed place is filled.
    assert results == {
        "Neha Kulkarni": "needs_confirmation", "Arjun Das": "still waiting",
        "Sunita Yadav": "still waiting", "Thomas Mathew": "still waiting",
    }
    assert count_active("11-1") == 3


def test_waiting_list_gets_nothing_when_nothing_is_freed():
    assert all(row["result"] == "still waiting" for row in fill_from_waiting_list())
