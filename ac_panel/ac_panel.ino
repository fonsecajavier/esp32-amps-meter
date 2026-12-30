// ac_panel: live consumption panel for the four ACs.
// Step 1: data model + simulator (verified over serial). Step 2: 2x2 live grid on the TFT.
// Step 3: encoder: turn = move the highlight, push = expand that AC / back to the grid.
// Step 4: in the expanded view, turn = zoom level (1m 1h 4h 12h 24h 30d 360d).
// A further push shows the numbers-only view (name, OFF, big wattage); one more = grid.
// KEY0 on the grid opens Settings (buzzer, watts/amps, baseline voltage; stored in NVS);
// KEY0 anywhere else returns to the grid.
//
// Serial commands (115200, type a line and send):
//   <1-4|all> <watts|off|sb> [r [seconds]]   set an AC (simulator). r = ramp, default 20 s
//   speed <n>        one real second = n simulated seconds (fills the long levels fast)
//   ?                current watts of the four ACs
//   d <level> [ac] [n]   dump the newest n buckets (default 10) of a level (1m 1h 4h 12h
//                    24h 30d 360d) for one AC (default 1)
//   p                toggle the once-per-second print of the live sample
//   s                print the settings
//   h                print the command examples (the same list tools/monitor.sh shows at start)
//   sd               SD card status; sdtest: write-timing test; flush: write buffers now
//   tail <sec|fine|mid|coarse> [n]   last n lines of a card file
//   reboot           flush everything and restart
//   i2c              scan the I2C bus (0x44 SHT41, 0x57/0x68 DS3231)
//   src clamp|sim    switch the data source (also a Settings row); clamps: per-channel ADC status
//   cal <ac> <f>     per-clamp calibration factor (reference amps / raw amps), saved in NVS
//   vbus             supply voltage seen on GPIO2 (hold-up divider); pf: power-fail drill (sequence + timings, then restart)
#include <Wire.h>
#include <RTClib.h>
#include <Adafruit_SHT4x.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <time.h>
#if __has_include("secrets.h")
  #include "secrets.h"          // WIFI_SSID / WIFI_PASS for the status bar (and NTP later)
  #define HAVE_WIFI 1
#else
  #define HAVE_WIFI 0
#endif
// OTA: firmware upload over WiFi (tools/flash.sh ac_panel ota). Only built when secrets.h
// defines OTA_PASS, so the board never accepts uploads without a password.
#ifdef OTA_PASS
  #include <ArduinoOTA.h>
  #include <esp_ota_ops.h>      // esp_ota_get_running_partition(): which app slot is running
  #define HAVE_OTA 1
#else
  #define HAVE_OTA 0
#endif
#define OTA_HOSTNAME "ac-panel"
#define TZ_STRING "<-05>5"     // Colombia, UTC-5. The DS3231 holds UTC.
#include "PowerSource.h"
#include "SimSource.h"
#include "ClampSource.h"
#include "History.h"
#include "Ui.h"
#include "Input.h"
#include "Settings.h"
#include "Store.h"

#define I2C_SDA 8
#define I2C_SCL 9

SimSource sim;
ClampSource clamps;
PowerSource* source = &sim;     // &sim or &clamps, per the Source setting
History history;
Ui ui;
RTC_DS3231 rtc;
bool rtcOk = false;
Adafruit_SHT4x sht4;
bool shtOk = false;
Status status;
Input input;
Settings settings;
Store store;
bool printLive = false;

// UI state: grid with a highlighted frame, or one AC expanded.
enum View { GRID, SINGLE, BIG, SETTINGS };   // push cycles GRID -> SINGLE -> BIG -> GRID; KEY0 on GRID -> SETTINGS
View view = GRID;
int selected = 0;      // highlighted / expanded AC
int level = 0;         // zoom level in SINGLE (0 = live 1 minute)
int setCursor = 0;     // SETTINGS: row under the cursor
bool setEditing = false;   // SETTINGS: turning changes the voltage
bool needDraw = true;
bool otaStarted = false;   // ArduinoOTA.begin() needs WiFi up, so it is called on the first connect

