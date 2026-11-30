from psycopg2.extras import RealDictCursor
from app.database.postgres import get_db_connection


def get_all_pcs():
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
        connection.close()