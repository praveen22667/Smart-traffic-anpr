"""
database.py
------------
SQLite database layer. Stores:
  - vehicles      : registered vehicle/owner records (like an RTO database)
  - violations    : every detected signal-jump / wrong-route event
  - challans      : generated e-challans (fines) linked to violations
"""

import sqlite3
import datetime
import os
import config


def get_connection():
    os.makedirs(os.path.dirname(config.DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    # Note: foreign keys are intentionally NOT enforced here. A violation must
    # still be recorded even when the plate is unregistered or misread by
    # OCR - real enforcement systems log every detected event, then flag
    # "unregistered/unmatched plate" for manual follow-up rather than
    # discarding the event.
    conn.execute("PRAGMA foreign_keys = OFF")
    return conn


def init_db():
    """Create tables if they do not already exist."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            plate_number   TEXT PRIMARY KEY,
            owner_name     TEXT NOT NULL,
            owner_phone    TEXT,
            owner_email    TEXT,
            vehicle_type   TEXT,
            registered_on  TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS violations (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number   TEXT,
            violation_type TEXT NOT NULL,       -- SIGNAL_JUMP or WRONG_ROUTE
            location       TEXT,
            speed_kmh      REAL,
            detected_at    TEXT NOT NULL,
            image_path     TEXT,
            ocr_confidence TEXT,
            FOREIGN KEY (plate_number) REFERENCES vehicles(plate_number)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS challans (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            violation_id   INTEGER NOT NULL,
            plate_number   TEXT NOT NULL,
            fine_amount    REAL NOT NULL,
            issued_at      TEXT NOT NULL,
            status         TEXT DEFAULT 'UNPAID',
            sms_sent       INTEGER DEFAULT 0,
            email_sent     INTEGER DEFAULT 0,
            FOREIGN KEY (violation_id) REFERENCES violations(id)
        )
    """)

    conn.commit()
    conn.close()


def add_vehicle(plate_number, owner_name, owner_phone, owner_email, vehicle_type="car"):
    conn = get_connection()
    conn.execute(
        """INSERT OR REPLACE INTO vehicles
           (plate_number, owner_name, owner_phone, owner_email, vehicle_type, registered_on)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (plate_number.upper(), owner_name, owner_phone, owner_email, vehicle_type,
         datetime.datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def lookup_vehicle(plate_number):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM vehicles WHERE plate_number = ?", (plate_number.upper(),)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def _levenshtein(a, b):
    """Standard edit-distance calculation (no external libraries needed)."""
    if a == b:
        return 0
    if len(a) == 0:
        return len(b)
    if len(b) == 0:
        return len(a)

    prev_row = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr_row = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr_row.append(min(
                prev_row[j] + 1,        # deletion
                curr_row[j - 1] + 1,    # insertion
                prev_row[j - 1] + cost  # substitution
            ))
        prev_row = curr_row
    return prev_row[-1]


def fuzzy_lookup_vehicle(plate_number, max_distance=2):
    """
    Real ANPR systems rarely get a pixel-perfect OCR read, so an exact
    string match against the registry is too strict. This looks for the
    closest registered plate within `max_distance` character edits
    (insertions/deletions/substitutions) of the OCR'd text - e.g. a misread
    '3' as '5' is a distance of 1, which is well within tolerance.

    Returns (vehicle_dict, matched_plate, distance) or (None, None, None)
    if nothing is close enough. Always try lookup_vehicle() (exact) first
    in calling code, and only fall back to this for a "closest plausible
    match" when there's no exact hit.
    """
    if not plate_number:
        return None, None, None

    plate_number = plate_number.upper()
    conn = get_connection()
    rows = conn.execute("SELECT * FROM vehicles").fetchall()
    conn.close()

    best_match = None
    best_distance = max_distance + 1

    for row in rows:
        registered_plate = row["plate_number"]
        distance = _levenshtein(plate_number, registered_plate)
        if distance < best_distance:
            best_distance = distance
            best_match = row

    if best_match is not None and best_distance <= max_distance:
        return dict(best_match), best_match["plate_number"], best_distance
    return None, None, None


def record_violation(plate_number, violation_type, location, speed_kmh, image_path, ocr_confidence=""):
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO violations
           (plate_number, violation_type, location, speed_kmh, detected_at, image_path, ocr_confidence)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (plate_number.upper() if plate_number else None, violation_type, location,
         speed_kmh, datetime.datetime.now().isoformat(), image_path, str(ocr_confidence)),
    )
    conn.commit()
    violation_id = cur.lastrowid
    conn.close()
    return violation_id


def count_prior_violations(plate_number, months=12):
    conn = get_connection()
    cutoff = (datetime.datetime.now() - datetime.timedelta(days=30 * months)).isoformat()
    row = conn.execute(
        "SELECT COUNT(*) as c FROM violations WHERE plate_number = ? AND detected_at >= ?",
        (plate_number.upper(), cutoff),
    ).fetchone()
    conn.close()
    return row["c"] if row else 0


def create_challan(violation_id, plate_number, fine_amount):
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO challans (violation_id, plate_number, fine_amount, issued_at)
           VALUES (?, ?, ?, ?)""",
        (violation_id, plate_number.upper(), fine_amount, datetime.datetime.now().isoformat()),
    )
    conn.commit()
    challan_id = cur.lastrowid
    conn.close()
    return challan_id


def mark_notification_sent(challan_id, sms=False, email=False):
    conn = get_connection()
    if sms:
        conn.execute("UPDATE challans SET sms_sent = 1 WHERE id = ?", (challan_id,))
    if email:
        conn.execute("UPDATE challans SET email_sent = 1 WHERE id = ?", (challan_id,))
    conn.commit()
    conn.close()


def get_challan(challan_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM challans WHERE id = ?", (challan_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_all_challans():
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.id, c.plate_number, c.fine_amount, c.issued_at, c.status,
               v.violation_type, v.location
        FROM challans c JOIN violations v ON c.violation_id = v.id
        ORDER BY c.issued_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]
