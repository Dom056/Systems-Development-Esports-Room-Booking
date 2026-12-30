from datetime import datetime
from app.database.postgres import get_db_connection
from app.repositories.settings_repository import update_booking_settings
from app.repositories.booking_repository import acquire_booking_lock
from app.repositories.pc_repository import get_all_pcs

# Exceptions for settings related errors.
class SettingsValidationError(ValueError):
    pass

class SettingsNotFoundError(Exception):
    pass

# Validates the opening and closing hours for bookings.
def validate_opening_hours(settings):
    try:
        opening_time = datetime.strptime(
            settings["opening_time"], "%H:%M"
        ).time()

        closing_time = datetime.strptime(
            settings["closing_time"], "%H:%M"
        ).time()

    except (KeyError, ValueError, TypeError):
        raise SettingsValidationError("Opening and closing times must use HH:MM format")

    if closing_time <= opening_time:
        raise SettingsValidationError("Closing time must be later than opening time")

    opening_minutes = opening_time.hour * 60 + opening_time.minute
    closing_minutes = closing_time.hour * 60 + closing_time.minute

    return closing_minutes - opening_minutes

# Validates the numeric settings of bookings, making sure they are positive and within the allowed range.
def validate_numeric_settings(settings, total_pcs):
    numeric_fields = [
        "min_duration_minutes",
        "max_duration_minutes",
        "booking_interval_minutes",
        "advance_booking_days",
        "max_practice_pcs"
    ]

    for field in numeric_fields:
        value = settings.get(field)

        if type(value) is not int or value <= 0:
            raise SettingsValidationError(
                f"{field} must be a positive integer"
            )

    if settings["max_duration_minutes"] < settings["min_duration_minutes"]:
        raise SettingsValidationError(
            "Maximum duration cannot be less than minimum duration"
        )

    if not 2 <= settings["max_practice_pcs"] <= total_pcs:
        raise SettingsValidationError(
            f"Maximum practice PCs must be between 2 and {total_pcs}"
        )

# ensures that booking settings are valid and remain consistent with opening hours, intervals and number of PCs.
def validate_booking_settings(settings, total_pcs):
    opening_duration = validate_opening_hours(settings)
    validate_numeric_settings(settings, total_pcs)

    min_duration = settings["min_duration_minutes"]
    max_duration = settings["max_duration_minutes"]
    interval = settings["booking_interval_minutes"]

    if min_duration % interval != 0:
        raise SettingsValidationError(
            "Minimum duration must be a multiple of the booking interval"
        )

    if max_duration % interval != 0:
        raise SettingsValidationError(
            "Maximum duration must be a multiple of the booking interval"
        )

    if min_duration > opening_duration:
        raise SettingsValidationError(
            "Minimum duration cannot exceed the room's opening hours"
        )

    opening = datetime.strptime(settings["opening_time"], "%H:%M")
    closing = datetime.strptime(settings["closing_time"], "%H:%M")

    opening_minutes = opening.hour * 60 + opening.minute
    closing_minutes = closing.hour * 60 + closing.minute

    first_slot = ((opening_minutes + interval - 1) // interval) * interval
    last_slot = (closing_minutes // interval) * interval

    if last_slot - first_slot < min_duration:
        raise SettingsValidationError(
            "Opening hours must accommodate at least one valid booking slot"
        )

# Will update the bookings settings in the database after they have been validated.
def change_booking_settings(settings):
    connection = get_db_connection()

    try:
        acquire_booking_lock(connection)

        total_pcs = len(get_all_pcs(connection=connection))

        validate_booking_settings(settings, total_pcs)

        updated_settings = update_booking_settings(connection, settings)

        if updated_settings is None:
            raise SettingsNotFoundError("Booking settings not found")

        connection.commit()

        return updated_settings

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()