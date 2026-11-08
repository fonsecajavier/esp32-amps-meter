#!/bin/sh
# Serial monitor that comes back on its own after an upload or a board reset.
# Usage: tools/monitor.sh [port]      Ctrl+C twice (quickly) to quit.
PORT="${1:-/dev/cu.usbmodem1201}"
trap 'echo; echo "monitor stopped"; exit 0' INT
while :; do
  if [ -e "$PORT" ]; then
    arduino-cli monitor -p "$PORT" -c baudrate=115200 2>/dev/null
    echo "--- port closed, reconnecting (Ctrl+C now to quit) ---"
  fi
  sleep 1
done
