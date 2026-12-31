#!/bin/bash
# Builds a standalone Apple Silicon executable at dist/Terminal Trains.
# Run it once by double-clicking; afterwards "Terminal Trains.command" launches the
# standalone binary (no Python or virtual environment needed to run it).

cd "$(dirname "$0")" || exit 1

pause_on_error() {
    echo
    read -r -n 1 -p "Press any key to close this window..."
    echo
}

if [ "$(uname -m)" != "arm64" ]; then
    echo "Note: this Mac reports $(uname -m), so the build will match that rather than arm64."
fi

if [ ! -x ".venv/bin/python" ] || ! .venv/bin/python -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
    PYTHON=""
    for candidate in python3.13 python3.12 python3.11 python3.10 python3 \
        /opt/homebrew/bin/python3 /usr/local/bin/python3 \
        /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
        if command -v "$candidate" >/dev/null 2>&1; then
            if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
                PYTHON="$candidate"
                break
            fi
        fi
    done
    if [ -z "$PYTHON" ]; then
        echo "Terminal Trains needs Python 3.10 or newer. Install it from https://www.python.org/downloads/ and try again."
        pause_on_error
        exit 1
    fi
    "$PYTHON" -m venv --clear .venv || { echo "Could not create the Python environment."; pause_on_error; exit 1; }
fi

echo "Installing build tools..."
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet textual requests rich pyinstaller || {
    echo "Could not install the required libraries. Check your internet connection and try again."
    pause_on_error
    exit 1
}

echo "Building the standalone executable (takes a minute or two)..."
# --noupx matters on Apple Silicon: UPX can corrupt arm64 binaries, which is what
# the Windows .spec file enables.
.venv/bin/python -m PyInstaller --noconfirm --onefile --noupx \
    --name "Terminal Trains" \
    --add-data "operators.csv:." \
    --add-data "stations.json:." \
    main.py || {
    echo "The build failed."
    pause_on_error
    exit 1
}

if [ -x "dist/Terminal Trains" ]; then
    echo
    echo "Done! Your standalone app is at:"
    echo "    $(pwd)/dist/Terminal Trains"
    echo
    echo 'Double-click "Terminal Trains.command" in this folder to open it in Terminal.'
    echo "You can copy the 'dist' folder anywhere you like."
else
    echo "The build finished but dist/Terminal Trains wasn't created."
fi
pause_on_error
