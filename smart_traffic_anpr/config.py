"""
config.py
----------
Central configuration for the Smart Traffic Radar + ANPR Challan System.
Edit the values below to match your real hardware / accounts.
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# RADAR SETTINGS
# ---------------------------------------------------------------------------
# Set RADAR_MODE = "serial" to read from a real radar sensor connected over
# USB/UART (e.g. RD-03D, HB100 + microcontroller, or any radar module that
# streams lines like:  "SPEED:42.3,DIST:3.1,DIR:APPROACHING\n")
#
# Set RADAR_MODE = "simulation" to run without hardware (default, safe to
# demo on any laptop).
RADAR_MODE = os.environ.get("RADAR_MODE", "simulation")   # "serial" or "simulation"
RADAR_SERIAL_PORT = os.environ.get("RADAR_SERIAL_PORT", "/dev/ttyUSB0")
RADAR_BAUD_RATE = 9600
STOP_LINE_DISTANCE_M = 2.0     # distance (meters) from sensor that marks the stop line
SPEED_UNIT = "km/h"

# ---------------------------------------------------------------------------
# CAMERA / ANPR SETTINGS
# ---------------------------------------------------------------------------
# CAMERA_SOURCE:
#   0            -> first connected webcam
#   "path/img.jpg" or "path/video.mp4" -> a file (useful for testing/demo)
CAMERA_SOURCE = os.environ.get("CAMERA_SOURCE", 0)
CAPTURES_DIR = os.path.join(BASE_DIR, "captures")
TESSERACT_CMD = os.environ.get("TESSERACT_CMD", "tesseract")  # must be on PATH

# ---------------------------------------------------------------------------
# TRAFFIC SIGNAL SETTINGS
# ---------------------------------------------------------------------------
# In a real deployment this would read the live signal state from the
# junction's traffic light controller (hardwired GPIO / RS-485 / API).
# Here it is exposed as a function you can swap out in signal_state.py
ALLOWED_DIRECTION = "NORTHBOUND"   # the only legal direction of travel on this lane

# ---------------------------------------------------------------------------
# DATABASE
# ---------------------------------------------------------------------------
DATABASE_PATH = os.path.join(BASE_DIR, "data", "traffic_system.db")

# ---------------------------------------------------------------------------
# FINE AMOUNTS (edit to match local traffic law, e.g. Motor Vehicles Act)
# ---------------------------------------------------------------------------
FINE_AMOUNTS = {
    "SIGNAL_JUMP": 1000,
    "WRONG_ROUTE": 500,
}
REPEAT_OFFENDER_MULTIPLIER = 1.5   # applied from the 2nd offense in 12 months onward

# ---------------------------------------------------------------------------
# NOTIFICATIONS (SMS + EMAIL)
# ---------------------------------------------------------------------------
# Leave credentials blank to run in "DRY RUN" mode: messages are logged to
# logs/notifications.log instead of actually being sent. Fill them in with
# real credentials to send live SMS/email.

# --- SMS (Twilio) ---
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER = os.environ.get("TWILIO_FROM_NUMBER", "")

# --- Email (SMTP) ---
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USERNAME = os.environ.get("SMTP_USERNAME", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")   # use an app password, not your login password
SMTP_FROM_ADDR = os.environ.get("SMTP_FROM_ADDR", SMTP_USERNAME)

LOG_DIR = os.path.join(BASE_DIR, "logs")
