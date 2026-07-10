"""
radar_module.py
-----------------
Interfaces with a radar sensor to detect approaching/crossing vehicles.

REAL HARDWARE MODE ("serial"):
    Works with any radar module (e.g. RD-03D mmWave radar, HB100 Doppler
    module + microcontroller, or a commercial traffic radar unit) that is
    wired to a microcontroller (Arduino/ESP32) which streams one reading
    per line over USB serial, formatted as:

        SPEED:<float_kmh>,DIST:<float_meters>,DIR:<APPROACHING|RECEDING>

    Example Arduino-side sketch logic (not included here, but this is the
    expected serial output your firmware should produce):
        Serial.print("SPEED:"); Serial.print(speed);
        Serial.print(",DIST:"); Serial.print(distance);
        Serial.print(",DIR:"); Serial.println(direction);

SIMULATION MODE ("simulation"):
    Generates realistic randomized vehicle-approach events so the full
    pipeline (violation logic, ANPR, database, challan, notification) can
    be demonstrated and tested without any physical radar hardware.
"""

import random
import time
import re
import config


class RadarReading:
    def __init__(self, speed_kmh, distance_m, direction):
        self.speed_kmh = speed_kmh
        self.distance_m = distance_m
        self.direction = direction  # "APPROACHING" or "RECEDING"
        self.timestamp = time.time()

    def __repr__(self):
        return f"<RadarReading speed={self.speed_kmh}km/h dist={self.distance_m}m dir={self.direction}>"


class SerialRadar:
    """Reads live readings from a real radar sensor over a serial port."""

    LINE_PATTERN = re.compile(
        r"SPEED:([\d.]+),DIST:([\d.]+),DIR:(APPROACHING|RECEDING)"
    )

    def __init__(self, port=None, baud=None):
        import serial  # imported here so simulation mode never requires pyserial hardware access
        self.port = port or config.RADAR_SERIAL_PORT
        self.baud = baud or config.RADAR_BAUD_RATE
        self.ser = serial.Serial(self.port, self.baud, timeout=2)

    def read(self):
        """Blocks until one valid reading line is received, or returns None on timeout."""
        line = self.ser.readline().decode("utf-8", errors="ignore").strip()
        match = self.LINE_PATTERN.search(line)
        if not match:
            return None
        speed, dist, direction = match.groups()
        return RadarReading(float(speed), float(dist), direction)

    def close(self):
        self.ser.close()


class SimulatedRadar:
    """Generates plausible radar readings without any hardware, for demo/testing."""

    def __init__(self, violation_probability=0.4):
        self.violation_probability = violation_probability

    def read(self):
        """Simulates one vehicle passing the sensor."""
        time.sleep(1)  # pace the simulation so output is readable
        make_violator = random.random() < self.violation_probability

        if make_violator:
            speed = round(random.uniform(35, 70), 1)      # speeding through the junction
            distance = round(random.uniform(0.0, config.STOP_LINE_DISTANCE_M - 0.1), 2)  # past stop line
        else:
            speed = round(random.uniform(10, 30), 1)
            distance = round(random.uniform(config.STOP_LINE_DISTANCE_M, 8.0), 2)

        direction = random.choice(["APPROACHING", "APPROACHING", "APPROACHING", "RECEDING"])
        return RadarReading(speed, distance, direction)

    def close(self):
        pass


def get_radar():
    """Factory: returns the correct radar interface based on config.RADAR_MODE."""
    if config.RADAR_MODE == "serial":
        return SerialRadar()
    return SimulatedRadar()
