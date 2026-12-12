#!/bin/zsh
# Double-click to open the Library Suspension Letter Analyzer in your web browser.
# The first time, it installs what the site needs (about 1-2 minutes, internet required).
cd "${0:A:h}"
PORT=5050
URL="http://127.0.0.1:$PORT"
# Keep the Python setup and saved totals outside this folder, so iCloud/OneDrive
# syncing a Desktop or Documents folder can't offload them.
HOME_DIR="$HOME/Library/Application Support/Library Suspension Letter Analyzer"
VENV="$HOME_DIR/venv"
export DATA_DIR="$HOME_DIR/data"
mkdir -p "$DATA_DIR"
export PYTHONDONTWRITEBYTECODE=1

echo ""
echo "  Library Suspension Letter Analyzer"
echo "  ----------------------------------"

# Python 3 is required.
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c "import sys; assert sys.version_info >= (3, 9)" >/dev/null 2>&1; then
  osascript -e 'display dialog "This website needs Python 3 (free).\n\nClick OK to open python.org, install Python, then double-click \"Open Website (Mac)\" again." buttons {"OK"} default button 1 with title "Python needed"' >/dev/null 2>&1
  open "https://www.python.org/downloads/"
  exit 1
fi

# First run (or a copy from another computer): set up a private Python environment in this folder.
if ! "$VENV/bin/python" -c "import flask, pandas, pypdf, matplotlib, pygments" >/dev/null 2>&1; then
  echo "  First-time setup: installing what the site needs. This takes 1-2 minutes..."
  rm -rf "$VENV"
  python3 -m venv "$VENV" || { echo "  Setup failed. See START HERE.txt."; read -k1; exit 1; }
  "$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -r requirements.txt \
    || { echo ""; echo "  Setup failed (check your internet connection), then try again."; read -k1; exit 1; }
  echo "  Setup complete."
fi

# If the site is already running, just open it.
if curl -s -o /dev/null "$URL"; then
  open "$URL"; exit 0
fi

echo ""
echo "  The website is opening in your browser at $URL"
echo "  Keep this window open while you use the site. Close it when you're done."
echo ""
( for i in {1..20}; do curl -s -o /dev/null "$URL" && break; sleep 0.5; done; open "$URL" ) &
PORT=$PORT "$VENV/bin/python" app.py 2>/dev/null
