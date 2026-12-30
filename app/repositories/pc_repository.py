from psycopg2.extras import RealDictCursor
from app.database.postgres import get_db_connection


def get_all_pcs(connection=None):
    owns_connection = connection is None

    if owns_connection:
        connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT pc_id, pc_number, is_operational
                FROM pcs
                ORDER BY pc_number;
            """)

            return cursor.fetchall()

    finally:
        if owns_connection:
            connection.close()

def get_pc_availability(start_time, end_time, connection=None, exclude_booking_id=None):
    owns_connection = connection is None

    if owns_connection:
        connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    p.pc_id,
                    p.pc_number,
                    p.is_operational,
                    (
                        p.is_operational
                        AND NOT EXISTS (
                            SELECT 1
                            FROM bookings b
                            LEFT JOIN booking_pcs bp
                                ON b.booking_id = bp.booking_id
                            WHERE b.status = 'confirmed'
                            AND b.start_time < %s
                            AND b.end_time > %s
                            AND b.booking_id IS DISTINCT FROM %s
                            AND (
                                b.booking_type = 'event'
                                OR bp.pc_id = p.pc_id
                            )
                        )
                    ) AS is_available
                FROM pcs p
                ORDER BY p.pc_number;
            """, (end_time, start_time, exclude_booking_id))

            return cursor.fetchall()
    finally:
        if owns_connection:
            connection.close()

# Admin function to update the operational status of a PC in the database.
def update_pc_status(connection, pc_id, is_operational):
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
            UPDATE pcs
            SET is_operational = %s
            WHERE pc_id = %s
            RETURNING pc_id, pc_number, is_operational;
        """, (is_operational, pc_id))

        return cursor.fetchone()