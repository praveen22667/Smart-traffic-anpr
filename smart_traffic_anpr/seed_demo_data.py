"""
seed_demo_data.py
--------------------
Run this once before the first demo:
    python3 seed_demo_data.py

It does two things:
  1. Initializes the database and inserts a few sample vehicle/owner
     records so ANPR lookups have something real to match against.
  2. Generates a synthetic license-plate test image (data/sample_plate.jpg)
     so you can test the ANPR pipeline immediately, even without a webcam
     or real photos on hand.
"""

import os
import cv2
import numpy as np
import database
import config


def seed_vehicles():
    database.init_db()
    sample_vehicles = [
        ("KA05MN1234", "Ramesh Kumar", "+919876543210", "ramesh.kumar@example.com", "car"),
        ("TS09EF5678", "Priya Sharma", "+919812345678", "priya.sharma@example.com", "motorcycle"),
        ("MH12AB4321", "Arjun Mehta", "+919900112233", "arjun.mehta@example.com", "car"),
    ]
    for plate, name, phone, email, vtype in sample_vehicles:
        database.add_vehicle(plate, name, phone, email, vtype)
    print(f"Seeded {len(sample_vehicles)} sample vehicle records into the database.")


def generate_sample_plate_image():
    """Creates a simple synthetic plate image so ANPR can be tested end-to-end."""
    os.makedirs(os.path.join(config.BASE_DIR, "data"), exist_ok=True)
    img_path = os.path.join(config.BASE_DIR, "data", "sample_plate.jpg")

    # White plate background inside a gray "car body" backdrop
    canvas = np.full((400, 700, 3), (90, 90, 90), dtype=np.uint8)
    plate_x1, plate_y1, plate_x2, plate_y2 = 175, 150, 525, 250
    cv2.rectangle(canvas, (plate_x1, plate_y1), (plate_x2, plate_y2), (255, 255, 255), -1)
    cv2.rectangle(canvas, (plate_x1, plate_y1), (plate_x2, plate_y2), (0, 0, 0), 3)

    text = "KA05MN1234"
    cv2.putText(
        canvas, text, (plate_x1 + 15, plate_y1 + 68),
        cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 0), 4, cv2.LINE_AA
    )

    cv2.imwrite(img_path, canvas)
    print(f"Generated synthetic test plate image at: {img_path}")
    return img_path


if __name__ == "__main__":
    seed_vehicles()
    generate_sample_plate_image()
