#!/bin/sh
# Serial monitor that comes back on its own after an upload or a board reset.
# Usage: tools/monitor.sh [port]      Ctrl+C twice (quickly) to quit.
#   USB port  (uploads + log):  auto-detected, the "ESP32 Family Device" in arduino-cli board list (default)
#   UART port (log only, never busy during uploads):  tools/monitor.sh uart  (/dev/cu.usbmodem5D280948621)
PORT="${1:-$(arduino-cli board list 2>/dev/null | awk '/ESP32 Family Device/{print $1; exit}')}"
[ -n "$PORT" ] || { echo "no ESP32 USB port found (arduino-cli board list)"; exit 1; }
# Keep in step with printHelp() in ac_panel/ac_panel.ino (the 'h' command prints the same list).
# Examples of what can be typed at the ac_panel simulator. Only on the USB port: the UART
# port is log only, the sketch does not read commands from it.
[ "$PORT" = "uart" ] || cat <<'EOF'
ac_panel simulator commands (type a line, Enter):
  2 850          AC 2 to 850 W now
  2 850 r        AC 2 ramps to 850 W over 20 s
  2 850 r 5      AC 2 ramps to 850 W over 5 s
  3 sb           AC 3 to standby (5 W)
  1 off          AC 1 off
  all 600 r 10   all four ramp to 600 W over 10 s
  all off        everything off
  ?              current watts of the four ACs and the speed
  speed 600      1 real second = 600 simulated (fills the long zoom levels fast)
  speed 1        back to real time
  d 1h 2 5       newest 5 buckets of the 1h level for AC 2 (levels: 1m 1h 4h 12h 24h 30d 360d)
  p              toggle the once-per-second print of the live sample
  s              print the settings
  sd             SD card status (state, used/total, flush timing, buffers)
  sdtest         write-timing test: small vs block appends (does the card merge writes?)
  tail fine 5    last 5 lines of a card file (sec | fine | mid | coarse)
  flush          write all buffers to the card now
  wipe           delete all seconds/ and rollup/ files on the card (test data)
  reboot         flush everything and restart
  reset          restart WITHOUT flushing (simulates a power cut)
  i2c            scan the I2C bus (expect 0x44 SHT41, 0x57 + 0x68 DS3231)
  src clamp      read the real clamps (src sim = back to the simulator); clamps = ADC status per channel
  cal 1 0.80     calibration factor for clamp 1 (reference amps / raw amps); cal 1 1 resets
  vbus / pf      supply voltage on the hold-up divider / power-fail drill (flush, beeps, restart)
  h              show this list again

EOF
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
