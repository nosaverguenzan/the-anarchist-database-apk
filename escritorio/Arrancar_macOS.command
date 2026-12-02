#!/bin/bash
cd "$(dirname "$0")"
mkdir -p cartuchos
(sleep 1.5 && open "http://127.0.0.1:8080") &
python3 src/app_offline.py
