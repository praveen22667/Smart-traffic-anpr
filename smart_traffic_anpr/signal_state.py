"""
signal_state.py
-----------------
Provides the current traffic signal state and lane direction.

In a real junction deployment, replace `get_signal_state()` with a call to
the actual signal controller — e.g. reading a GPIO pin wired to the red/
green lamp relay, or querying the junction's ATCS (Adaptive Traffic Control
System) API over the network. Everything else in this project only depends
on this function returning "RED", "YELLOW", or "GREEN".
"""

import random

_state_cycle = ["GREEN", "GREEN", "GREEN", "YELLOW", "RED", "RED", "RED", "RED"]
_index = 0


def get_signal_state():
    """
    Returns the current signal state as one of: "RED", "YELLOW", "GREEN".

    Demo behavior: cycles through a repeating pattern to simulate a real
    signal timer. Replace this function body with real hardware/API reads
    for production use.
    """
    global _index
    state = _state_cycle[_index % len(_state_cycle)]
    _index += 1
    return state


def get_vehicle_direction_from_sensor():
    """
    Placeholder for a lane-direction sensor (e.g. a second radar/IR beam
    pair, or direction inferred from consecutive radar distance readings).
    Returns "NORTHBOUND" or "SOUTHBOUND" for this demo lane.
    """
    return random.choice(["NORTHBOUND", "NORTHBOUND", "NORTHBOUND", "SOUTHBOUND"])
