#!/bin/sh
# Serial monitor that comes back on its own after an upload or a board reset.
# Usage: tools/monitor.sh [port]      Ctrl+C twice (quickly) to quit.
#   USB port  (uploads + log):  /dev/cu.usbmodem1201   (default)
#   UART port (log only, never busy during uploads):  tools/monitor.sh uart
PORT="${1:-/dev/cu.usbmodem1201}"
if [ "$PORT" = "uart" ]; then
  PORT=$(ls /dev/cu.usbserial-* 2>/dev/null | head -1)
  [ -n "$PORT" ] || { echo "no /dev/cu.usbserial-* port: plug a cable into the UART USB port"; exit 1; }
fi
trap 'echo; echo "monitor stopped"; exit 0' INT
while :; do
  if [ -e "$PORT" ]; then
    arduino-cli monitor -p "$PORT" -c baudrate=115200 2>/dev/null
    echo "--- port closed, reconnecting (Ctrl+C now to quit) ---"
  fi
  sleep 1
done
