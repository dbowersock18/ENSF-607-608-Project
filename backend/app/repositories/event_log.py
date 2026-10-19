# Event log queries
import json

from sqlalchemy import text


def insert_event(connection, event):
    # INSERT IGNORE skips the row if this event_id is already recorded,
    # so an event delivered twice is only logged once.
    sql = text("""
        INSERT IGNORE INTO event_log (event_id, name, payload, occurred_at)
        VALUES (:event_id, :name, :payload, :occurred_at)
    """)
    connection.execute(sql, {
        "event_id": str(event.event_id),
        "name": event.name,
        "payload": json.dumps(event.payload),
        # MySQL DATETIME has no time zone; event times are always UTC.
        "occurred_at": event.occurred_at.replace(tzinfo=None),
    })


def list_events(connection, limit=100):
    sql = text("""
        SELECT event_id, name, payload, occurred_at, recorded_at
        FROM event_log
        ORDER BY occurred_at DESC
        LIMIT :limit
    """)
    rows = []
    for row in connection.execute(sql, {"limit": limit}).mappings():
        row = dict(row)
        # The JSON column comes back as text.
        row["payload"] = json.loads(row["payload"])
        rows.append(row)
    return rows
