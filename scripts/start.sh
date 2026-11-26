#!/usr/bin/env bash
cd "$(dirname "$0")/.."
.venv/bin/python -m uvicorn backend.main:app --reload --port 8000 &
BACK=$!
trap "kill $BACK" EXIT
sleep 3
npm run dev
