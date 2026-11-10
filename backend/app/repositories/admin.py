# admin database queries
from sqlalchemy import text


USER_SELECT = """
    SELECT u.id, u.username, u.email, u.role, u.is_active, u.created_at,
         (u.role = 'admin') AS is_admin
    FROM users u
"""


def list_users(connection):
    rows = connection.execute(text(USER_SELECT + " ORDER BY u.id DESC")).mappings().all()

    return [dict(row) for row in rows]


def get_user(connection, user_id, lock=False):
    sql = USER_SELECT + " WHERE u.id = :user_id"

    if lock:
        sql += " FOR UPDATE"

    row = connection.execute(text(sql), {"user_id": user_id}).mappings().first()

    return dict(row) if row else None


def update_user_status(connection, user_id, is_active):
    connection.execute(
        text("""
            UPDATE users
            SET is_active = :is_active
            WHERE id = :user_id
        """),
        {
            "user_id": user_id,
            "is_active": is_active,
        },
    )


def insert_admin_user(connection, username, password_hash, email):
    result = connection.execute(
        text("""
            INSERT INTO users (username, password_hash, email, role)
            VALUES (:username, :password_hash, :email, 'admin')
        """),
        {
            "username": username,
            "password_hash": password_hash,
            "email": email,
        },
    )

    return result.lastrowid


def insert_admin_profile(connection, user_id):
    connection.execute(
        text("""
            INSERT INTO admins (user_id)
            VALUES (:user_id)
        """),
        {"user_id": user_id},
    )


def insert_business_profiles(connection, user_id, username):
    # Create the buyer profile.
    connection.execute(
        text("""
            INSERT INTO buyers (user_id)
            VALUES (:user_id)
        """),
        {"user_id": user_id},
    )

    # Create the seller profile.
    connection.execute(
        text("""
            INSERT INTO sellers (user_id, display_name)
            VALUES (:user_id, :display_name)
        """),
        {
            "user_id": user_id,
            "display_name": username,
        },
    )
