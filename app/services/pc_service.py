from datetime import datetime, timezone
from app.database.postgres import get_db_connection
from app.repositories.pc_repository import update_pc_status, get_pc_availability
from app.repositories.booking_repository import (
    acquire_booking_lock,
    get_affected_bookings,
    replace_booking_pc,
    cancel_booking_by_id
)

# Custom exceptions for PC related errors.
class PCValidationError(ValueError):
    pass

class PCNotFoundError(Exception):
    pass

# Updates the operational status of a PC and will handle any bookings effected by that.
def handle_affected_bookings(connection, pc_id):
    affected_bookings = get_affected_bookings(connection, pc_id)

    results = {
        "reassigned": [],
        "cancelled": [],
        "requires_attention": []
    }

    now = datetime.now(timezone.utc)

    for booking in affected_bookings:
        booking_id = booking["booking_id"]

        if booking["start_time"] <= now:
            results["requires_attention"].append(booking_id)
            continue

        available_pcs = get_pc_availability(
            booking["start_time"],
            booking["end_time"],
            connection=connection
        )

        replacement_pc = next(
            (pc for pc in available_pcs if pc["is_available"]),
            None
        )

        if replacement_pc is not None:
            replace_booking_pc(
                connection,
                booking_id,
                pc_id,
                replacement_pc["pc_id"]
            )

            results["reassigned"].append({
                "booking_id": booking_id,
                "old_pc_id": pc_id,
                "new_pc_id": replacement_pc["pc_id"]
            })

        else:
            reason = (
                "An booked PC became faulty "
                "and there is no replacement available."
            )

            cancel_booking_by_id(connection, booking_id, reason)

            results["cancelled"].append({
                "booking_id": booking_id,
                "reason": reason
            })

    return results

# Changes the PCs status and handle any bookings affected.
def change_pc_status(pc_id, is_operational):
    if type(is_operational) is not bool:
        raise PCValidationError("Operational status must be a boolean")

    connection = get_db_connection()

    try:
        acquire_booking_lock(connection)

        pc = update_pc_status(connection, pc_id, is_operational)

        if pc is None:
            raise PCNotFoundError("PC not found")

        results = {
            "reassigned": [],
            "cancelled": [],
            "requires_attention": []
        }

        if not is_operational:
            results = handle_affected_bookings(connection, pc_id)

        connection.commit()

        return {
            "pc": pc,
            "affected_bookings": results
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()