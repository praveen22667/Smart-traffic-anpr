# Smart Traffic Radar + ANPR e-Challan System

An end-to-end system that:
1. Detects an approaching vehicle using **radar** (real serial hardware or a built-in simulator).
2. Checks the **traffic signal state** and **lane direction** to flag a **signal jump** or **wrong-route** violation.
3. Captures a frame and runs **real ANPR** (OpenCV plate localization + Tesseract OCR) to read the number plate.
4. Looks up the **registered owner** in a SQLite vehicle database.
5. Auto-generates an **e-challan** (fine), applying a repeat-offender multiplier.
6. Sends the challan to the owner via **SMS** (Twilio) and **email** (SMTP).

This is real, runnable code — not a mockup. ANPR genuinely detects plate regions and runs OCR on real images. SMS/email genuinely send if you provide credentials; otherwise they log to `logs/notifications.log` (dry-run mode) so you can see exactly what would have been sent.

## Folder structure
```
smart_traffic_anpr/
├── main.py                # orchestrator / entry point
├── config.py              # all settings (radar mode, fines, credentials, etc.)
├── database.py             # SQLite: vehicles, violations, challans
├── radar_module.py         # real serial radar interface + simulator
├── signal_state.py         # traffic signal / lane direction provider
├── anpr.py                  # OpenCV + Tesseract number plate recognition
├── violation_detector.py    # signal-jump / wrong-route rule logic
├── challan_generator.py     # fine calculation + challan creation
├── notifier.py               # SMS (Twilio) + email (SMTP) sending
├── seed_demo_data.py         # populates sample vehicles + test plate image
├── requirements.txt
├── data/                     # SQLite DB + generated sample plate image
├── captures/                  # violation images saved here at runtime
└── logs/                       # notifications.log (dry-run messages)
```

## 1. Setup

```bash
cd smart_traffic_anpr
pip install -r requirements.txt --break-system-packages   # omit the flag on non-Debian systems

# Tesseract OCR engine must be installed separately (it's not a Python package):
#   Ubuntu/Debian: sudo apt-get install tesseract-ocr
#   macOS:          brew install tesseract
#   Windows:        https://github.com/UB-Mannheim/tesseract/wiki (installer),
#                   then set TESSERACT_CMD in config.py to the install path.
```

Seed the database with sample vehicle/owner records and generate a synthetic test plate image:
```bash
python3 seed_demo_data.py
```

## 2. Run in simulation mode (no hardware required)

```bash
python3 main.py --cycles 10
```

This runs 10 radar cycles with randomized simulated vehicles. Roughly 40% will trigger a violation, at which point the full pipeline runs: capture -> ANPR -> DB lookup -> challan -> notification (logged to `logs/notifications.log` unless you've configured real SMS/email credentials).

## 3. Run against a real photo of a plate

The included `seed_demo_data.py` generates `data/sample_plate.jpg` automatically, and `main.py` falls back to it whenever no live camera is available (e.g. when running on a server). To test ANPR directly on any photo you have:

```python
import anpr
result = anpr.read_plate_from_image("path/to/your/photo.jpg")
print(result.plate_text)
```

## 4. Connect real radar hardware

Set the radar to serial mode:
```bash
export RADAR_MODE=serial
export RADAR_SERIAL_PORT=/dev/ttyUSB0     # or COM3 on Windows
python3 main.py
```

Your microcontroller (Arduino/ESP32) + radar sensor (e.g. RD-03D mmWave module, or an HB100 Doppler module with a signal-conditioning circuit) must stream one line per reading over USB serial in this exact format:
```
SPEED:42.3,DIST:3.1,DIR:APPROACHING
```
- `SPEED` — vehicle speed in km/h (float)
- `DIST` — distance from the sensor to the vehicle in meters (float)
- `DIR` — `APPROACHING` or `RECEDING`

`radar_module.py` parses this line format directly — no other changes are needed once your firmware outputs it.

## 5. Connect a real camera

By default `CAMERA_SOURCE = 0` (first webcam). To use an IP camera, set:
```bash
export CAMERA_SOURCE="rtsp://<camera-ip>/stream"
```
or point it at a video file path for testing.

## 6. Enable real SMS + email sending

Set these environment variables (or edit `config.py` directly):
```bash
export TWILIO_ACCOUNT_SID="ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
export TWILIO_AUTH_TOKEN="your_auth_token"
export TWILIO_FROM_NUMBER="+1xxxxxxxxxx"

export SMTP_HOST="smtp.gmail.com"
export SMTP_PORT="587"
export SMTP_USERNAME="youraddress@gmail.com"
export SMTP_PASSWORD="your_app_password"     # use an app password, not your real password
```
Without these, the system runs in dry-run mode and writes exactly what it would have sent to `logs/notifications.log`.

## 7. Connecting to the real traffic signal controller

`signal_state.py` currently simulates a signal timer for demo purposes. In a real junction deployment, replace the body of `get_signal_state()` with a read from your actual signal controller (GPIO pin off a relay board, RS-485 read, or an HTTP call to your ATCS/junction API). No other file needs to change — everything downstream only depends on the return value being `"RED"`, `"YELLOW"`, or `"GREEN"`.

## Important notes on real-world deployment

- **Human review before fining**: Real deployed ANPR/radar enforcement systems keep a human review step before finalizing a challan, since OCR misreads and radar false triggers happen (stopped vehicles near the line, emergency vehicles, etc.). Consider adding an admin approval step before `challan_generator.generate_challan()` is called in a production system.
- **Legal compliance**: Actual enforcement deployment requires certification/approval from your local traffic authority (RTO/DMV) and compliance with data privacy law for storing and messaging vehicle owner data.
- **ANPR accuracy**: The bundled Haar cascade + Tesseract pipeline is a solid, genuinely functional baseline. For production-grade accuracy across weather, lighting, and plate formats, consider retraining plate localization with a YOLOv8 model and OCR with a CRNN model trained on your region's plate style.