// Power-fail handling (hold-up capacitor on the 5 V bus, 10k/10k divider to GPIO2).
// Armed only when the divider is fitted: at boot GPIO2 must read a plausible half of 5 V.
#define VBUS_ARM_MIN   4.3f    // V: divider present and supply healthy
#define VBUS_ARM_MAX   5.6f
#define VBUS_FAIL      4.6f    // V: below this for 2 consecutive 10 ms reads = the supply is going
#define VBUS_RECOVER   4.8f    // V: back above this for 500 ms while halted = power returned, restart
bool pfArmed = false;

// The sequence: shed load, chirp, write everything, say whether it worked, halt.
// Blocking on purpose: nothing else matters once the supply is gone. ~170 ms in all.
void powerFail(bool drill) {
  unsigned long t0 = millis();
  ui.backlight(false);
  esp_wifi_disconnect();                     // one deauth frame, then the radio idles (esp_wifi_stop / WIFI_OFF take ~45 ms: not worth it)
  unsigned long tShed = millis();
  input.powerFailChirp();
  unsigned long tChirp = millis();
  bool ok = store.flushAll();
  unsigned long tFlush = millis();
  setCpuFrequencyMhz(80);                    // data is safe: cut the draw for the sounds and the halt
  if (ok) input.savedBeeps(); else input.saveFailedTone();
  unsigned long tBeep = millis();
  Serial.setTxTimeoutMs(50);
  Serial.printf("POWER FAIL%s: shed %lu ms, chirp %lu ms, flush %s %lu ms, beeps %lu ms, total %lu ms, vbus now %.2f V\n",
                drill ? " (drill)" : "", tShed - t0, tChirp - tShed, ok ? "ok" : "FAILED", tFlush - tChirp, tBeep - tFlush, tBeep - t0, clamps.vbusVolts());
  Serial.setTxTimeoutMs(0);
  // Halt. If the supply comes back (a blip, or a drill with USB still plugged), restart clean.
  unsigned long good = 0;
  while (true) {
    delay(10);
    if (clamps.vbusVolts() > VBUS_RECOVER || drill) { if (!good) good = millis(); if (millis() - good > (drill ? 2500 : 500)) ESP.restart(); }   // drill: a pause before the boot melody
    else good = 0;
  }
}

void watchVbus() {
  static unsigned long t = 0; static int low = 0;
  if (!pfArmed || millis() - t < 10) return;
  t = millis();
  float v = clamps.vbusVolts();
  low = v < VBUS_FAIL ? low + 1 : 0;
  if (low >= 2) powerFail(false);
}

void setup() {
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);   // never block on serial: with no monitor draining the USB port, a
                              // print would otherwise stall the loop (and the buzzer) for seconds
  delay(1500);
  Wire.begin(I2C_SDA, I2C_SCL);
  setenv("TZ", TZ_STRING, 1); tzset();
  // Trust the RTC when its time is plausible (after 2023), not on its lost-power flag alone:
  // the flag has been seen set with a valid time after an NTP adjust.
  bool rtcFound = rtc.begin(&Wire);
  uint32_t rtcTime = rtcFound ? rtc.now().unixtime() : 0;
  bool rtcLost = rtcFound && rtc.lostPower();
  rtcOk = rtcFound && rtcTime > 1700000000;
  uint32_t start = rtcOk ? rtcTime : 0;
  sim.begin(start);
  settings.load();
  sim.setVoltage(settings.voltage);
  clamps.begin(); clamps.setEpoch(start); clamps.setCalibration(settings.cal);
  delay(30);   // let the clamp task take its first readings
  { float v = clamps.vbusVolts(); pfArmed = v > VBUS_ARM_MIN && v < VBUS_ARM_MAX; }
  source = settings.simulate ? (PowerSource*)&sim : (PowerSource*)&clamps;
  shtOk = sht4.begin(&Wire);
  if (shtOk) { sht4.setPrecision(SHT4X_HIGH_PRECISION); sht4.setHeater(SHT4X_NO_HEATER); }
#if HAVE_WIFI
  WiFi.mode(WIFI_STA); WiFi.begin(WIFI_SSID, WIFI_PASS);   // non-blocking; the bar shows when it lands
  WiFi.setSleep(false);   // keep the radio awake: modem sleep delays packets (slow pings, stalled OTA uploads)
