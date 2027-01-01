"""Remember the same character of the day across game restarts.

The chosen idol and the date are saved in a small JSON file. On the next
launch the saved idol is reused while the date is still today.
"""

import datetime
import json
import os
import random

from idols import IDOLS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "daily_state.json")


def _read_state(path):
    """Return the saved state, or an empty state if it cannot be read."""
    try:
        with open(path, "r", encoding="utf-8") as state_file:
            state = json.load(state_file)
        if isinstance(state, dict):
            return state
    except (OSError, ValueError):
        pass
    return {}


def _write_state(path, state):
    """Save the date and idol name, creating the folder if needed."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as state_file:
        json.dump(state, state_file, indent=2)
        state_file.write("\n")


def get_daily_idol(today=None, state_file=STATE_FILE, idols=None, rng=None):
    """Return today's idol, reusing the saved one when the date matches.

    The optional arguments make the function easy to test with a temporary
    file, a fixed date and a seeded random generator.
    """
    if idols is None:
        idols = IDOLS
    if today is None:
        today = datetime.date.today()
    if rng is None:
        rng = random

    date_text = today.isoformat()
    state = _read_state(state_file)

    # Use the saved idol when it is from today and still exists in the data.
    if state.get("date") == date_text:
        for idol in idols:
            if idol["name"] == state.get("name"):
                return idol

    # Pick a new idol. Avoid repeating yesterday's idol when possible.
    previous_name = state.get("name")
    choices = [idol for idol in idols if idol["name"] != previous_name]
    if not choices:
        choices = list(idols)

    chosen = rng.choice(choices)
    _write_state(state_file, {"date": date_text, "name": chosen["name"]})
    return chosen
