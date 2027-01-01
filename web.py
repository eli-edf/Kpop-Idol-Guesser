"""Browser version of the K-pop Idol Guesser.

Run ``python3 web.py`` and open http://localhost:8000 in a browser.

The page is built on the server with Python's standard library. All game
rules still live in game.py, so this file only turns the results into HTML.
No JavaScript or extra packages are needed.
"""

import html
import os
import subprocess
import time
import webbrowser
import secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import images
from daily import get_daily_idol
from display import describe, format_value
from game import (
    CATEGORIES,
    compare_guess,
    find_idol,
    normalize_name,
    pick_random_idol,
    suggest_idols,
)
from idols import IDOLS

# The port can be changed with: PORT=9000 python3 web.py
PORT = int(os.environ.get("PORT", "8000"))


class Game:
    """Keep one browser game in memory."""

    def __init__(self):
        # The first target each day is the persistent character of the day.
        self.target = get_daily_idol()
        self.history = []  # Each item is {"idol": ..., "rows": ...}
        self.message = ""

    def reset(self):
        """Start a new round with a different target."""
        self.target = pick_random_idol(exclude=self.target)
        self.history = []
        self.message = "New target picked. Good luck!"

    def guess(self, raw):
        """Check one guess and add it to the history."""
        text = raw.strip()
        if not text:
            self.message = "Type a name first."
            return

        guess = find_idol(text)
        if guess is None:
            # Show close choices instead of silently failing.
            suggestions = suggest_idols(text, limit=5)
            if suggestions:
                self.message = (
                    f"No exact match for '{text}'. Try: "
                    + ", ".join(suggestions)
                )
            else:
                self.message = f"Unknown idol: {text}."
            return

        rows = compare_guess(guess, self.target)
        self.history.append({"idol": guess, "rows": rows})

        if guess["name"] == self.target["name"]:
            self.message = (
                f"Correct! The idol was {self.target['name']}. "
                f"You got it in {len(self.history)} guess(es)."
            )
        elif normalize_name(text) != normalize_name(guess["name"]):
            self.message = f"Assuming you meant {guess['name']}."
        else:
            self.message = f"Guess {len(self.history)}: {guess['name']}."


def escape(value):
    """Make text safe to place inside the HTML page."""
    return html.escape(str(value))


def photo_html(idol):
    """Show the local photo if we have one, otherwise show initials."""
    path = images.image_path(idol)
    if os.path.exists(path):
        filename = os.path.basename(path)
        return (
            f'<img class="photo" src="/images/{escape(filename)}" '
            f'alt="{escape(idol["name"])}">'
        )

    initials = "".join(part[0] for part in idol["name"].split()[:2]).upper()
    return f'<div class="photo placeholder">{escape(initials)}</div>'


def card_html(row):
    """Turn one compare row into a small colored card."""
    label = row["field"].replace("_", " ").title()
    value = format_value(row["value"])
    hint = describe(row)
    return (
        f'<div class="card {row["result"]}">'
        f'<div class="label">{escape(label)}</div>'
        f'<div class="value">{escape(value)}</div>'
        f'<div class="hint">{escape(hint)}</div>'
        "</div>"
    )


def history_html(game):
    """Build every previous guess, so the whole history stays on screen."""
    if not game.history:
        return '<p class="empty">No guesses yet. Try a name below.</p>'

    parts = []
    for number, entry in enumerate(game.history, start=1):
        idol = entry["idol"]
        cards = "".join(card_html(row) for row in entry["rows"])
        parts.append(
            '<section class="guess">'
            f'<h2>Guess {number}: {escape(idol["name"])}</h2>'
            '<div class="guess-body">'
            f"{photo_html(idol)}"
            f'<div class="cards">{cards}</div>'
            "</div>"
            "</section>"
        )
    return "".join(parts)


def datalist_html():
    """Give the browser a native autocomplete list of every idol name."""
    options = "".join(
        f'<option value="{escape(idol["name"])}">'
        for idol in sorted(IDOLS, key=lambda item: item["name"].lower())
    )
    return f'<datalist id="idol-names">{options}</datalist>'


def legend_html():
    """Explain the categories and the card colors."""
    labels = "".join(
        f'<span class="chip">{escape(field.replace("_", " ").title())}</span>'
        for field in CATEGORIES
    )
    return (
        '<div class="legend">'
        f"<strong>Categories:</strong><br>{labels}"
        '<p><span class="chip correct">green</span> correct '
        '<span class="chip wrong">red</span> wrong or higher/lower '
        '<span class="chip partial">yellow</span> partly correct '
        '<span class="chip unknown">grey</span> unknown</p>'
        "</div>"
    )


