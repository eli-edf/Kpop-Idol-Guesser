"""The idol database used by the game.

The data lives in idols.json so it can be edited without touching Python
code. Each idol has a "source" field that records where the values came
from, which makes later updates easier to trace.
"""

import json
import os

# Path to the JSON file that sits next to this Python file.
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "idols.json")


def load_idols(path=DATA_FILE):
    """Read the JSON data file and return the metadata and idol list."""
    with open(path, "r", encoding="utf-8") as data_file:
        data = json.load(data_file)

    # "idols" is the list used everywhere else in the game.
    # The rest of the JSON (description, source note, position order) is
    # kept in DATA_METADATA so it can be displayed or checked if needed.
    return data, data["idols"]


DATA_METADATA, IDOLS = load_idols()
