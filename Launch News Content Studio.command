#!/bin/zsh
set -e

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Creating Python virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate

echo "Installing/updating app requirements..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo ""
echo "Starting News Content Studio..."
echo "Your browser should open automatically."
echo "Keep this window open while using the app."
echo ""

python web_app.py
