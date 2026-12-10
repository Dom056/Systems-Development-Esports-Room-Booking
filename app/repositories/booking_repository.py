from psycopg2.extras import RealDictCursor
from app.database.postgres import get_db_connection


def get_all_bookings():
    connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    b.booking_id,
                    b.title,
                    b.booking_type,
                    b.start_time,
                    b.end_time,
                    b.status,
                    COALESCE(
                        ARRAY_AGG(p.pc_number ORDER BY p.pc_number)
                        FILTER (WHERE p.pc_number IS NOT NULL),
                        ARRAY[]::INTEGER[]
                    ) AS pc_numbers
                FROM bookings b
                LEFT JOIN booking_pcs bp ON b.booking_id = bp.booking_id
                LEFT JOIN pcs p ON bp.pc_id = p.pc_id
                WHERE b.status = 'confirmed'
                GROUP BY b.booking_id
                ORDER BY b.start_time;
            """)

            return cursor.fetchall()

    finally:
        connection.close()

# Checks if a user already has a booking on a specific date
def has_booking_on_date(user_id, booking_date):
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT 1
                    FROM bookings
                    WHERE user_id = %s
                    AND status = 'confirmed'
                    AND (
                        start_time AT TIME ZONE 'Europe/London'
                    )::date = %s
                );
            """, (user_id, booking_date))

            return cursor.fetchone()[0]

    finally:
        connection.close()

# Checks if there is any room conflicts at a given time.
def has_room_conflict(start_time, end_time):
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT 1
                    FROM bookings
                    WHERE status = 'confirmed'
                    AND start_time < %s
                    AND end_time > %s
                );
            """, (end_time, start_time))

            return cursor.fetchone()[0]

    finally:
        connection.close()