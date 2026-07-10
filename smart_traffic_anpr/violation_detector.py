"""
violation_detector.py
------------------------
Pure decision logic that turns (radar reading + signal state + lane
direction) into a violation verdict. Kept separate from radar/camera code
so the rules can be unit-tested and tuned independently.
"""

import config


def check_signal_jump(radar_reading, signal_state):
    """
    A signal jump is flagged when a vehicle is detected AT or BEYOND the
    stop line (distance <= STOP_LINE_DISTANCE_M) while approaching, at the
    moment the signal is RED.
    """
    if signal_state != "RED":
        return False
    if radar_reading.direction != "APPROACHING":
        return False
    return radar_reading.distance_m <= config.STOP_LINE_DISTANCE_M


def check_wrong_route(actual_direction, allowed_direction=None):
    """
    A wrong-route violation is flagged when the vehicle's direction of
    travel does not match the lane's permitted direction.
    """
    allowed_direction = allowed_direction or config.ALLOWED_DIRECTION
    return actual_direction != allowed_direction


def evaluate(radar_reading, signal_state, actual_direction):
    """
    Runs all checks and returns a list of violation type strings, e.g.
    ["SIGNAL_JUMP"], ["WRONG_ROUTE"], both, or [] if no violation.
    """
    violations = []
    if check_signal_jump(radar_reading, signal_state):
        violations.append("SIGNAL_JUMP")
    if check_wrong_route(actual_direction):
        violations.append("WRONG_ROUTE")
    return violations
