from psycopg2.extras import RealDictCursor
from app.database.postgres import get_db_connection

# retrieves an existing user from the database based on their firebase_uid
def get_user_by_firebase_uid(firebase_uid):
    connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT u.user_id, u.firebase_uid, u.email,
                       u.full_name, u.created_at, r.role_name
                FROM users u
                JOIN roles r ON u.role_id = r.role_id
                WHERE u.firebase_uid = %s;
            """, (firebase_uid,))

            return cursor.fetchone()

    finally:
        connection.close()

# creates a new user in the database if they don't already exist.
def create_user(firebase_uid, email, full_name):
    connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                INSERT INTO users (firebase_uid, email, full_name, role_id)
                VALUES (
                    %s, %s, %s,
                    (SELECT role_id FROM roles WHERE role_name = 'user')
                )
                ON CONFLICT (firebase_uid) DO NOTHING;
            """, (firebase_uid, email, full_name))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()