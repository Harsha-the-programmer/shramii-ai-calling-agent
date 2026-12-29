"""Command line entry point. Example: python main.py reset"""
import argparse

from app import mongo, postgres


def print_table(rows):
    """Print a list of dictionaries as a simple table."""
    if not rows:
        print("(no rows)")
        return
    columns = list(rows[0])
    widths = {c: max(len(c), *(len(str(row[c])) for row in rows)) for c in columns}
    print("  ".join(c.ljust(widths[c]) for c in columns))
    print("  ".join("-" * widths[c] for c in columns))
    for row in rows:
        print("  ".join(str(row[c]).ljust(widths[c]) for c in columns))


def reset():
    postgres.reset()
    mongo.reset()
    print("Reset done: the original mock data is back.")


def schedule():
    print("Tomorrow's schedule by technician\n")
    print_table(postgres.get_tomorrow_schedule())
    print("\nWaiting list\n")
    print_table(postgres.get_waiting_list())


COMMANDS = {"reset": reset, "schedule": schedule}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Repair visit confirmation agent")
    parser.add_argument("command", choices=COMMANDS)
    COMMANDS[parser.parse_args().command]()
