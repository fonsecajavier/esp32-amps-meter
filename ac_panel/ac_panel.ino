// ac_panel: live consumption panel for the four ACs.
// Step 1: data model + simulator (verified over serial). Step 2: 2x2 live grid on the TFT.
//
// Serial commands (115200, type a line and send):
//   <1-4|all> <watts|off|sb> [r [seconds]]   set an AC (simulator). r = ramp, default 20 s
//   speed <n>        one real second = n simulated seconds (fills the long levels fast)
//   ?                current watts of the four ACs
//   d <level> [ac] [n]   dump the newest n buckets (default 10) of a level (1m 1h 4h 12h
//                    24h 30d 360d) for one AC (default 1)
//   p                toggle the once-per-second print of the live sample
#include <Wire.h>
#include <RTClib.h>
#include "PowerSource.h"
#include "SimSource.h"
#include "History.h"
#include "Ui.h"

#define I2C_SDA 8
#define I2C_SCL 9

SimSource sim;
PowerSource* source = &sim;     // swap for the real clamp reader later
History history;
Ui ui;
RTC_DS3231 rtc;
bool printLive = false;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(I2C_SDA, I2C_SCL);
  uint32_t start = 0;
  if (rtc.begin(&Wire) && !rtc.lostPower()) start = rtc.now().unixtime();
  sim.begin(start);
  ui.begin();
  Serial.println();
  Serial.printf("=== ac_panel step 1: simulator + history ===\nclock start %lu (%s)\n",
                (unsigned long)start, start ? "from DS3231" : "no RTC, epoch 0");
  Serial.println("Commands: <1-4|all> <watts|off|sb> [r [s]] | speed <n> | ? | d <level> [ac] [n] | p");
}

int levelIndex(const String& name) {
  for (int L = 0; L < LEVEL_COUNT; L++) if (name == LEVELS[L].name) return L;
  return -1;
}

void handleLine(String line) {
  line.trim();
  if (!line.length()) return;
  if (line == "p") { printLive = !printLive; Serial.println(printLive ? "live print on" : "live print off"); return; }
  if (line.startsWith("d ")) {
    // d <level> [ac] [n]
    String a[3]; int k = 0;
    for (int i = 2; i < (int)line.length() && k < 3; ) {
      int sp = line.indexOf(' ', i); if (sp < 0) sp = line.length();
      a[k++] = line.substring(i, sp); i = sp + 1;
    }
    int L = levelIndex(a[0]);
    if (L < 0) { Serial.println("levels: 1m 1h 4h 12h 24h 30d 360d"); return; }
    int ac = a[1].length() ? a[1].toInt() - 1 : 0;
    int n = a[2].length() ? a[2].toInt() : 10;
    if (ac < 0 || ac >= AC_COUNT) { Serial.println("ac 1-4"); return; }
    history.dump(Serial, ac, L, n);
    return;
  }
  Serial.println(sim.command(line));
}

void loop() {
  static String buf;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { handleLine(buf); buf = ""; }
    else if (buf.length() < 80) buf += c;
  }
  Sample s;
  bool fresh = false;
  while (source->read(s)) {
    history.add(s); fresh = true;
    if (printLive && sim.getSpeed() == 1)
      Serial.printf("%lu  %s %s  %s %s  %s %s  %s %s\n", (unsigned long)s.t,
                    AC_NAMES[0], fmtW(s.w[0]).c_str(), AC_NAMES[1], fmtW(s.w[1]).c_str(),
                    AC_NAMES[2], fmtW(s.w[2]).c_str(), AC_NAMES[3], fmtW(s.w[3]).c_str());
  }
  // Redraw at most ~4 times a second (each push is ~30 ms), only when something changed.
  static unsigned long lastDraw = 0;
  if (fresh && millis() - lastDraw >= 250) { lastDraw = millis(); ui.drawGrid(history, 0); }
}
