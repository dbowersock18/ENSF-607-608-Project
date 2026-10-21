# Notification queries
from sqlalchemy import text


def insert_notification(connection, type, message, severity) -> int:
    sql = text("""
        INSERT INTO notifications (type, message, severity)
        VALUES (:type, :message, :severity)
    """)
    result = connection.execute(sql, {"type": type, "message": message, "severity": severity})
    return result.lastrowid


def list_notifications(connection, limit=50):
    sql = text("""
        SELECT id, type, message, severity, created_at
        FROM notifications
        ORDER BY id DESC
        LIMIT :limit
    """)
    return [dict(row) for row in connection.execute(sql, {"limit": limit}).mappings()]
