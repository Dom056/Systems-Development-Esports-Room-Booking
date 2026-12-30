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
def has_booking_on_date(user_id, booking_date, connection=None):
    owns_connection = connection is None

    if owns_connection:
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
        if owns_connection:
            connection.close()

# Checks if there is any room conflicts at a given time.
def has_room_conflict(start_time, end_time, connection=None, exclude_booking_id=None):
    owns_connection = connection is None

    if owns_connection:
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
                    AND booking_id IS DISTINCT FROM %s
                );
            """, (end_time, start_time, exclude_booking_id))

            return cursor.fetchone()[0]
    finally:
        if owns_connection:
            connection.close()

# Inserts a booking created into the database and associated PCs with it 
def insert_booking(
    connection,
    user_id,
    booking_type,
    title,
    start_time,
    end_time,
    pc_ids
):
    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO bookings (
                user_id,
                booking_type,
                title,
                start_time,
                end_time
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING booking_id;
        """, (
            user_id,
            booking_type,
            title,
            start_time,
            end_time
        ))

        booking_id = cursor.fetchone()[0]

        for pc_id in pc_ids:
            cursor.execute("""
                INSERT INTO booking_pcs (booking_id, pc_id)
                VALUES (%s, %s);
            """, (booking_id, pc_id))

        return booking_id

# Acquires a lock to prevent race conditions if multiple bookings are being made at the same time.
def acquire_booking_lock(connection):
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(1);")

# Retrieves a booking ID
def get_booking_by_id(connection, booking_id):
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
            SELECT *
            FROM bookings
            WHERE booking_id = %s;
        """, (booking_id,))

        return cursor.fetchone()

# Bookings are cancelled by updating their status instead of deleting them.
def cancel_booking_by_id(connection, booking_id, cancellation_reason=None):
    with connection.cursor() as cursor:
        cursor.execute("""
            UPDATE bookings
            SET status = 'cancelled',
                cancellation_reason = %s
            WHERE booking_id = %s;
        """, (cancellation_reason, booking_id))

# checks if the user already has a booking on a specified day.
def has_booking_on_date(user_id, booking_date, connection=None, exclude_booking_id=None):
    owns_connection = connection is None

    if owns_connection:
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
                    AND booking_id IS DISTINCT FROM %s
                );
            """, (user_id, booking_date, exclude_booking_id))

            return cursor.fetchone()[0]
    finally:
        if owns_connection:
            connection.close()

# Updates a booking's details and the selected PCs in the database.
def update_booking(
    connection,
    booking_id,
    booking_type,
    title,
    start_time,
    end_time,
    pc_ids
):
    with connection.cursor() as cursor:
        cursor.execute("""
            UPDATE bookings
            SET booking_type = %s,
                title = %s,
                start_time = %s,
                end_time = %s
            WHERE booking_id = %s;
        """, (
            booking_type,
            title,
            start_time,
            end_time,
            booking_id
        ))

        cursor.execute("""
            DELETE FROM booking_pcs
            WHERE booking_id = %s;
        """, (booking_id,))

        for pc_id in pc_ids:
            cursor.execute("""
                INSERT INTO booking_pcs (booking_id, pc_id)
                VALUES (%s, %s);
            """, (booking_id, pc_id))

# Retrieves all bookings for a specific user, can optionally include booking history based on the history parameter.
def get_user_bookings(user_id, history=False):
    connection = get_db_connection()
    # Used to retrieve either past bookings (confirmed or cancelled) or only upcoming bookings.
    if history:
        condition = "(b.status = 'cancelled' OR b.end_time <= CURRENT_TIMESTAMP)"
        order = "DESC"
    else:
        condition = "b.status = 'confirmed' AND b.end_time > CURRENT_TIMESTAMP"
        order = "ASC"

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(f"""
                SELECT b.booking_id, b.title, b.booking_type,
                       b.start_time, b.end_time, b.status, b.cancellation_reason,
                       COALESCE(
                           ARRAY_AGG(p.pc_number ORDER BY p.pc_number)
                           FILTER (WHERE p.pc_number IS NOT NULL),
                           ARRAY[]::INTEGER[]
                       ) AS pc_numbers
                FROM bookings b
                LEFT JOIN booking_pcs bp ON b.booking_id = bp.booking_id
                LEFT JOIN pcs p ON bp.pc_id = p.pc_id
                WHERE b.user_id = %s
                  AND {condition}
                GROUP BY b.booking_id
                ORDER BY b.start_time {order};
            """, (user_id,))

            return cursor.fetchall()

    finally:
        connection.close()

# Retrieves all bookings that are affected by a faulty PC.
def get_affected_bookings(connection, pc_id):
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
            SELECT b.booking_id, b.user_id, b.title,
                   b.start_time, b.end_time, b.booking_type
            FROM bookings b
            JOIN booking_pcs bp ON b.booking_id = bp.booking_id
            WHERE bp.pc_id = %s
              AND b.status = 'confirmed'
              AND b.end_time > CURRENT_TIMESTAMP
            ORDER BY b.start_time;
        """, (pc_id,))

        return cursor.fetchall()
    
# Updates a booking affected by a faulty PC and replaces it with a new PC.
def replace_booking_pc(connection, booking_id, old_pc_id, new_pc_id):
    with connection.cursor() as cursor:
        cursor.execute("""
            UPDATE booking_pcs
            SET pc_id = %s
            WHERE booking_id = %s
              AND pc_id = %s;
        """, (new_pc_id, booking_id, old_pc_id))