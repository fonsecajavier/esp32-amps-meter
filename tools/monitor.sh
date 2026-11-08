#!/bin/sh
# Serial monitor that comes back on its own after an upload or a board reset.
# Usage: tools/monitor.sh [port]      Ctrl+C twice (quickly) to quit.
#   USB port  (uploads + log):  auto-detected, the "ESP32 Family Device" in arduino-cli board list (default)
#   UART port (log only, never busy during uploads):  tools/monitor.sh uart  (/dev/cu.usbmodem5D280948621)
PORT="${1:-$(arduino-cli board list 2>/dev/null | awk '/ESP32 Family Device/{print $1; exit}')}"
[ -n "$PORT" ] || { echo "no ESP32 USB port found (arduino-cli board list)"; exit 1; }
if [ "$PORT" = "uart" ]; then
  # The DevKitC-1's UART port is a WCH CH343 ("USB Single Serial"); macOS names it after its
  # serial number, so it keeps the same name on any USB socket.
  PORT=/dev/cu.usbmodem5D280948621
  [ -e "$PORT" ] || PORT=$(ls /dev/cu.usbserial-* /dev/cu.wchusbserial* 2>/dev/null | head -1)
  [ -n "$PORT" ] && [ -e "$PORT" ] || { echo "UART port not found: plug a cable into the USB port labelled UART"; exit 1; }
fi
trap 'echo; echo "monitor stopped"; exit 0' INT
while :; do
  if [ -e "$PORT" ]; then
    arduino-cli monitor -p "$PORT" -c baudrate=115200 2>/dev/null
    echo "--- port closed, reconnecting (Ctrl+C now to quit) ---"
  fi
  sleep 1
done
