"""All the text, color boxes and photos shown in the terminal.

Keeping the display code in one place makes main.py easier to read and
makes the colored boxes reusable.
"""

import os
import shutil
import sys

import images
from game import CATEGORIES, POSITION_ORDER, suggest_idols
from idols import IDOLS

# ANSI escape codes. They are only used when the output is a real terminal.
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
CYAN = "\x1b[96m"

# Each result gets a background color. Unknown data uses grey so it does not
# look like a wrong answer.
RESULT_STYLES = {
    "correct": "\x1b[42;30m",   # green
    "wrong": "\x1b[41;97m",     # red
    "higher": "\x1b[41;97m",    # red (the value is not correct)
    "lower": "\x1b[41;97m",     # red (the value is not correct)
    "partial": "\x1b[43;30m",   # yellow
    "unknown": "\x1b[100;97m",  # grey
}

# Width of the text inside one category box, not counting the border.
BOX_INNER_WIDTH = 34


def color_enabled():
    """Return True when it is safe and useful to print ANSI colors."""
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def style_for(result):
    """Return the ANSI style for a compare result."""
    if not color_enabled():
        return ""
    return RESULT_STYLES.get(result, "")


def format_value(value):
    """Format values for display, including position lists."""
    if isinstance(value, list):
        if len(value) == 0:
            return "unknown"
        return ", ".join(str(item).title() for item in value)
    if value is None or str(value).strip() == "":
        return "unknown"
    return str(value)


def describe(row):
    """Turn a compare row into text the player can understand."""
    result = row["result"]

    if result == "correct":
        return "correct"
    if result == "higher":
        return "answer is higher"
    if result == "lower":
        return "answer is lower"
    if result == "wrong":
        return "wrong"
    if result == "unknown":
        return "unknown"
    if result == "partial":
        correct_parts = row.get("correct_parts", [])
        if correct_parts:
            return "correct: " + ", ".join(part.title() for part in correct_parts)
        return "wrong"
    return "wrong"


def fit(text, width):
    """Cut or pad text so it exactly fills one box line."""
    text = str(text)
    if len(text) > width:
        return text[:width - 1] + "\u2026"
    return text.ljust(width)


def category_box(row):
    """Create the colored box lines for one category row."""
    label = row["field"].replace("_", " ").title()
    value = format_value(row["value"])
    hint = describe(row)

    plain_lines = [
        "\u250c" + "\u2500" * BOX_INNER_WIDTH + "\u2510",
        "\u2502" + fit(f"{label}: {value}", BOX_INNER_WIDTH) + "\u2502",
        "\u2502" + fit(hint, BOX_INNER_WIDTH) + "\u2502",
        "\u2514" + "\u2500" * BOX_INNER_WIDTH + "\u2518",
    ]

    style = style_for(row["result"])
    if not style:
        return plain_lines
    return [style + line + RESET for line in plain_lines]


def box_grid(rows):
    """Arrange category boxes in a grid that fits the terminal width."""
    boxes = [category_box(row) for row in rows]

    # Pick 1-3 columns depending on the terminal width.
    terminal_width = shutil.get_terminal_size((80, 24)).columns
    per_box = BOX_INNER_WIDTH + 4
    columns = max(1, min(3, terminal_width // per_box))

    lines = []
    for start in range(0, len(boxes), columns):
        group = boxes[start:start + columns]
        height = max(len(box) for box in group)
        for line_number in range(height):
            parts = []
            for box in group:
                if line_number < len(box):
                    parts.append(box[line_number])
                else:
                    parts.append(" " * (BOX_INNER_WIDTH + 2))
            lines.append("  ".join(parts))
        lines.append("")
    return lines


def print_welcome():
    """Show a short introduction and the available commands."""
    print("=" * 50)
    print("        K-pop Idol Guesser")
    print("=" * 50)
    print("Guess the secret K-pop idol.")
    print(f"There are {len(IDOLS)} idols to guess.")
    print("The first round each day is a persistent character of the day.")
    print("Start typing a name and use the arrow keys to pick a suggestion.")
    print("\nCommands: 'list', 'reset', 'help', 'quit'")


def print_legend():
    """Explain the categories, colors and hints once per round."""
    labels = [field.replace("_", " ").title() for field in CATEGORIES]
    positions = [position.title() for position in POSITION_ORDER]

    print("\nCategory legend:")
    print("  Categories: " + ", ".join(labels))
    print("  Position order: " + ", ".join(positions))
    print("  Box colors:")
    print("    green  - correct")
    print("    red    - wrong, or try a higher/lower value")
    print("    yellow - position is partly correct")
    print("    grey   - data is unknown")


def print_help():
    """Explain the commands again at any time."""
    print("\nCommands:")
    print("  list   - show every idol you can guess")
    print("  reset  - start over with a new secret idol")
    print("  help   - show this message")
    print("  quit   - leave the game")
    print("\nAutocomplete:")
    print("  Type part of a name, then use Up/Down and Enter to pick one.")


def print_suggestions(raw):
    """Show a list of possible guesses for the typed text."""
    suggestions = suggest_idols(raw)
    if not suggestions:
        return False

    print(f"No exact match for '{raw}'. Possible guesses:")
    for name in suggestions:
        print(f"  - {name}")
    print("Type one of the names above, or 'list' to see all idols.")
    return True


def print_guess(number, idol, rows):
    """Print one guess with its photo and colored category boxes."""
    print(f"{BOLD if color_enabled() else ''}Guess {number}: {idol['name']}{RESET if color_enabled() else ''}")

    # Show the photo above the boxes. If the file is missing we simply skip it.
    image_lines = images.render_idol_image(idol, width=30, color=color_enabled())
    if image_lines:
        for line in image_lines:
            print(line)
        print()

    for line in box_grid(rows):
        print(line)
