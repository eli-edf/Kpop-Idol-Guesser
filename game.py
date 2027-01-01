"""Game logic for the K-pop Idol Guesser.

This file only handles the rules: picking a target, finding guesses and
comparing a guess to the target. It does not print anything, which keeps
the logic easy to test and reuse.
"""

import difflib
import random

from idols import IDOLS

# Fields compared as numbers. Higher/lower hints help guide the next guess.
NUMERIC_FIELDS = ["age", "height", "debut_year"]

# Birthday is compared as month/day only.
# January 1 is the highest (earliest in year), December 31 is the lowest.
BIRTHDAY_FIELD = "birthday"

# Position is special because an idol can have more than one role.
POSITION_FIELD = "position"

# All fields in the order we want to show them on screen.
CATEGORIES = [
    "gender",
    "age",
    "height",
    "group",
    "debut_year",
    "birthday",
    "company",
    "animal",
    "born_in",
    "position",
]

# Values that mean we could not confirm the information.
UNKNOWN_VALUES = {"unknown", "n/a", "none", "", "?"}

# The only position values used for comparisons, in display order.
POSITION_ORDER = ["leader", "vocalist", "rapper", "dancer", "visual", "maknae"]

# Common ways of writing each role. The game always stores the short name
# on the right so that, for example, "main vocalist" and "vocalist" match.
POSITION_ALIASES = {
    "leader": "leader",
    "vocalist": "vocalist",
    "main vocalist": "vocalist",
    "lead vocalist": "vocalist",
    "sub vocalist": "vocalist",
    "vocal": "vocalist",
    "singer": "vocalist",
    "rapper": "rapper",
    "main rapper": "rapper",
    "lead rapper": "rapper",
    "sub rapper": "rapper",
    "dancer": "dancer",
    "main dancer": "dancer",
    "lead dancer": "dancer",
    "sub dancer": "dancer",
    "visual": "visual",
    "maknae": "maknae",
    "youngest": "maknae",
}


def pick_random_idol(exclude=None):
    """Return a random idol, optionally avoiding one idol (for reset)."""
    possible = [idol for idol in IDOLS if idol is not exclude]
    return random.choice(possible)


def normalize_name(value):
    """Make a name easier to compare by removing case, spaces and punctuation."""
    if value is None:
        return ""
    return "".join(char for char in str(value).lower() if char.isalnum())


def idol_names(idol):
    """Return an idol's name plus any aliases used for matching."""
    return [idol["name"]] + list(idol.get("aliases", []))


def find_idol(name):
    """Find an idol by name, alias, unique prefix or a close spelling.

    Returns None when nothing is close enough. The last step uses Python's
    built-in difflib, so no extra library is needed for fuzzy matching.
    """
    wanted = normalize_name(name)
    if not wanted:
        return None

    # First try an exact match on a real name (ignoring case, spaces and
    # punctuation). Real names come first so an alias cannot steal a guess
    # when two idols share the same name.
    for idol in IDOLS:
        if normalize_name(idol["name"]) == wanted:
            return idol

    # Then try exact aliases.
    for idol in IDOLS:
        for alias in idol.get("aliases", []):
            if normalize_name(alias) == wanted:
                return idol

    # Then accept a name that is an unambiguous prefix of one idol.
    prefix_matches = [
        idol
        for idol in IDOLS
        if any(normalize_name(candidate).startswith(wanted) for candidate in idol_names(idol))
    ]
    if len(prefix_matches) == 1:
        return prefix_matches[0]

    # When several idols share the prefix, let the caller show the
    # autocomplete list instead of guessing one at random.
    if len(prefix_matches) > 1:
        return None

    # Finally try a close spelling such as "Jungkookk". Real names win over
    # aliases when both would produce the same normalized spelling.
    name_lookup = {}
    for idol in IDOLS:
        for candidate in idol_names(idol):
            key = normalize_name(candidate)
            if key not in name_lookup or candidate == idol["name"]:
                name_lookup[key] = idol

    close_names = difflib.get_close_matches(wanted, list(name_lookup), n=1, cutoff=0.6)
    if close_names:
        return name_lookup[close_names[0]]
    return None


def suggest_idols(text, limit=5):
    """Return a list of likely idol names for autocomplete.

    Names that start with the typed text come first, then close spellings.
    """
    wanted = normalize_name(text)
    if not wanted:
        return []

    scored = []
    for idol in IDOLS:
        best_score = 0.0
        for candidate in idol_names(idol):
            normalized = normalize_name(candidate)
            if not normalized:
                continue

            is_real_name = candidate == idol["name"]
            if normalized.startswith(wanted):
                # A prefix match is a very strong autocomplete hint.
                # Prefer the idol's real name over a longer alias.
                best_score = max(best_score, 1.0 if is_real_name else 0.95)
            elif is_real_name:
                # Only use fuzzy spelling on real names, not aliases, so the
                # suggestion list stays short and easy to read.
                best_score = max(
                    best_score,
                    difflib.SequenceMatcher(None, wanted, normalized).ratio(),
                )

        # Keep only useful suggestions, not every idol in the database.
        if best_score >= 0.6:
            scored.append((best_score, idol["name"]))

    # Highest score first; alphabetical order breaks ties.
    scored.sort(key=lambda item: (-item[0], item[1].lower()))

    suggestions = []
    for _, idol_name in scored:
        if idol_name not in suggestions:
            suggestions.append(idol_name)
        if len(suggestions) >= limit:
            break
    return suggestions


