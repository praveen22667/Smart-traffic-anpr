"""
anpr.py
--------
Automatic Number Plate Recognition using real computer-vision techniques:

  1. Plate localization  -> OpenCV Haar Cascade (haarcascade_russian_plate_number.xml,
                             shipped with OpenCV) finds candidate plate regions in the
                             frame. This cascade generalizes well to most rectangular
                             plates worldwide, not just Russian plates.
  2. Preprocessing       -> grayscale, bilateral filter (denoise, keep edges),
                             adaptive threshold to boost character contrast.
  3. Text extraction     -> Tesseract OCR (pytesseract), restricted to a
                             plate-friendly whitelist of characters.
  4. Cleanup             -> regex strips anything that is not alphanumeric,
                             since plates are alphanumeric only.

This is real OCR, not a mock — point it at any clear photo of a vehicle
plate (front-on, reasonably lit) and it will attempt genuine recognition.
Accuracy on live/rotated/low-light camera feeds varies, as with any ANPR
system; para production use you would fine-tune with a model such as
YOLOv8 for plate detection + a CRNN for recognition instead of Haar+Tesseract.
"""

import os
import re
import cv2
import pytesseract
import config

pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD

_CASCADE_PATH = os.path.join(cv2.data.haarcascades, "haarcascade_russian_plate_number.xml")
_plate_cascade = cv2.CascadeClassifier(_CASCADE_PATH)


class ANPRResult:
    def __init__(self, plate_text, confidence_note, plate_crop_path, full_frame_path):
        self.plate_text = plate_text
        self.confidence_note = confidence_note
        self.plate_crop_path = plate_crop_path
        self.full_frame_path = full_frame_path

    def __repr__(self):
        return f"<ANPRResult plate='{self.plate_text}'>"


def _clean_plate_text(raw_text):
    """Keep only alphanumerics, uppercase, strip whitespace/newlines."""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw_text)
    return cleaned.upper()


def _locate_plate_region(gray_frame):
    """
    Returns the (x, y, w, h) bounding box of the most likely plate region,
    or None if no candidate was found.
    """
    plates = _plate_cascade.detectMultiScale(
        gray_frame, scaleFactor=1.1, minNeighbors=4, minSize=(60, 20)
    )
    if len(plates) == 0:
        return None
    # Heuristic: assume the largest detected rectangle is the real plate
    plates = sorted(plates, key=lambda r: r[2] * r[3], reverse=True)
    return tuple(plates[0])


def _preprocess_for_ocr(plate_img):
    gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 11, 17, 17)
    gray = cv2.resize(gray, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_CUBIC)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return thresh


def read_plate_from_image(image_path, save_dir=None):
    """
    Full pipeline on a single image file:
        locate plate -> crop -> preprocess -> OCR -> clean text

    Returns an ANPRResult. If no plate region is found by the cascade,
    falls back to running OCR on the whole frame (useful for already
    tightly-cropped test images).
    """
    save_dir = save_dir or config.CAPTURES_DIR
    os.makedirs(save_dir, exist_ok=True)

    frame = cv2.imread(image_path)
    if frame is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    region = _locate_plate_region(gray)

    base_name = os.path.splitext(os.path.basename(image_path))[0]
    full_frame_path = os.path.join(save_dir, f"{base_name}_frame.jpg")
    cv2.imwrite(full_frame_path, frame)

    if region is not None:
        x, y, w, h = region
        pad = 5
        y1, y2 = max(0, y - pad), min(frame.shape[0], y + h + pad)
        x1, x2 = max(0, x - pad), min(frame.shape[1], x + w + pad)
        plate_crop = frame[y1:y2, x1:x2]
        confidence_note = "plate region located via Haar cascade"
    else:
        plate_crop = frame
        confidence_note = "no plate region detected; OCR ran on full frame"

    plate_crop_path = os.path.join(save_dir, f"{base_name}_plate.jpg")
    cv2.imwrite(plate_crop_path, plate_crop)

    processed = _preprocess_for_ocr(plate_crop)
    ocr_config = "--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    raw_text = pytesseract.image_to_string(processed, config=ocr_config)
    plate_text = _clean_plate_text(raw_text)

    return ANPRResult(plate_text, confidence_note, plate_crop_path, full_frame_path)


def capture_frame_from_camera(camera_source=None, save_path=None):
    """
    Grabs a single frame from a live camera (webcam or IP camera) or a
    video file, saves it to disk, and returns the saved path. Use this in
    main.py at the moment a violation is detected.
    """
    camera_source = camera_source if camera_source is not None else config.CAMERA_SOURCE
    save_path = save_path or os.path.join(config.CAPTURES_DIR, "live_capture.jpg")
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    cap = cv2.VideoCapture(camera_source)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera/source: {camera_source}")

    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError("Failed to read a frame from the camera/source")

    cv2.imwrite(save_path, frame)
    return save_path