#endif
  ui.begin(&settings);
  input.begin();
  input.setBuzzer(settings.buzzer);
  input.bootSound();
  history.setOnClose([](int L, uint32_t t0, const Bucket* b) { store.onBucketClosed(L, t0, b); });
  store.begin(&history, rtcOk, start);
  // Simulator only: its clock may have run ahead of real time (speed), so continue from the
  // card's newest line rather than jump back behind data already stored. The real clamp
  // reader always uses the RTC.
  if (settings.simulate && history.lastTime() + 1 > start) { start = history.lastTime() + 1; sim.begin(start); }
  Serial.println();
  Serial.printf("=== ac_panel ===\nrtc %s, time %lu, lost-power flag %d; clock start %lu (card newest %lu)\n",
                rtcFound ? "found" : "MISSING", (unsigned long)rtcTime, rtcLost, (unsigned long)start, (unsigned long)history.lastTime());
  Serial.println("Commands: <1-4|all> <watts|off|sb> [r [s]] | speed <n> | ? | d <level> [ac] [n] | p | s | h");
  Serial.printf("VBUS sense on GPIO2: %.2f V -> power-fail handler %s\n", clamps.vbusVolts(), pfArmed ? "ARMED" : "off (divider not fitted)");
  printSettings();
}

void printSettings() {
  Serial.printf("settings: buzzer %s, unit %s, voltage %u V, off below %u W, source %s\n", settings.buzzer ? "on" : "off", settings.showAmps ? "amps" : "watts", settings.voltage, settings.offWatts, settings.simulate ? "simulator" : "clamps");
  Serial.printf("clamp calibration: %.3f %.3f %.3f %.3f\n", settings.cal[0], settings.cal[1], settings.cal[2], settings.cal[3]);
}

// Command examples. Keep in step with the copy that tools/monitor.sh prints at start.
// The list is longer than the USB port's 256-byte send buffer. setup() sets the send timeout
// to 0 (never wait), which would drop everything past the first 256 bytes, so wait up to
// 100 ms here. Safe: 'h' only arrives when a monitor is attached and reading.
void printHelp() {
  Serial.setTxTimeoutMs(100);
  Serial.print(
    "ac_panel simulator commands (type a line, Enter):\n"
    "  2 850          AC 2 to 850 W now\n"
    "  2 850 r        AC 2 ramps to 850 W over 20 s\n"
    "  2 850 r 5      AC 2 ramps to 850 W over 5 s\n"
    "  3 sb           AC 3 to standby (5 W)\n"
    "  1 off          AC 1 off\n"
    "  all 600 r 10   all four ramp to 600 W over 10 s\n"
    "  all off        everything off\n"
    "  ?              current watts of the four ACs and the speed\n"
    "  speed 600      1 real second = 600 simulated (fills the long zoom levels fast)\n"
    "  speed 1        back to real time\n"
    "  d 1h 2 5       newest 5 buckets of the 1h level for AC 2 (levels: 1m 1h 4h 12h 24h 30d 360d)\n"
    "  p              toggle the once-per-second print of the live sample\n"
    "  s              print the settings\n"
    "  sd             SD card status (state, used/total, flush timing, buffers)\n"
    "  sdtest         write-timing test: small vs block appends (does the card merge writes?)\n"
    "  tail fine 5    last 5 lines of a card file (sec | fine | mid | coarse)\n"
    "  flush          write all buffers to the card now\n"
    "  wipe           delete all seconds/ and rollup/ files on the card (test data)\n"
    "  reboot         flush everything and restart\n"
    "  reset          restart WITHOUT flushing (simulates a power cut)\n"
    "  i2c            scan the I2C bus (expect 0x44 SHT41, 0x57 + 0x68 DS3231)\n"
    "  src clamp      read the real clamps (src sim = back to the simulator); clamps = ADC status per channel\n"
    "  cal 1 0.80     calibration factor for clamp 1 (reference amps / raw amps); cal 1 1 resets\n"
    "  vbus / pf      supply voltage on the hold-up divider / power-fail drill (flush, beeps, restart)\n"
    "  h              show this list again\n");
  Serial.setTxTimeoutMs(0);
}