def render_page(game):
    """Build the full HTML page from the current game state."""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>K-pop Idol Guesser</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
    background: #11131a;
    color: #eef1ff;
  }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 24px; }}
  h1 {{ margin: 0 0 4px; }}
  h2 {{ font-size: 17px; margin: 0 0 10px; }}
  .sub {{ color: #9aa3b2; margin-top: 0; }}
  .message {{
    padding: 10px 14px;
    border-radius: 10px;
    background: #1c2030;
    border: 1px solid #2d3448;
    min-height: 1.5em;
  }}
  .guess-form {{ display: flex; gap: 8px; margin: 16px 0 10px; }}
  input {{
    flex: 1;
    padding: 12px;
    border-radius: 10px;
    border: 1px solid #39415a;
    background: #171b27;
    color: #fff;
    font-size: 16px;
  }}
  button {{
    padding: 12px 18px;
    border: 0;
    border-radius: 10px;
    background: #5865f2;
    color: white;
    font-size: 16px;
    cursor: pointer;
  }}
  button.secondary {{ background: #2d3448; }}
  .legend {{ margin: 14px 0; color: #c7cddf; }}
  .chip {{
    display: inline-block;
    padding: 2px 8px;
    margin: 2px;
    border-radius: 999px;
    background: #2d3448;
    font-size: 12px;
  }}
  .guess {{
    margin-top: 22px;
    border-top: 1px solid #2d3448;
    padding-top: 12px;
  }}
  .guess-body {{ display: flex; gap: 16px; align-items: flex-start; }}
  .photo {{
    width: 120px;
    height: 150px;
    object-fit: cover;
    border-radius: 12px;
    background: #1c2030;
    flex: 0 0 auto;
  }}
  .placeholder {{
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 36px;
    font-weight: 700;
    color: #5865f2;
  }}
  .cards {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 8px;
    flex: 1;
  }}
  .card {{ padding: 10px; border-radius: 10px; min-height: 74px; }}
  .card .label {{
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: .08em;
    opacity: .75;
  }}
  .card .value {{ font-size: 15px; font-weight: 700; margin: 3px 0; word-break: break-word; }}
  .card .hint {{ font-size: 12px; opacity: .9; }}
  .correct {{ background: #1f7a4d; }}
  .wrong, .higher, .lower {{ background: #8a2b2b; }}
  .partial {{ background: #9a7018; }}
  .unknown {{ background: #3b4152; }}
  .empty {{ color: #9aa3b2; }}
  @media (max-width: 600px) {{
    main {{
      padding: 14px;
    }}

    h1 {{
      font-size: 25px;
    }}

    .guess-form {{
      flex-direction: column;
    }}

    .guess-form input,
    .guess-form button,
    form button {{
      width: 100%;
      min-height: 48px;
    }}

    .guess-body {{
      flex-direction: column;
    }}

    .photo {{
      width: 100%;
      max-width: 180px;
      height: 180px;
    }}

    .cards {{
      width: 100%;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }}

    .card {{
      min-height: 85px;
    }}

    .card .value {{
      font-size: 14px;
    }}
  }}

</style>
</head>
<body>
<main>
  <h1>K-pop Idol Guesser</h1>
  <p class="sub">{len(IDOLS)} idols to guess. The first round each day is the character of the day.</p>

  <div class="message">{escape(game.message)}</div>

  <form class="guess-form" method="post" action="/guess">
    <input name="guess" list="idol-names" placeholder="Type an idol name..."
           autocomplete="off" autofocus>
    <button type="submit">Guess</button>
  </form>
  {datalist_html()}

  <form method="post" action="/reset">
    <button class="secondary" type="submit">New target</button>
  </form>

  {legend_html()}
  {history_html(game)}
</main>
</body>
</html>
"""

# Store a separate game for each visitor.
SESSIONS = {}

class Handler(BaseHTTPRequestHandler):
    """Serve a separate game to each visitor."""

    def get_game(self):
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        session = cookies.get("session_id")

        if session and session.value in SESSIONS:
            self.session_id = session.value
        else:
            self.session_id = secrets.token_urlsafe(32)
            SESSIONS[self.session_id] = Game()

        return SESSIONS[self.session_id]

    def set_session_cookie(self):
        self.send_header(
            "Set-Cookie",
            f"session_id={self.session_id}; Path=/; HttpOnly; SameSite=Lax"
        )

    def send_html(self, content, status=200):
        body = content.encode("utf-8")
        self.send_response(status)
        self.set_session_cookie()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_image(self):
        """Send one PNG from the images folder, if it exists."""
        filename = os.path.basename(self.path)
        path = os.path.join(images.IMAGE_DIR, filename)

        if not filename.lower().endswith(".png") or not os.path.isfile(path):
            self.send_error(404)
            return

        with open(path, "rb") as image_file:
            body = image_file.read()

        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/images/"):
            self.send_image()
            return

        game = self.get_game()
        self.send_html(render_page(game))

    def do_POST(self):
        game = self.get_game()

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        form = parse_qs(body)

        if self.path == "/guess":
            game.guess(form.get("guess", [""])[0])

        elif self.path == "/reset":
            game.reset()

        self.send_response(303)
        self.set_session_cookie()
        self.send_header("Location", "/")
        self.end_headers()


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"K-pop Idol Guesser running at {url}")
    print("Press Ctrl+C to stop.")

    # The Makefile sets OPEN_BROWSER=1 so plain "make" opens the game.
    # If no browser is available, webbrowser.open simply returns False.
    if os.environ.get("OPEN_BROWSER") == "1":
        time.sleep(1)
        subprocess.Popen([
            "cmd.exe",
            "/c",
            "start",
            "http://localhost:8000"
        ])

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBye!")
        server.server_close()


if __name__ == "__main__":
    main()
