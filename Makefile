# Makefile for the K-pop Idol Guesser.
#
# Plain "make" starts the web version and opens it. "make dev" runs the
# terminal version, and "make test" runs the unit tests.

PYTHON  := python3
SOURCES := main.py web.py game.py idols.py daily.py images.py display.py terminal_input.py test_game.py

# Running plain "make" uses the web target below.
.DEFAULT_GOAL := web

.PHONY: dev run web check test clean

# Compile (syntax check) and run the terminal game.
dev: check
	$(PYTHON) main.py

# Run the terminal game without the syntax check.
run:
	$(PYTHON) main.py

# Start the browser version and open it at http://localhost:8000.
web: check
	OPEN_BROWSER=1 $(PYTHON) web.py

# Compile every Python file to catch syntax errors early.
check:
	$(PYTHON) -m py_compile $(SOURCES)

# Run the unit tests.
test: check
	$(PYTHON) -m unittest -v

# Remove generated Python cache files.
clean:
	rm -rf __pycache__
