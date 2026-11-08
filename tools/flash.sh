#!/bin/sh
# Compile + upload a sketch while tools/monitor.sh is running: pauses the monitor, uploads,
# and the monitor loop picks the port back up by itself.
# Usage: tools/flash.sh <sketch dir> [port]
set -e
SKETCH="${1:?usage: tools/flash.sh <sketch dir> [port]}"
PORT="${2:-$(arduino-cli board list 2>/dev/null | awk '/ESP32 Family Device/{print $1; exit}')}"
[ -n "$PORT" ] || { echo "no ESP32 USB port found (arduino-cli board list)"; exit 1; }
pkill -f "arduino-cli monitor -p $PORT" 2>/dev/null && sleep 1 || true
arduino-cli compile --upload "$SKETCH" -p "$PORT"
