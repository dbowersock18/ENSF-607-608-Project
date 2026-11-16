# Notification queries
from sqlalchemy import bindparam, text

NOTIFICATION_COLUMNS = """
    id, user_id, type, title, message, link, severity, is_read, created_at
"""


def insert_notification(connection, event_id, user_id, type, title, message, severity, link=None):
    # INSERT IGNORE skips the row if this user was already notified about this event,
    # so an event delivered twice does not create duplicate notifications.
    # Returns the new notification's id, or None if it already existed.
    result = connection.execute(
        text("""
            INSERT IGNORE INTO notifications (event_id, user_id, type, title, message, link, severity)
            VALUES (:event_id, :user_id, :type, :title, :message, :link, :severity)
        """),
        {
            "event_id": str(event_id),
            "user_id": user_id,
            "type": type,
            "title": title,
            "message": message,
            "link": link,
            "severity": severity,
        },
    )
    return result.lastrowid if result.rowcount == 1 else None


def get_notification(connection, notification_id):
    row = connection.execute(
        text(f"SELECT {NOTIFICATION_COLUMNS} FROM notifications WHERE id = :id"),
        {"id": notification_id},
    ).mappings().first()
    return dict(row) if row else None


def list_notifications(connection, user_id, limit=50):
    rows = connection.execute(
        text(f"""
            SELECT {NOTIFICATION_COLUMNS}
            FROM notifications
            WHERE user_id = :user_id
            ORDER BY id DESC
            LIMIT :limit
        """),
        {"user_id": user_id, "limit": limit},
    ).mappings()
    return [dict(row) for row in rows]


def count_unread(connection, user_id):
    return connection.execute(
        text("SELECT COUNT(*) FROM notifications WHERE user_id = :user_id AND is_read = FALSE"),
        {"user_id": user_id},
    ).scalar()


def mark_read(connection, user_id, notification_id) -> bool:
    # Only the owner can mark a notification read.
    # Returns False if the notification does not exist or belongs to someone else.
    notification = get_notification(connection, notification_id)
    if notification is None or notification["user_id"] != user_id:
        return False

    connection.execute(
        text("UPDATE notifications SET is_read = TRUE WHERE id = :id"),
        {"id": notification_id},
    )
    return True


def mark_all_read(connection, user_id) -> int:
    result = connection.execute(
        text("UPDATE notifications SET is_read = TRUE WHERE user_id = :user_id AND is_read = FALSE"),
        {"user_id": user_id},
    )
    return result.rowcount


def display_names(connection, user_ids):
    # Name to greet each user by: the seller's display name if they have one,
    # otherwise their username. Returns {user_id: name}.
    if not user_ids:
        return {}
    rows = connection.execute(
        text("""
            SELECT u.id, COALESCE(NULLIF(s.display_name, ''), u.username) AS name
            FROM users u
            LEFT JOIN sellers s ON s.user_id = u.id
            WHERE u.id IN :ids
        """).bindparams(bindparam("ids", expanding=True)),  # lets "IN :ids" take a list
        {"ids": list(user_ids)},
    )
    return {row.id: row.name for row in rows}
