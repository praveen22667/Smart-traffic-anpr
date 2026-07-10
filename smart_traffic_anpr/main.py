"""
main.py
--------
Entry point for the Smart Traffic Radar + ANPR Challan System.

Pipeline on every radar reading:
    radar reading -> signal + lane check -> violation? ->
    capture frame -> ANPR (plate detection + OCR) ->
    database lookup -> generate e-challan -> send SMS + email

Run:
    python3 main.py                # simulation mode (default), runs N cycles
    RADAR_MODE=serial python3 main.py   # real radar hardware over serial

Before the first run, seed demo data:
    python3 seed_demo_data.py
"""

import argparse
import os
import sys
import time

import config
import database
import radar_module
import signal_state
import violation_detector
import anpr
import challan_generator
import notifier


LOCATION_NAME = "Junction - MG Road x 4th Cross"


def process_violation(violation_type, radar_reading):
    print(f"  [!] Violation detected: {violation_type} (speed={radar_reading.speed_kmh} km/h, "
          f"distance={radar_reading.distance_m} m)")

    # 1. Capture image (camera in real mode, sample/demo image if no camera present)
    try:
        image_path = anpr.capture_frame_from_camera()
        print(f"      Captured live frame: {image_path}")
    except Exception as e:
        # No camera available (e.g. running on a server / this demo environment) ->
        # fall back to the synthetic sample plate image so the pipeline still runs.
        fallback = os.path.join(config.BASE_DIR, "data", "sample_plate.jpg")
        if os.path.exists(fallback):
            image_path = fallback
            print(f"      No live camera available ({e}); using demo image: {image_path}")
        else:
            print(f"      No live camera available ({e}) and no demo image found. "
                  f"Run seed_demo_data.py first. Skipping capture for this event.")
            return

    # 2. Run real ANPR (plate localization + OCR)
    result = anpr.read_plate_from_image(image_path)
    print(f"      ANPR result: plate='{result.plate_text}' ({result.confidence_note})")

    # 3. Look up the registered owner - try an exact match first, then fall
    #    back to a fuzzy match to tolerate small OCR misreads (e.g. 3 vs 5),
    #    the same way real ANPR + registry lookups are typically designed.
    owner = None
    matched_plate = result.plate_text
    if result.plate_text:
        owner = database.lookup_vehicle(result.plate_text)
        if not owner:
            owner, fuzzy_plate, distance = database.fuzzy_lookup_vehicle(result.plate_text)
            if owner:
                matched_plate = fuzzy_plate
                print(f"      No exact match, but found a close match: '{fuzzy_plate}' "
                      f"(edit distance {distance} from OCR read '{result.plate_text}')")

    if owner:
        print(f"      Owner found: {owner['owner_name']} ({owner['owner_phone']}, {owner['owner_email']})")
    else:
        print("      No matching owner record found (unregistered plate or OCR misread).")

    # 4. Generate the e-challan (filed against the matched/corrected plate,
    #    since that is more accurate for record-keeping than a raw OCR read
    #    when a confident fuzzy match to a registered plate was found)
    challan = challan_generator.generate_challan(
        plate_number=matched_plate,
        violation_type=violation_type,
        location=LOCATION_NAME,
        speed_kmh=radar_reading.speed_kmh,
        image_path=result.plate_crop_path,
        ocr_confidence=result.confidence_note,
    )
    print(f"      Challan #{challan['challan_id']} generated: Rs.{challan['fine_amount']} "
          f"(prior offenses: {challan['prior_offenses']})")

    # 5. Notify the owner (SMS + email; dry-run logged if no credentials configured)
    sms_ok, email_ok = notifier.notify_owner(challan, owner)
    print(f"      Notification -> SMS sent: {sms_ok}, Email sent: {email_ok} "
          f"(see logs/notifications.log if running in dry-run mode)")


def run(cycles):
    database.init_db()
    radar = radar_module.get_radar()
    print(f"Radar mode: {config.RADAR_MODE}")
    print(f"Monitoring junction: {LOCATION_NAME}")
    print("-" * 60)

    try:
        for i in range(cycles):
            reading = radar.read()
            if reading is None:
                continue

            state = signal_state.get_signal_state()
            direction = signal_state.get_vehicle_direction_from_sensor()

            print(f"[Cycle {i+1}] {reading} | signal={state} | vehicle_direction={direction}")

            violations = violation_detector.evaluate(reading, state, direction)
            if not violations:
                print("      No violation.")
                continue

            for v_type in violations:
                process_violation(v_type, reading)

    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        radar.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smart Traffic Radar + ANPR Challan System")
    parser.add_argument("--cycles", type=int, default=10,
                         help="Number of radar reading cycles to run (simulation mode). Default: 10")
    args = parser.parse_args()
    run(args.cycles)
