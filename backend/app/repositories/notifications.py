# Notification queries
from sqlalchemy import text


def insert_notification(connection, event_id, user_id, type, message, severity):
    # INSERT IGNORE skips the row if this user was already notified about this event,
    # so an event delivered twice does not create duplicate notifications.
    sql = text("""
        INSERT IGNORE INTO notifications (event_id, user_id, type, message, severity)
        VALUES (:event_id, :user_id, :type, :message, :severity)
    """)
    connection.execute(sql, {
        "event_id": str(event_id),
        "user_id": user_id,
        "type": type,
        "message": message,
        "severity": severity,
    })


def list_notifications(connection, user_id, limit=50):
    sql = text("""
        SELECT id, type, message, severity, created_at
        FROM notifications
        WHERE user_id = :user_id
        ORDER BY id DESC
        LIMIT :limit
    """)
    rows = connection.execute(sql, {"user_id": user_id, "limit": limit}).mappings()
    return [dict(row) for row in rows]
