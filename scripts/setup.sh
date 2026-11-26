#!/usr/bin/env bash
# SwasthyaSaaS one-time setup (macOS / Linux)
set -e
cd "$(dirname "$0")/.."
echo "== SwasthyaSaaS setup =="
python3 --version
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
[ -f .env ] || { cp .env.example .env; echo "Created .env"; }
npm install
if command -v tesseract >/dev/null; then echo "Tesseract found"; else echo "Tesseract NOT found: brew install tesseract  |  sudo apt install tesseract-ocr"; fi
echo "Setup complete. Run: bash scripts/start.sh"
