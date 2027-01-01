"""Read a guess with a simple arrow-key autocomplete list.

This uses the standard library only. When the program is not running in a
real terminal (for example in a test), it falls back to normal input().
"""

import os
import select
import sys

from game import suggest_idols


def _read_key(file_descriptor):
    """Read one key press, including arrow-key escape sequences."""
    # Read from the file descriptor directly. Using sys.stdin.read() can
    # buffer extra characters, which makes the arrow-key sequence unreliable.
    first = os.read(file_descriptor, 1).decode(errors="ignore")
    if first != "\x1b":
        return first

    # Arrow keys and other special keys start with ESC and then send a short
    # sequence such as "[A". Wait a tiny moment for the rest of the sequence.
    sequence = first
    while len(sequence) < 3:
        ready, _, _ = select.select([file_descriptor], [], [], 0.01)
        if not ready:
            break
        sequence += os.read(file_descriptor, 1).decode(errors="ignore")
    return sequence


def _draw(prompt, buffer, suggestions, selected, selecting):
    """Draw the input line plus the autocomplete list. Returns line count."""
    sys.stdout.write("\r\x1b[J")
    sys.stdout.write(prompt + buffer)

    for index, name in enumerate(suggestions):
        marker = "> " if selecting and index == selected else "  "
        text = marker + name
        if selecting and index == selected:
            text = "\x1b[7m" + text + "\x1b[0m"
        sys.stdout.write("\n" + text)

    sys.stdout.flush()
    return len(suggestions)


def read_guess(prompt):
    """Read one line, letting the player choose suggestions with Up/Down."""
    # A normal input() is enough when there is no interactive terminal.
    try:
        import termios
        import tty
    except ImportError:
        return input(prompt)

    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return input(prompt)

    file_descriptor = sys.stdin.fileno()
    old_settings = termios.tcgetattr(file_descriptor)

    buffer = ""
    cursor = 0
    selected = 0
    selecting = False
    drawn_lines = 0

    try:
        tty.setraw(file_descriptor)

        while True:
            suggestions = suggest_idols(buffer, limit=5) if buffer.strip() else []
            if suggestions:
                selected = min(selected, len(suggestions) - 1)
            else:
                selected = 0
                selecting = False

            # Move back to the input line, clear the old suggestions and draw.
            if drawn_lines:
                sys.stdout.write(f"\x1b[{drawn_lines}A")
            drawn_lines = _draw(prompt, buffer, suggestions, selected, selecting)

            key = _read_key(file_descriptor)

            if key in ("\r", "\n"):
                # Enter accepts the highlighted suggestion only after the
                # player has actually used an arrow key to choose one.
                if selecting and suggestions:
                    buffer = suggestions[selected]
                break

            if key == "\x03":  # Ctrl+C
                raise KeyboardInterrupt
            if key == "\x04":  # Ctrl+D
                if not buffer:
                    raise EOFError
            elif key in ("\x7f", "\b"):
                if cursor > 0:
                    buffer = buffer[:cursor - 1] + buffer[cursor:]
                    cursor -= 1
                selecting = False
            elif key == "\t":
                if suggestions:
                    if not selecting:
                        selected = 0
                    buffer = suggestions[selected]
                    cursor = len(buffer)
                    selecting = False
            elif key == "\x1b[A":  # Up
                if suggestions:
                    if not selecting:
                        selected = 0
                    else:
                        selected = (selected - 1) % len(suggestions)
                    selecting = True
            elif key == "\x1b[B":  # Down
                if suggestions:
                    if not selecting:
                        selected = 0
                    else:
                        selected = (selected + 1) % len(suggestions)
                    selecting = True
            elif key == "\x1b[D":  # Left
                cursor = max(0, cursor - 1)
            elif key == "\x1b[C":  # Right
                cursor = min(len(buffer), cursor + 1)
            elif key in ("\x1b[H", "\x1b[1~"):  # Home
                cursor = 0
            elif key in ("\x1b[F", "\x1b[4~"):  # End
                cursor = len(buffer)
            elif key == "\x1b":  # Plain Escape
                selecting = False
            elif key.isprintable():
                buffer = buffer[:cursor] + key + buffer[cursor:]
                cursor += 1
                selecting = False

        # Leave only the final answer on the input line.
        if drawn_lines:
            sys.stdout.write(f"\x1b[{drawn_lines}A")
        sys.stdout.write("\r\x1b[J" + prompt + buffer + "\n")
        sys.stdout.flush()
        return buffer

    finally:
        termios.tcsetattr(file_descriptor, termios.TCSADRAIN, old_settings)
