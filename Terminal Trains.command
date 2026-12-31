#!/bin/bash
# Terminal Trains - double-click this file to open the app in Terminal.
# It finds a suitable Python, sets up the libraries once if needed, and runs the app.

cd "$(dirname "$0")" || exit 1

pause_on_error() {
    echo
    read -r -n 1 -p "Press any key to close this window..."
    echo
}

# If a standalone build has been made (see "Build macOS App.command"), use it.
if [ -x "dist/Terminal Trains" ]; then
    exec "./dist/Terminal Trains"
fi

venv_ok() {
    [ -x ".venv/bin/python" ] && .venv/bin/python -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1
}

# 1. Use the existing virtual environment if it's Python 3.10 or newer.
if venv_ok; then
    if ! .venv/bin/python -c 'import textual, requests, rich' >/dev/null 2>&1; then
        echo "Installing the Terminal Trains libraries..."
        .venv/bin/python -m pip install --quiet --upgrade pip
        .venv/bin/python -m pip install --quiet textual requests rich || {
            echo "Could not install the required libraries. Check your internet connection and try again."
            pause_on_error
            exit 1
        }
    fi
    exec .venv/bin/python main.py
fi

# 2. Otherwise look for a Python 3.10+ to build the environment with.
PYTHON=""
for candidate in python3.13 python3.12 python3.11 python3.10 python3 \
    /opt/homebrew/bin/python3 /usr/local/bin/python3 \
    /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
        if "$candidate" -c 'import sys, venv; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
            PYTHON="$candidate"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo "Terminal Trains needs Python 3.10 or newer, and I couldn't find one."
    echo
    echo "Install it from https://www.python.org/downloads/ (macOS installer),"
    echo "or run:  xcode-select --install   then try again."
    pause_on_error
    exit 1
fi

echo "Setting up Terminal Trains (first run only)..."
"$PYTHON" -m venv --clear .venv || {
    echo "Could not create the Python environment."
    pause_on_error
    exit 1
}
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet textual requests rich || {
    echo "Could not install the required libraries. Check your internet connection and try again."
    pause_on_error
    exit 1
}

exec .venv/bin/python main.py
