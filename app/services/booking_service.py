from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo #To support BST and GMT

from app.repositories.settings_repository import get_booking_settings
from app.repositories.pc_repository import get_all_pcs, get_pc_availability
from app.repositories.booking_repository import (
    has_booking_on_date,
    has_room_conflict,
    acquire_booking_lock,
    insert_booking,
    get_booking_by_id,
    cancel_booking_by_id,
    update_booking
)
from app.database.postgres import get_db_connection


# For booking validation errors
class BookingValidationError(ValueError):
    pass

# For booking permission errors 
class BookingPermissionError(PermissionError):
    pass

# For booking conflict errors
class BookingConflictError(Exception):
    pass

# For booking not found errors
class BookingNotFoundError(Exception):
    pass


# Ensures that booking times are valid, are made in the future and have a start and end time.
def validate_booking_times(start_time, end_time):
    if start_time.tzinfo is None or end_time.tzinfo is None:
        raise BookingValidationError(
            "Timezone information is required."
        )

    if end_time <= start_time:
        raise BookingValidationError(
            "End time must be after start time."
        )

    if start_time < datetime.now(timezone.utc):
        raise BookingValidationError(
            "Bookings cannot be made in the past."
        )

# Validates booking settings so that bookings aren't made outside defined restrictions. Admins bypass certain restrictions.
def validate_booking_settings(start_time, end_time, settings, is_admin=False):

    # Convert booking times to UK local time
    uk_timezone = ZoneInfo("Europe/London")
    local_start = start_time.astimezone(uk_timezone)
    local_end = end_time.astimezone(uk_timezone)

    # Calculate booking duration in minutes
    duration = (
        end_time.astimezone(timezone.utc)
        - start_time.astimezone(timezone.utc)
    ).total_seconds() / 60

    # Validate opening hours
    if (
        local_start.date() != local_end.date()
        or local_start.time() < settings["opening_time"]
        or local_end.time() > settings["closing_time"]
    ):
        raise BookingValidationError(
            "Bookings must be within opening hours."
        )

    # Validate minimum duration
    if duration < settings["min_duration_minutes"]:
        raise BookingValidationError(
            "Booking does not meet the minimum duration."
        )

    # Validate booking intervals
    interval = settings["booking_interval_minutes"]

    for booking_time in (local_start, local_end):
        minutes = booking_time.hour * 60 + booking_time.minute

        if (
            minutes % interval != 0
            or booking_time.second != 0
            or booking_time.microsecond != 0
        ):
            raise BookingValidationError(
                f"Bookings must use {interval}-minute intervals."
            )

    # Restrictions that only apply to standard users
    if not is_admin:

        if duration > settings["max_duration_minutes"]:
            raise BookingValidationError(
                "Booking exceeds the maximum duration."
            )

        latest_booking = datetime.now(timezone.utc) + timedelta(
            days=settings["advance_booking_days"]
        )

        if start_time > latest_booking:
            raise BookingValidationError(
                "Booking exceeds the advance booking limit."
            )

# Validates the type of booking being made and the number of PCs selected, admins bypass certain restrictions.
def validate_booking_type(booking_type, pc_ids, settings, is_admin=False):

    valid_types = ("individual", "practice", "event")

    if booking_type not in valid_types:
        raise BookingValidationError(
            "Invalid booking type."
        )

    if booking_type == "event" and not is_admin:
        raise BookingPermissionError(
            "Only administrators can create event bookings."
        )

    if booking_type == "individual" and len(pc_ids) != 1:
        raise BookingValidationError(
            "Individual bookings require exactly one PC."
        )

    if booking_type == "practice":
        max_pcs = settings["max_practice_pcs"]

        if not 2 <= len(pc_ids) <= max_pcs:
            raise BookingValidationError(
                f"Practice bookings require between 2 and {max_pcs} PCs."
            )

    if booking_type == "event" and len(pc_ids) != 0:
        raise BookingValidationError(
            "Event bookings reserve the entire room."
        )

# Checks that the selected PCs are valid, operational, and not duplicated.
def validate_pc_selection(pc_ids, connection=None):

    if not isinstance(pc_ids, list):
        raise BookingValidationError(
            "PC selection must be a list."
        )

    if any(type(pc_id) is not int for pc_id in pc_ids):
        raise BookingValidationError(
            "PC IDs must be integers."
        )

    if len(pc_ids) != len(set(pc_ids)):
        raise BookingValidationError(
            "Duplicate PCs cannot be selected."
        )

    if not pc_ids:
        return

    pcs = get_all_pcs(connection)

    pc_lookup = {
        pc["pc_id"]: pc for pc in pcs
    }

    for pc_id in pc_ids:

        if pc_id not in pc_lookup:
            raise BookingValidationError(
                f"PC ID {pc_id} does not exist."
            )

        if not pc_lookup[pc_id]["is_operational"]:
            raise BookingValidationError(
                f"PC {pc_lookup[pc_id]['pc_number']} is not operational."
            )

