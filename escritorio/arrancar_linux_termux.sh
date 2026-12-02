#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p cartuchos
(sleep 1.5 && (command -v termux-open-url >/dev/null 2>&1 && termux-open-url "http://127.0.0.1:8080" || xdg-open "http://127.0.0.1:8080" >/dev/null 2>&1)) &
python3 src/app_offline.py
