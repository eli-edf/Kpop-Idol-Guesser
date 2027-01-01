"""Command line entry point for the K-pop Idol Guesser.

This file handles the game loop and user commands. The rules live in
game.py, the data in idols.json, and the display code in display.py.
"""

from daily import get_daily_idol
from display import (
    print_guess,
    print_help,
    print_legend,
    print_suggestions,
    print_welcome,
)
from game import compare_guess, find_idol, normalize_name, pick_random_idol
from idols import IDOLS
from terminal_input import read_guess


def play_again():
    """Ask if the player wants another round. Returns True or False."""
    while True:
        try:
            answer = input("Play again? (y/n): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return False

        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please type 'y' or 'n'.")


def main():
    """Run the game loop until the player quits."""
    print_welcome()

    # The first target of the day stays the same even after restarting.
    target = get_daily_idol()
    history = []  # Each item is {"idol": ..., "rows": ...}

    print_legend()

    while True:
        try:
            raw = read_guess("\nGuess an idol (or 'help'): ")
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            return

        command = raw.strip().lower()

        # Handle the simple text commands first.
        if command in ("quit", "exit", "q"):
            print("Bye!")
            return
        if command in ("help", "h", "?"):
            print_help()
            continue
        if command == "reset":
            target = pick_random_idol(exclude=target)
            history = []
            print("New target picked. All guesses cleared.")
            print_legend()
            continue
        if command == "list":
            print(f"Idols you can guess ({len(IDOLS)} total):")
            for idol in sorted(IDOLS, key=lambda item: item["name"].lower()):
                print(f"  - {idol['name']}")
            continue

        # Anything else is treated as a guess.
        guess = find_idol(raw)
        if guess is None:
            if not print_suggestions(raw):
                print(f"Unknown idol: {raw}. Type 'list' to see the choices.")
            continue

        # Tell the player when fuzzy matching picked a name for them.
        if normalize_name(raw) != normalize_name(guess["name"]):
            print(f"Assuming you meant {guess['name']}.")

        rows = compare_guess(guess, target)
        history.append({"idol": guess, "rows": rows})

        # Reprint the full history so every previous answer stays on screen.
        print()
        for index, entry in enumerate(history, start=1):
            print_guess(index, entry["idol"], entry["rows"])

        # A guess is correct when the name matches the target name.
        if guess["name"] == target["name"]:
            print(f"Correct! The idol was {target['name']}.")
            print(f"You got it in {len(history)} guess(es).")

            if not play_again():
                print("Thanks for playing!")
                return

            # Start a fresh round with a different target.
            target = pick_random_idol(exclude=target)
            history = []
            print("New target picked. Good luck!")
            print_legend()


if __name__ == "__main__":
    main()