# Checks for booking conflicts based on the booking type and the PCs selected.
def validate_booking_conflicts(start_time, end_time, booking_type, pc_ids, connection=None, exclude_booking_id=None):

    # Whole-room events require the entire room to be available
    if booking_type == "event":
        if has_room_conflict(start_time, end_time, connection, exclude_booking_id):
            raise BookingConflictError(
                "The room is already booked during this period."
            )

    # Individual and practice bookings require selected PCs to be available
    else:
        pcs = get_pc_availability(start_time, end_time, connection, exclude_booking_id)

        for pc in pcs:
            if pc["pc_id"] in pc_ids and not pc["is_available"]:
                raise BookingConflictError(
                    f"PC {pc['pc_number']} is unavailable during this period."
                )

# Checks if a user has already made a booking on the same day, bypassed by admins.
def validate_daily_booking_limit(user_id, start_time, is_admin=False, connection=None, exclude_booking_id=None):

    if is_admin:
        return

    booking_date = start_time.astimezone(
        ZoneInfo("Europe/London")
    ).date()

    if has_booking_on_date(user_id, booking_date, connection, exclude_booking_id):
        raise BookingConflictError(
            "You can only make one booking per day."
        )

def validate_booking(
    user_id,
    start_time,
    end_time,
    booking_type,
    pc_ids,
    is_admin=False,
    connection=None,
    exclude_booking_id=None
):
    validate_booking_times(start_time, end_time)

    settings = get_booking_settings(connection)

    if settings is None:
        raise RuntimeError("Booking settings could not be retrieved.")

    validate_booking_settings(start_time, end_time, settings, is_admin)
    validate_pc_selection(pc_ids, connection)
    validate_booking_type(booking_type, pc_ids, settings, is_admin)
    validate_daily_booking_limit(user_id, start_time, is_admin, connection, exclude_booking_id)
    validate_booking_conflicts(
        start_time, end_time, booking_type, pc_ids, connection, exclude_booking_id
    )

# Only creates a booking if all validation passes. Removes booking if validation fails.
def create_booking(
    user_id,
    booking_type,
    title,
    start_time,
    end_time,
    pc_ids,
    is_admin=False
):
    if not isinstance(title, str) or not title.strip():
        raise BookingValidationError(
            "A booking title is required."
        )

    title = title.strip()

    if len(title) > 150:
        raise BookingValidationError(
            "Booking titles cannot exceed 150 characters."
        )

    connection = get_db_connection()

    try:
        acquire_booking_lock(connection)

        validate_booking(
            user_id,
            start_time,
            end_time,
            booking_type,
            pc_ids,
            is_admin,
            connection
        )

        booking_id = insert_booking(
            connection,
            user_id,
            booking_type,
            title,
            start_time,
            end_time,
            pc_ids
        )

        connection.commit()

        return booking_id

    except Exception:
        connection.rollback()   
        raise

# Gives user ability to cancel bookings with some restrictions in place. Admins can cancel any bookings.
def cancel_booking(booking_id, user_id, is_admin=False):
    connection = get_db_connection()

    try:
        acquire_booking_lock(connection)

        booking = get_booking_by_id(connection, booking_id)

        if booking is None:
            raise BookingNotFoundError(
                "Booking not found."
            )

        if booking["user_id"] != user_id and not is_admin:
            raise BookingPermissionError(
                "You cannot cancel another user's booking."
            )

        if booking["status"] == "cancelled":
            raise BookingConflictError(
                "This booking has already been cancelled."
            )

        if booking["start_time"] <= datetime.now(timezone.utc):
            raise BookingValidationError(
                "Bookings cannot be cancelled after they have started."
            )

        cancel_booking_by_id(connection, booking_id)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

# Modifies an existing booking
def modify_booking(
    booking_id,
    user_id,
    booking_type,
    title,
    start_time,
    end_time,
    pc_ids,
    is_admin=False
):
    if not isinstance(title, str) or not title.strip():
        raise BookingValidationError(
            "A booking title is required."
        )

    title = title.strip()

    if len(title) > 150:
        raise BookingValidationError(
            "Booking titles cannot exceed 150 characters."
        )

    connection = get_db_connection()

    try:
        acquire_booking_lock(connection)

        booking = get_booking_by_id(connection, booking_id)

        if booking is None:
            raise BookingNotFoundError(
                "Booking not found."
            )

        if booking["user_id"] != user_id and not is_admin:
            raise BookingPermissionError(
                "You cannot modify another user's booking."
            )

        if booking["status"] == "cancelled":
            raise BookingConflictError(
                "Cancelled bookings cannot be modified."
            )

        if booking["start_time"] <= datetime.now(timezone.utc):
            raise BookingValidationError(
                "Bookings cannot be modified after they have started."
            )

        validate_booking(
            booking["user_id"],
            start_time,
            end_time,
            booking_type,
            pc_ids,
            is_admin,
            connection,
            booking_id
        )

        update_booking(
            connection,
            booking_id,
            booking_type,
            title,
            start_time,
            end_time,
            pc_ids
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()