def is_unknown(value):
    """Return True when a value is missing or marked as unknown."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip().lower() in UNKNOWN_VALUES
    if isinstance(value, list):
        return len(value) == 0 or all(is_unknown(item) for item in value)
    return False


def birthday_day_number(birthday):
    """Convert 'Month Day' into a day number (Jan 1 = 1, Dec 31 = 366)."""
    # Fixed mapping for a leap year so Feb 29 can be represented if needed.
    month_days = {
        "January": 0,
        "February": 31,
        "March": 60,
        "April": 91,
        "May": 121,
        "June": 152,
        "July": 182,
        "August": 213,
        "September": 244,
        "October": 274,
        "November": 305,
        "December": 335,
    }
    try:
        month_name, day_text = birthday.strip().split()
        return month_days[month_name] + int(day_text)
    except Exception:
        # If birthday data is malformed, treat it as unknown.
        return None


def compare_numeric(guess_value, target_value):
    """Compare two numbers and return correct/higher/lower/unknown."""
    if is_unknown(guess_value) or is_unknown(target_value):
        return "unknown"

    try:
        guess_number = float(guess_value)
        target_number = float(target_value)
    except (TypeError, ValueError):
        # Numbers stored as text that cannot be converted are unknown.
        return "unknown"

    if guess_number == target_number:
        return "correct"
    if guess_number < target_number:
        return "higher"
    return "lower"


def compare_birthday(guess_value, target_value):
    """Compare birthdays where earlier in the year is higher."""
    guess_day = None if is_unknown(guess_value) else birthday_day_number(guess_value)
    target_day = None if is_unknown(target_value) else birthday_day_number(target_value)

    if guess_day is None or target_day is None:
        return "unknown"
    if guess_day == target_day:
        return "correct"
    # Smaller day number means earlier in year, which counts as higher.
    if target_day < guess_day:
        return "higher"
    return "lower"


def normalize_position_name(role):
    """Turn one role name into a canonical position, or None if not a role."""
    text = str(role).strip().lower()
    if text in POSITION_ALIASES:
        return POSITION_ALIASES[text]

    # Also handle longer labels such as "main vocalist and dancer".
    for position in POSITION_ORDER:
        if position in text:
            return position
    return None


def normalize_positions(value):
    """Turn a position value into a clean list in the canonical order."""
    if isinstance(value, list):
        items = value
    elif is_unknown(value):
        items = []
    else:
        # Allow a simple string like "vocalist, dancer" just in case.
        items = []
        for separator in ("/", "&"):
            value = str(value).replace(separator, ",")
        items = str(value).split(",")

    found = set()
    for item in items:
        if is_unknown(item):
            continue
        position = normalize_position_name(item)
        if position is not None:
            found.add(position)

    # Always return the same order so comparisons and display are predictable.
    return [position for position in POSITION_ORDER if position in found]


def compare_position(guess_value, target_value):
    """Compare positions and report only the roles that are correct."""
    guess_positions = normalize_positions(guess_value)
    target_positions = set(normalize_positions(target_value))

    if not guess_positions or not target_positions:
        return "unknown", []

    correct_positions = [p for p in guess_positions if p in target_positions]

    # A full match is correct; some overlap is a partial match.
    if set(guess_positions) == target_positions:
        return "correct", correct_positions
    if correct_positions:
        return "partial", correct_positions
    return "wrong", []


def normalize_text(value):
    """Make plain text values comparable without changing how they display."""
    return str(value).strip().lower()


def compare_guess(guess, target):
    """Compare a guessed idol to the target idol.

    Returns a list of rows, one per category, like:
        {"field": "age", "value": 31, "result": "higher", "correct_parts": []}

    "result" is one of:
        "correct" - exact match
        "higher"  - the target value is higher than the guess
        "lower"   - the target value is lower than the guess
        "wrong"   - does not match
        "partial" - some position roles match (correct_parts lists them)
        "unknown" - missing/unknown data, no higher/lower hint
    """
    rows = []

    for field in CATEGORIES:
        guess_value = guess.get(field, "unknown")
        target_value = target.get(field, "unknown")
        correct_parts = []

        if field in NUMERIC_FIELDS:
            result = compare_numeric(guess_value, target_value)
            row_value = guess_value
        elif field == BIRTHDAY_FIELD:
            result = compare_birthday(guess_value, target_value)
            row_value = guess_value
        elif field == POSITION_FIELD:
            result, correct_parts = compare_position(guess_value, target_value)
            # Show and compare positions in the canonical order.
            row_value = normalize_positions(guess_value)
        else:
            # Normal text values: correct, wrong, or unknown.
            if is_unknown(guess_value) or is_unknown(target_value):
                result = "unknown"
            elif normalize_text(guess_value) == normalize_text(target_value):
                result = "correct"
            else:
                result = "wrong"
            row_value = guess_value

        rows.append(
            {
                "field": field,
                "value": row_value,
                "result": result,
                "correct_parts": correct_parts,
            }
        )

    return rows
