from psycopg2.extras import RealDictCursor
from app.database.postgres import get_db_connection


def get_booking_settings(connection=None):
    owns_connection = connection is None

    if owns_connection:
        connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT opening_time, closing_time,
                       min_duration_minutes, max_duration_minutes,
                       booking_interval_minutes, advance_booking_days,
                       max_practice_pcs
                FROM booking_settings
                WHERE settings_id = 1;
            """)

            return cursor.fetchone()

    finally:
        if owns_connection:
            connection.close()