int levelIndex(const String& name) {
  for (int L = 0; L < LEVEL_COUNT; L++) if (name == LEVELS[L].name) return L;
  return -1;
}

void handleLine(String line) {
  line.trim();
  if (!line.length()) return;
  if (line == "s") { printSettings(); return; }
  if (line == "h") { printHelp(); return; }
  if (line == "sd") { store.printStatus(Serial); return; }
  if (line == "clamps") { clamps.printStatus(Serial); return; }
  if (line == "vbus") { Serial.printf("VBUS %.2f V (GPIO2 x2), handler %s\n", clamps.vbusVolts(), pfArmed ? "armed" : "off"); return; }
  if (line == "pf") { Serial.println("power-fail drill: shedding, chirp, flush, beeps, then restart"); delay(50); powerFail(true); }
  if (line.startsWith("cal ")) {   // cal <ac> <factor>: e.g. cal 1 0.80 (reference amps / our raw amps). cal <ac> 1 resets.
    int sp = line.indexOf(' ', 4);
    int ac = line.substring(4, sp).toInt(); float f = sp > 0 ? line.substring(sp + 1).toFloat() : 0;
    if (ac < 1 || ac > AC_COUNT || f < 0.5f || f > 2.0f) { Serial.println("cal <1-4> <0.5-2.0>"); return; }
    settings.cal[ac - 1] = f; settings.save(); clamps.setCalibration(settings.cal);
    Serial.printf("cal AC%d = %.3f (saved)\n", ac, f); return;
  }
  if (line == "src sim" || line == "src clamp") {
    settings.simulate = line == "src sim"; settings.save();
    source = settings.simulate ? (PowerSource*)&sim : (PowerSource*)&clamps;
    Serial.println(settings.simulate ? "source: simulator" : "source: clamps"); return;
  }
  if (line == "i2c") {   // which devices answer: 0x44 SHT41, 0x57 DS3231's EEPROM, 0x68 DS3231
    auto scan = [](String& found) { int n = 0; for (uint8_t a = 1; a < 127; a++) { Wire.beginTransmission(a); if (Wire.endTransmission() == 0) { found += " 0x" + String(a, HEX); n++; } } return n; };
    String found = "I2C:";
    int n = scan(found);
    // idle levels: the pull-ups live on the modules, so both HIGH = powered bus; LOW = no 3V3 or a short
    Serial.printf("SDA (GPIO%d) idle %d, SCL (GPIO%d) idle %d\n", I2C_SDA, digitalRead(I2C_SDA), I2C_SCL, digitalRead(I2C_SCL));
    if (n == 0) {   // try the neighbouring header pins (18, 8, 3, 46, 9 sit together), both orders
      const int cand[] = { 18, 8, 3, 46, 9 };
      bool hit = false;
      for (int i = 0; i < 5 && !hit; i++) for (int j = 0; j < 5 && !hit; j++) {
        if (i == j || (cand[i] == I2C_SDA && cand[j] == I2C_SCL)) continue;
        Wire.end(); Wire.begin(cand[i], cand[j]);
        String f = "I2C answers with SDA on GPIO" + String(cand[i]) + ", SCL on GPIO" + String(cand[j]) + ":";
        int k = scan(f);
        if (k > 0 && k <= 8) { Serial.println(f + "  -> move the wires to 8 (SDA) and 9 (SCL)"); hit = true; }   // >8 hits = a stuck line, not devices
      }
      Wire.end(); Wire.begin(I2C_SDA, I2C_SCL);
      if (!hit) Serial.println("I2C: nothing answers on 8/9 or any neighbouring pin pair: check the modules' VCC/GND and the SDA/SCL rows");
    } else Serial.println(found);
    return;
  }
  if (line == "sdtest") { store.test(Serial); return; }
  if (line == "flush") { store.flushAll(); Serial.println("flushed"); return; }
  if (line == "wipe") {   // test data gone; the simulator clock goes back to the real time too
    store.wipe(Serial);
    if (rtcOk) { sim.begin(rtc.now().unixtime()); Serial.println("simulator clock reset to the RTC"); }
    return;
  }
  if (line == "reset") { Serial.println("restarting WITHOUT flushing (power-cut test)"); delay(100); ESP.restart(); }
  if (line == "reboot") { store.flushAll(); Serial.println("flushed, restarting"); delay(200); ESP.restart(); }
  if (line.startsWith("tail ")) {
    int sp = line.indexOf(' ', 5);
    String which = sp < 0 ? line.substring(5) : line.substring(5, sp);
    int n = sp < 0 ? 10 : line.substring(sp + 1).toInt();
    store.tail(Serial, which, n ? n : 10, sim.now());
    return;
  }
  if (line == "w") { leaveSettings(); needDraw = true; return; }   // test: save + back to grid from serial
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

// Refresh the top-bar status once a second (clock, climate every 5 s, WiFi).
void updateStatus() {
  static unsigned long t = 0, tClim = 0;
  if (millis() - t < 1000) return;
  t = millis();
  if (rtcOk) {
    time_t now = rtc.now().unixtime(); struct tm lt; localtime_r(&now, &lt);
    char b[16]; strftime(b, sizeof b, "%H:%M:%S", &lt); status.clock = b;
    static unsigned long tSync = 0;
    if (millis() - tSync >= 60000) { tSync = millis(); clamps.setEpoch((uint32_t)now); }   // keep the clamp samples on RTC time
  }
  if (shtOk && millis() - tClim >= 5000) {
    tClim = millis();
    sensors_event_t hum, temp;
    if (sht4.getEvent(&hum, &temp)) { status.tempC = temp.temperature; status.rh = hum.relative_humidity; }
  }
  status.wifi = WiFi.status() == WL_CONNECTED;
  status.rssi = status.wifi ? WiFi.RSSI() : 0;
#if HAVE_WIFI
  // NTP: once per boot, write the network time into the DS3231 (and adopt it if the RTC was not trusted).
  static bool ntpAsked = false, ntpDone = false;
  if (status.wifi && !ntpAsked) { configTzTime(TZ_STRING, "pool.ntp.org", "time.google.com"); ntpAsked = true; }
  if (ntpAsked && !ntpDone) {
    time_t now = time(nullptr);
    if (now > 1700000000) {
      ntpDone = true;
      if (rtc.begin(&Wire)) { rtc.adjust(DateTime((uint32_t)now)); }
      Serial.printf("RTC set from NTP: %lu\n", (unsigned long)now);
      rtcOk = true;
      if (sim.now() < 1700000000) sim.begin((uint32_t)now);   // the clock was garbage: adopt the real time
    }
  }
#endif
#if HAVE_OTA
  if (status.wifi && !otaStarted) {
    ArduinoOTA.setHostname(OTA_HOSTNAME);
    ArduinoOTA.setPassword(OTA_PASS);
    ArduinoOTA.setTimeout(5000);   // ms without data before an upload is abandoned (default 1000)
    // Upload progress on the TFT. A full-screen redraw takes ~40 ms, so only when the percent changes.
    ArduinoOTA.onStart([]() { store.flushAll(); ui.drawOta("Updating firmware", 0); input.otaStartSound(); });
    ArduinoOTA.onProgress([](unsigned int done, unsigned int total) {
      static int shown = -1;
      int pct = total ? (int)((uint64_t)done * 100 / total) : 0;
      if (pct != shown) { shown = pct; ui.drawOta("Updating firmware", pct); }
    });
    ArduinoOTA.onEnd([]() { ui.drawOta("Update done, restarting", 100); input.otaDoneSound(); });
    // Say on serial and on the TFT why an upload died (1 = begin, 2 = connect, 3 = receive, 4 = end; 0 = auth).
    ArduinoOTA.onError([](ota_error_t e) {
      Serial.printf("OTA error %u, rssi %d dBm\n", e, WiFi.RSSI());
      ui.drawOta("Update failed", -1);
      input.otaFailSound();
      delay(3000);          // leave the message up, then the normal view comes back
      needDraw = true;
    });
    ArduinoOTA.begin();
    otaStarted = true;
    // "slot" is the flash partition this firmware runs from: it flips app0 <-> app1 on every OTA upload.
    Serial.printf("wifi up, ip %s, OTA ready as %s (build %s %s, slot %s)\n",
                  WiFi.localIP().toString().c_str(), OTA_HOSTNAME, __DATE__, __TIME__,
                  esp_ota_get_running_partition()->label);
  }
#endif
}

// Leaving Settings (Back row or KEY0) saves to NVS and returns to the grid.
void leaveSettings() {
  settings.save(); setEditing = false; view = GRID;
  printSettings();
}

// Encoder and buttons.
void handleInput() {
  input.update();
  int d = input.turn();
  if (d) {
    input.tick();
    if (view == GRID) selected = (selected + d + AC_COUNT) % AC_COUNT;
    else if (view == SINGLE) level = constrain(level - d, 0, LEVEL_COUNT - 1);   // clockwise = zoom in (shorter window)
    else if (view == SETTINGS) {
      if (setEditing && setCursor == SET_VOLTAGE) { settings.voltage = constrain((int)settings.voltage + d, 100, 260); sim.setVoltage(settings.voltage); }
      else if (setEditing && setCursor == SET_OFF) settings.offWatts = constrain((int)settings.offWatts + d, 1, 500);
      else setCursor = (setCursor + d + SET_ROWS) % SET_ROWS;
    }
    needDraw = true;
  }
  if (input.pushed()) {
    input.blip();
    if (view == GRID) { view = SINGLE; level = 0; }
    else if (view == SINGLE) view = BIG;
    else if (view == BIG) view = GRID;
    else {   // SETTINGS: act on the row under the cursor
      if (setCursor == SET_BUZZER) { settings.buzzer = !settings.buzzer; input.setBuzzer(settings.buzzer); }
      else if (setCursor == SET_UNIT) settings.showAmps = !settings.showAmps;
      else if (setCursor == SET_VOLTAGE || setCursor == SET_OFF) setEditing = !setEditing;
      else if (setCursor == SET_SOURCE) { settings.simulate = !settings.simulate; source = settings.simulate ? (PowerSource*)&sim : (PowerSource*)&clamps; }
      else if (setCursor == SET_SD || setCursor == SET_CAL) { /* info rows */ }
      else leaveSettings();
    }
    needDraw = true;
  }
  if (input.key0()) {
    input.blip();
    if (view == GRID) { view = SETTINGS; setCursor = 0; setEditing = false; }   // KEY0 on the grid opens Settings
    else if (view == SETTINGS) leaveSettings();
    else view = GRID;                                                           // elsewhere: back to the grid
    needDraw = true;
  }
}

void loop() {
  watchVbus();
#if HAVE_OTA
  if (otaStarted) ArduinoOTA.handle();   // must run often: this is what answers an upload
#endif
  updateStatus();
  handleInput();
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
    store.onSample(s, status.tempC, status.rh);
    if (printLive && (!settings.simulate || sim.getSpeed() == 1))
      Serial.printf("%lu  %s %s  %s %s  %s %s  %s %s\n", (unsigned long)s.t,
                    AC_NAMES[0], fmtW(s.a[0] * settings.voltage).c_str(), AC_NAMES[1], fmtW(s.a[1] * settings.voltage).c_str(),
                    AC_NAMES[2], fmtW(s.a[2] * settings.voltage).c_str(), AC_NAMES[3], fmtW(s.a[3] * settings.voltage).c_str());
  }
  store.loop(settings.simulate ? sim.now() : (rtcOk ? (uint32_t)time(nullptr) : history.lastTime()));
  status.sd = store.state; status.sdUsedGB = store.usedBytes / 1e9; status.sdTotalGB = store.totalBytes / 1e9;
  if (store.chirpPending) { store.chirpPending = false; input.sdFailSound(); needDraw = true; }
  // Redraw on input right away, otherwise at most ~4 times a second on new data.
  static unsigned long lastDraw = 0;
  if (needDraw || (fresh && millis() - lastDraw >= 250)) {
    lastDraw = millis(); needDraw = false;
    if (view == GRID) ui.drawGrid(history, 0, status, selected);
    else if (view == SINGLE) ui.drawSingle(history, selected, level, status);
    else if (view == BIG) ui.drawBig(history, selected, status);
    else ui.drawSettings(status, setCursor, setEditing);
  }
}
