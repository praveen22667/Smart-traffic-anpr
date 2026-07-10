"""
challan_generator.py
----------------------
Calculates the fine amount for a violation and writes the challan record
to the database. Applies a repeat-offender multiplier if the same plate
has prior violations within the configured window.
"""

import config
import database


def calculate_fine(violation_type, plate_number):
    base_fine = config.FINE_AMOUNTS.get(violation_type, 500)
    prior_count = database.count_prior_violations(plate_number) if plate_number else 0

    if prior_count >= 1:
        fine = round(base_fine * config.REPEAT_OFFENDER_MULTIPLIER, 2)
    else:
        fine = base_fine

    return fine, prior_count


def generate_challan(plate_number, violation_type, location, speed_kmh, image_path, ocr_confidence=""):
    """
    Records the violation, calculates the fine, creates the challan, and
    returns a dict with everything needed for the notification step.
    """
    violation_id = database.record_violation(
        plate_number, violation_type, location, speed_kmh, image_path, ocr_confidence
    )

    fine_amount, prior_count = calculate_fine(violation_type, plate_number)
    challan_id = database.create_challan(violation_id, plate_number or "UNKNOWN", fine_amount)

    return {
        "challan_id": challan_id,
        "violation_id": violation_id,
        "plate_number": plate_number,
        "violation_type": violation_type,
        "fine_amount": fine_amount,
        "prior_offenses": prior_count,
        "location": location,
        "speed_kmh": speed_kmh,
    }
