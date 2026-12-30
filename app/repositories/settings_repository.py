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

# Lets settings to be updated for bookings.
def update_booking_settings(connection, settings):
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
            UPDATE booking_settings
            SET opening_time = %s,
                closing_time = %s,
                min_duration_minutes = %s,
                max_duration_minutes = %s,
                booking_interval_minutes = %s,
                advance_booking_days = %s,
                max_practice_pcs = %s
            WHERE settings_id = 1
            RETURNING opening_time, closing_time,
                      min_duration_minutes, max_duration_minutes,
                      booking_interval_minutes, advance_booking_days,
                      max_practice_pcs;
        """, (
            settings["opening_time"],
            settings["closing_time"],
            settings["min_duration_minutes"],
            settings["max_duration_minutes"],
            settings["booking_interval_minutes"],
            settings["advance_booking_days"],
            settings["max_practice_pcs"]
        ))

        return cursor.fetchone()