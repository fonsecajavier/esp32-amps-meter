// pin_test: check every soldered header pin of the ESP32-S3-DevKitC-1 N16R8.
// Everything printed to the serial monitor is also shown on the 2" ST7789 TFT (optional:
// the sketch runs fine with no screen attached). The encoder on the TFT module switches
// test modes, KEY0 toggles dark/light theme.
//
// TOUCH mode (default, no breadboard needed):
//   One jumper wire from any GND pin, other end free. Every test pin is an input with its
//   pull-up on. Touch the free end to a header pin: its name prints on serial and TFT.
//   Two names at once = those pins are bridged with solder.
//
// BLINK / SEQUENCE modes (LED on a breadboard, see docs/pin-test.md):
//   DevKit GND ──► − rail;  probe ──► 220 Ω ──► LED(+)  LED(−) ──► − rail
//   BLINK: all pins toggle together. Touch the probe to a pin: LED blinks = pin OK.
//   SEQUENCE: one pin HIGH at a time, 1 s each, name printed. For spotting bridges.
//
// Controls:  encoder turn = next/previous mode   encoder push = clear the log
//            KEY0 = dark/light theme             serial keys: t / b / s, c = clear
// Sounds:    passive buzzer on BUZZER: ascending scale at boot (one note per colour of the
//            fill test), tick on encoder turn, blip on encoder push, boop on KEY0.
//            MH-FMD module is low-level trigger: see BUZZ_ACTIVE_LOW.

#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <SPI.h>
#include <Wire.h>
#include <Adafruit_SHT4x.h>
#include <RTClib.h>
#include <SD.h>
#include <WiFi.h>
#include <time.h>
#if __has_include("secrets.h")
  #include "secrets.h"          // WIFI_SSID / WIFI_PASS: enables NTP sync of the RTC
  #define HAVE_WIFI 1
#else
  #define HAVE_WIFI 0
#endif
#define TZ_STRING "<-05>5"     // Colombia: UTC-5, no DST. RTC itself is kept in UTC.

// ---- TFT wiring (ST7789 240x320, SPI). Module pin labels in the comments. ----
#define TFT_SCK   12   // module pin SCL
#define TFT_MOSI  11   // module pin SDA
#define TFT_CS    10   // module pin CS
#define TFT_DC    15   // module pin DC
#define TFT_RST   16   // module pin RES
#define TFT_BL    17   // module pin BLK (backlight, HIGH = on)
// VDD -> 3V3, GND -> GND   (labels as printed on the Estardyn module)

// ---- Encoder + KEY0 on the TFT module. All read with the internal pull-up, so the
// module's switches are expected to connect to GND when active. ----
#define ENC_A     13   // module pin TRA (encoder track A)
#define ENC_B     14   // module pin TRB (encoder track B)
#define ENC_SW    18   // module pin PSH (encoder push)
#define KEY0      21   // module pin K0  (KEY0 button)
#define STEPS_PER_DETENT 4   // EC11: usually 4 signal edges per click. Set 2 if one click = 2 steps.

// ---- I2C bus: SHT41 (0x44) now, DS3231 (0x68) + its EEPROM (0x57) later ----
#define I2C_SDA   8
#define I2C_SCL   9
Adafruit_SHT4x sht4;
bool shtOk = false;
float lastT = NAN, lastRH = NAN;
RTC_DS3231 rtc;
bool rtcOk = false;
enum NtpState { NTP_OFF, NTP_WAIT_WIFI, NTP_WAIT_TIME, NTP_DONE };
NtpState ntp = NTP_OFF;
String localClock(bool withDate = false);   // explicit: Arduino skips prototypes for default args

// ---- MicroSD reader (3.3 V, 6-pin) on its own SPI bus (HSPI), separate from the TFT ----
#define SD_SCK    39
#define SD_MOSI   40
#define SD_MISO   42
#define SD_CS     47
SPIClass sdSPI(HSPI);
bool sdOk = false;

// ---- Passive buzzer module MH-FMD ("low-level trigger"): VCC -> 3V3, GND -> GND, I/O -> GPIO41.
// The module's PNP transistor turns the buzzer ON while I/O is LOW, so the PWM is inverted:
// the pin idles HIGH (silent) and the on-time is the LOW time. ----
#define BUZZER    41
#define BUZZ_DUTY 25         // scale volume: buzzer on-time out of 1023 per PWM cycle (511 = 50% = LOUD). 25 is quiet.
#define UI_DUTY   25         // volume for the short UI tones (same as the scale)
#define BUZZ_RES  10         // 10-bit duty resolution
#define BUZZ_MAX  1023
#define BUZZ_ACTIVE_LOW 1    // 1 for the MH-FMD module; 0 for a bare buzzer wired pin -> resistor -> buzzer -> GND

Adafruit_ST7789 tft(&SPI, TFT_CS, TFT_DC, TFT_RST);
// Frame buffer: everything is drawn here (320x240x2 = 150 KB of RAM), then pushed to the
// panel in one SPI burst, so the screen updates in one go instead of a visible crawl.
GFXcanvas16 canvas(320, 240);

// Pins the display and the encoder use are left out of the test list.
const int TEST_PINS[] = {
  0, 1, 2, 3, 4, 5, 6, 7,
  38, 45, 46, 48
};
const int N = sizeof(TEST_PINS) / sizeof(TEST_PINS[0]);
// Skipped on purpose:
//   GPIO19, 20   native USB D-/D+: the serial console you are reading.
//   GPIO35-37    wired to the 8 MB OPI PSRAM on the N16R8. Never drive or short them.
//   GPIO43, 44   UART0 TX/RX to the CH343: the log also goes out the "UART" USB port.
//   GPIO10-12, 15-17   the TFT.   GPIO13, 14, 18, 21   encoder + KEY0.   GPIO41   buzzer.
//   GPIO8, 9     I2C (SHT41, RTC).   GPIO39, 40, 42, 47   SD card SPI.

enum Mode { TOUCH, BLINK, SEQUENCE };
Mode mode = TOUCH;
const int MODES = 3;

// ---------------------------------------------------------------- themes (RGB565)
enum Kind { K_TEXT, K_DIM, K_TITLE, K_OK, K_WARN, K_BAD, K_INFO };
struct Theme { const char* name; uint16_t bg, header, title, text, dim, ok, warn, bad, info; };
const Theme DARK  = { "dark",  0x0000, 0x0A5F, 0xFFFF, 0xC618, 0x7BEF, 0x07E0, 0xFD20, 0xF800, 0x07FF };
const Theme LIGHT = { "light", 0xFFFF, 0x2C9F, 0xFFFF, 0x2104, 0x8410, 0x0400, 0xC300, 0xB000, 0x0410 };
const Theme* th = &DARK;
const uint16_t C_BLINK = 0xFFE0;   // yellow badge/heartbeat, readable on both themes
const uint16_t C_SEQ   = 0xFD20;

uint16_t col(Kind k) {
  switch (k) {
    case K_TITLE: return th->title;
    case K_DIM:   return th->dim;
    case K_OK:    return th->ok;
    case K_WARN:  return th->warn;
    case K_BAD:   return th->bad;
    case K_INFO:  return th->info;
    default:      return th->text;
  }
}

// ---------------------------------------------------------------- TFT log
// Landscape 320x240. Header 28 px, then 13 lines of size-2 text (16 px each, 26 chars).
const int HDR_H = 28, LINE_H = 16, LINES = 12, COLS = 26;
const int STATUS_Y = HDR_H + 4 + LINES * LINE_H;   // bottom status line (climate)
struct Line { String s; Kind k; };
Line lines[LINES];
int lineCount = 0;
String lastPin = "";
bool beat = false;                 // blink-mode heartbeat dot

// First function in the file: keep every type definition above this line (Arduino inserts
// its auto-generated prototypes here).
void flush() { tft.drawRGBBitmap(0, 0, canvas.getBuffer(), 320, 240); }

// ---------------------------------------------------------------- buzzer
// Non-blocking: beep() starts a tone and records when it must stop; updateBuzzer() in
// loop() silences it. The main loop keeps polling the encoder while a tone plays.
unsigned long buzzEnd = 0;
int buzzLevel(int on) { return BUZZ_ACTIVE_LOW ? BUZZ_MAX - on : on; }   // invert for the module
void beep(int freqHz, int ms, int duty = BUZZ_DUTY) {
  ledcChangeFrequency(BUZZER, freqHz, BUZZ_RES);
  ledcWrite(BUZZER, buzzLevel(duty));
  buzzEnd = millis() + ms;
}
void updateBuzzer() {
  if (buzzEnd && millis() >= buzzEnd) { ledcWrite(BUZZER, buzzLevel(0)); buzzEnd = 0; }
}
// Distinct sounds for each control
void tickTurn()  { beep(2200, 35, UI_DUTY); }   // encoder turn: short high tick
void blipPush()  { beep(1400, 90, UI_DUTY); }   // encoder push: mid blip
void boopKey0()  { beep(700, 140, UI_DUTY); }   // KEY0: low boop


void drawHeader() {
  canvas.fillRect(0, 0, 320, HDR_H, th->header);
  canvas.setTextSize(2); canvas.setTextColor(th->title, th->header);
  canvas.setCursor(6, 6); canvas.print("PIN TEST");
  // mode badge
  const char* name = mode == TOUCH ? "TOUCH" : mode == BLINK ? "BLINK" : "SEQ";
  uint16_t c = mode == TOUCH ? 0x07E0 : mode == BLINK ? C_BLINK : C_SEQ;
  int w = strlen(name) * 12 + 12;
  canvas.fillRoundRect(120, 4, w, 20, 4, c);
  canvas.setTextColor(0x0000, c); canvas.setCursor(126, 6); canvas.print(name);
  if (mode == BLINK) canvas.fillCircle(310, 14, 6, beat ? C_BLINK : th->header);
  // last touched pin, big on the right
  if (lastPin.length()) {
    canvas.setTextColor(mode == TOUCH ? 0x07E0 : C_SEQ, th->header);
    canvas.setCursor(320 - 6 - lastPin.length() * 12, 6); canvas.print(lastPin);
  }
}

void drawStatus() {
  canvas.fillRect(0, STATUS_Y - 2, 320, 240 - STATUS_Y + 2, th->header);
  canvas.setTextSize(2); canvas.setTextColor(th->title, th->header);
  canvas.setCursor(6, STATUS_Y);
  if (!shtOk)            canvas.print("SHT41: not found");
  else if (isnan(lastT)) canvas.print("SHT41: reading...");
  else { canvas.print(lastT, 1); canvas.print(" C  "); canvas.print(lastRH, 0); canvas.print("%"); }
  // clock on the right: local time from the DS3231 (UTC in the chip, TZ applied here)
  String clk = rtcOk ? localClock() : "--:--:--";
  canvas.setTextColor(ntp == NTP_DONE ? 0x07E0 : th->title, th->header);
  canvas.setCursor(320 - 6 - clk.length() * 12, STATUS_Y); canvas.print(clk);
}

void drawLog() {
  canvas.fillRect(0, HDR_H, 320, 240 - HDR_H, th->bg);
  canvas.setTextSize(2);
  for (int i = 0; i < lineCount; i++) {
    canvas.setTextColor(col(lines[i].k), th->bg);
    canvas.setCursor(4, HDR_H + 4 + i * LINE_H);
    canvas.print(lines[i].s);
  }
}

// Redraw the whole frame in RAM and push it once.
void render() { drawHeader(); drawLog(); drawStatus(); flush(); }

void pushLine(const String& s, Kind k) {
  if (lineCount == LINES) {
    for (int i = 1; i < LINES; i++) lines[i - 1] = lines[i];
    lineCount--;
  }
  lines[lineCount++] = { s, k };
}

// Print to serial, and to the TFT wrapped at COLS characters (breaking on spaces).
void logLine(const String& s, Kind k = K_TEXT) {
  Serial.println(s);   Serial.flush();    // USB port (native CDC)
  Serial0.println(s);  Serial0.flush();   // UART port (CH343), survives resets and uploads
  String rest = s;
  while (rest.length() > COLS) {
    int cut = rest.lastIndexOf(' ', COLS);
    if (cut <= 0) cut = COLS;
    pushLine(rest.substring(0, cut), k);
    rest = rest.substring(cut);
    rest.trim();
  }
  pushLine(rest, k);
  render();
}

void clearLog() { lineCount = 0; lastPin = ""; logLine("(log cleared)", K_DIM); }

// ---------------------------------------------------------------- pins
void printPinList() {
  String s = "Test pins (" + String(N) + "): ";
  for (int i = 0; i < N; i++) s += "GPIO" + String(TEST_PINS[i]) + (i < N - 1 ? ", " : "");
  logLine(s, K_DIM);
  logLine("Skipped: 19/20 USB, 35-37 PSRAM, 43/44 UART, 10-12 15-17 TFT, 13 14 18 21 encoder, 41 buzzer, 8 9 I2C, 39 40 42 47 SD.", K_DIM);
}

void setAllOutput(int level) {
  for (int i = 0; i < N; i++) {
    pinMode(TEST_PINS[i], OUTPUT);
    digitalWrite(TEST_PINS[i], level);
  }
}

void setAllInput(int pull = INPUT_PULLUP) {
  for (int i = 0; i < N; i++) pinMode(TEST_PINS[i], pull);
}

void enterMode(Mode m) {
  mode = m;
  lastPin = "";
  switch (mode) {
    case TOUCH:
      setAllInput();
      logLine("Mode: TOUCH. Jumper from GND, touch its free end to a pin.", K_INFO);
      break;
    case BLINK:
      setAllOutput(LOW);
      logLine("Mode: BLINK. All pins toggle together; probe each with the LED.", K_INFO);
      break;
    case SEQUENCE:
      setAllInput(INPUT_PULLDOWN);
      logLine("Mode: SEQUENCE. One pin HIGH at a time, 1 s each.", K_INFO);
      break;
  }
}

void setTheme(const Theme* t) {
  th = t;
  logLine(String("KEY0: theme -> ") + th->name + " (KEY0 pin reads " + (digitalRead(KEY0) ? "HIGH" : "LOW") + ")", K_INFO);
}

void setup() {
  Serial.begin(115200);              // USB port
  Serial0.begin(115200);             // UART port (GPIO43/44 -> CH343)
  pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, HIGH);
  ledcAttach(BUZZER, 1000, BUZZ_RES); ledcWrite(BUZZER, buzzLevel(0));   // silent: idle HIGH on the module
  pinMode(ENC_A, INPUT_PULLUP); pinMode(ENC_B, INPUT_PULLUP);
  pinMode(ENC_SW, INPUT_PULLUP); pinMode(KEY0, INPUT_PULLUP);
  Wire.begin(I2C_SDA, I2C_SCL);
  SPI.begin(TFT_SCK, -1, TFT_MOSI, TFT_CS);
  tft.init(240, 320);                // panel is 240 wide x 320 tall in portrait
  tft.setSPISpeed(40000000);
  tft.setRotation(1);                // landscape, 320x240
  // Fill test: red, green, blue, black, white, 200 ms each. If the colours come out in a
  // different order (e.g. red shows as cyan) the panel wants inverted colours.
  // One note of an ascending C-major scale per colour: C5 D5 E5 G5 C6.
  const uint16_t fills[] = { 0xF800, 0x07E0, 0x001F, 0x0000, 0xFFFF };
  const int notes[] = { 523, 587, 659, 784, 1047 };
  for (int i = 0; i < 5; i++) {
    tft.fillScreen(fills[i]);
    beep(notes[i], 150);
    delay(200);
    updateBuzzer();
  }
  canvas.fillScreen(th->bg);
  delay(1500);                       // give the USB CDC port a moment to come up
  Serial.println(); Serial0.println();
  logLine("=== ESP32-S3-DevKitC-1 pin test ===", K_TITLE);
  printPinList();
  logLine("Encoder: turn = mode, push = clear. KEY0 = theme. Serial: t b s c", K_DIM);
  logLine(String("Idle levels: A=") + digitalRead(ENC_A) + " B=" + digitalRead(ENC_B) +
          " SW=" + digitalRead(ENC_SW) + " KEY0=" + digitalRead(KEY0) + " (expect all 1)", K_DIM);
  i2cScan();
  shtOk = sht4.begin(&Wire);
  if (shtOk) { sht4.setPrecision(SHT4X_HIGH_PRECISION); sht4.setHeater(SHT4X_NO_HEATER); }
  logLine(shtOk ? "SHT41 found at 0x44" : "SHT41 NOT found: check SDA->8, SCL->9, VCC->3V3", shtOk ? K_OK : K_BAD);
  setenv("TZ", TZ_STRING, 1); tzset();
  rtcOk = rtc.begin(&Wire);
  if (!rtcOk) logLine("DS3231 NOT found at 0x68", K_BAD);
  else if (rtc.lostPower()) logLine("DS3231 found, but it lost power: time is NOT valid until NTP sets it", K_WARN);
  else logLine("DS3231: " + localClock(true), K_OK);
#if HAVE_WIFI
  WiFi.mode(WIFI_STA); WiFi.begin(WIFI_SSID, WIFI_PASS); ntp = NTP_WAIT_WIFI;
  logLine("WiFi: connecting to " WIFI_SSID " for NTP...", K_DIM);
#else
  logLine("No secrets.h: WiFi/NTP off. Key 'n' needs it.", K_DIM);
#endif
  sdMount();
  enterMode(TOUCH);
}

// ---------------------------------------------------------------- inputs
void handleKey(char c) {
  if (c == 't' || c == 'T') enterMode(TOUCH);
  else if (c == 'b' || c == 'B') enterMode(BLINK);
  else if (c == 's' || c == 'S') enterMode(SEQUENCE);
  else if (c == 'c' || c == 'C') clearLog();
  else if (c == 'n' || c == 'N') startNtp();
  else if (c == 'd' || c == 'D') sdMount();
}

void checkSerial() {
  while (Serial.available())  handleKey(Serial.read());
  while (Serial0.available()) handleKey(Serial0.read());
}

// Quadrature decode by state table: index = (previous AB << 2) | current AB.
// +1 / -1 for valid steps, 0 for no change or an invalid (bounce) transition.
const int8_t ENC_TABLE[16] = { 0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0 };
void checkEncoder() {
  static uint8_t prev = 3;
  static int acc = 0;
  static long detents = 0;
  uint8_t cur = (digitalRead(ENC_A) << 1) | digitalRead(ENC_B);
  int8_t d = ENC_TABLE[(prev << 2) | cur];
  prev = cur;
  if (d == 0) return;
  acc += d;
  if (abs(acc) < STEPS_PER_DETENT) return;
  int dir = acc > 0 ? 1 : -1;
  acc = 0;
  detents += dir;
  tickTurn();
  Mode next = (Mode)(((int)mode + dir + MODES) % MODES);
  logLine(String("Encoder: ") + (dir > 0 ? "CW  +1" : "CCW -1") + " (total " + detents + ")", K_WARN);
  enterMode(next);
}

// Push buttons: active LOW, 30 ms debounce, act on the press.
bool pressed(int pin, int& lastLevel, unsigned long& lastChange) {
  int v = digitalRead(pin);
  if (v != lastLevel && millis() - lastChange > 30) {
    lastLevel = v; lastChange = millis();
    return v == LOW;
  }
  return false;
}

void checkButtons() {
  static int swL = HIGH, k0L = HIGH;
  static unsigned long swT = 0, k0T = 0;
  if (pressed(ENC_SW, swL, swT)) { blipPush(); logLine("Encoder pushed", K_WARN); clearLog(); }
  if (pressed(KEY0, k0L, k0T)) { boopKey0(); setTheme(th == &DARK ? &LIGHT : &DARK); }
}

// ---------------------------------------------------------------- test modes
// TOUCH: report pins that go LOW (touched) and back HIGH (released). Reads every 20 ms,
// and a change has to hold for 3 reads before it's reported, which filters contact bounce.
void loopTouch() {
  static int stable[64];             // last reported level per pin
  static int count[64];              // consecutive reads disagreeing with stable
  static bool init = false;
  static unsigned long t = 0;
  if (!init) { for (int i = 0; i < N; i++) { stable[i] = HIGH; count[i] = 0; } init = true; }
  if (millis() - t < 20) return;
  t = millis();
  int lowNow = 0;
  for (int i = 0; i < N; i++) {
    int v = digitalRead(TEST_PINS[i]);
    if (v != stable[i]) {
      if (++count[i] >= 3) {
        stable[i] = v; count[i] = 0;
        String name = "GPIO" + String(TEST_PINS[i]);
        if (v == LOW) lastPin = name;
        logLine(name + (v == LOW ? "  <-- touched (LOW)" : "  released"), v == LOW ? K_OK : K_DIM);
      }
    } else count[i] = 0;
    if (stable[i] == LOW) lowNow++;
  }
  static int lastLow = 0;
  if (lowNow > 1 && lowNow != lastLow) {
    logLine("  ! " + String(lowNow) + " pins LOW at once. One touch? Then they're bridged.", K_BAD);
  }
  lastLow = lowNow;
}

void loopBlink() {
  static bool on = false;
  static unsigned long t = 0;
  if (millis() - t < 500) return;
  t = millis();
  on = !on;
  for (int i = 0; i < N; i++) digitalWrite(TEST_PINS[i], on ? HIGH : LOW);
  beat = on;                         // heartbeat dot in the header follows the LED
  render();
}

void loopSequence() {
  static int idx = 0;
  static unsigned long t = 0;
  if (millis() - t < 1000) return;
  t = millis();
  // Park the others as inputs so a bridge shows up. Pull-DOWN, not pull-up: the ~45 k
  // internal pull-up leaks enough current to make an efficient LED glow faintly.
  setAllInput(INPUT_PULLDOWN);
  pinMode(TEST_PINS[idx], OUTPUT);
  digitalWrite(TEST_PINS[idx], HIGH);
  lastPin = "GPIO" + String(TEST_PINS[idx]);
  logLine(lastPin + " HIGH", K_WARN);
  idx = (idx + 1) % N;
  if (idx == 0) logLine("--- cycle done ---", K_DIM);
}

// ---------------------------------------------------------------- SD card
// Mount, report the card, append one line to /pin_test.txt and read the file back.
void sdMount() {
  sdSPI.begin(SD_SCK, SD_MISO, SD_MOSI, SD_CS);
  sdOk = SD.begin(SD_CS, sdSPI, 20000000);
  if (!sdOk) { logLine("SD: no card / mount failed. Check wiring, FAT32, card seated.", K_BAD); return; }
  const char* type = SD.cardType() == CARD_SDHC ? "SDHC" : SD.cardType() == CARD_SD ? "SD" : SD.cardType() == CARD_MMC ? "MMC" : "?";
  logLine("SD: " + String(type) + " " + String(SD.cardSize() / (1024ull * 1024 * 1024)) + " GB, " +
          String(SD.usedBytes() / (1024ull * 1024)) + " MB used", K_OK);
  File f = SD.open("/pin_test.txt", FILE_APPEND);
  if (!f) { logLine("SD: can't open /pin_test.txt for append", K_BAD); return; }
  String line = (rtcOk ? localClock(true) : String("no-rtc")) + " boot, " + (shtOk ? String(lastT, 1) + " C" : "no SHT41");
  f.println(line); f.flush(); f.close();
  f = SD.open("/pin_test.txt");
  int lines = 0; String last;
  while (f && f.available()) { last = f.readStringUntil('\n'); lines++; }
  if (f) f.close();
  last.trim();
  logLine("SD: /pin_test.txt has " + String(lines) + " lines, last: " + last, K_INFO);
}

// ---------------------------------------------------------------- clock
String localClock(bool withDate) {
  time_t t = rtc.now().unixtime();          // RTC holds UTC
  struct tm lt; localtime_r(&t, &lt);
  char b[32];
  strftime(b, sizeof b, withDate ? "%Y-%m-%d %H:%M:%S" : "%H:%M:%S", &lt);
  return String(b);
}

void startNtp() {
#if HAVE_WIFI
  if (WiFi.status() != WL_CONNECTED) { logLine("WiFi not connected yet", K_WARN); ntp = NTP_WAIT_WIFI; return; }
  // configTime() would reset TZ to UTC; configTzTime keeps our zone for localtime().
  configTzTime(TZ_STRING, "pool.ntp.org", "time.google.com");
  ntp = NTP_WAIT_TIME;
  logLine("NTP: requesting time...", K_DIM);
#else
  logLine("No secrets.h: can't sync", K_WARN);
#endif
}

// Non-blocking: wait for WiFi, then for NTP, then write the time into the DS3231.
void loopNtp() {
#if HAVE_WIFI
  static unsigned long t = 0;
  if (ntp == NTP_OFF || ntp == NTP_DONE || millis() - t < 500) return;
  t = millis();
  if (ntp == NTP_WAIT_WIFI) {
    if (WiFi.status() != WL_CONNECTED) return;
    logLine("WiFi: connected, " + WiFi.localIP().toString() + " RSSI " + WiFi.RSSI() + " dBm", K_OK);
    startNtp();
  } else if (ntp == NTP_WAIT_TIME) {
    time_t now = time(nullptr);
    if (now < 1700000000) return;             // still 1970: no NTP answer yet
    if (rtcOk) rtc.adjust(DateTime((uint32_t)now));
    ntp = NTP_DONE;
    logLine("RTC set from NTP: " + localClock(true), K_OK);
    render();
  }
#endif
}

// List every I2C device that answers. 0x44 = SHT41, 0x68 = DS3231, 0x57 = its EEPROM.
void i2cScan() {
  String found = "I2C scan:";
  int n = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { found += " 0x" + String(a, HEX); n++; }
  }
  logLine(n ? found : "I2C scan: nothing answers (wiring?)", n ? K_INFO : K_BAD);
}

// Read the SHT41 every 5 s; log it and refresh the status line.
void loopClock() {
  static unsigned long t = 0;
  if (!rtcOk || millis() - t < 1000) return;
  t = millis();
  drawStatus(); flush();
}

void loopClimate() {
  static unsigned long t = 0;
  if (!shtOk || millis() - t < 5000) return;
  t = millis();
  sensors_event_t hum, temp;
  if (sht4.getEvent(&hum, &temp)) {
    lastT = temp.temperature; lastRH = hum.relative_humidity;
    logLine("SHT41: " + String(lastT, 2) + " C  " + String(lastRH, 1) + " %RH", K_INFO);
  } else logLine("SHT41: read failed", K_BAD);
}

void loop() {
  updateBuzzer();
  loopClimate();
  loopNtp();
  loopClock();
  checkSerial();
  checkEncoder();
  checkButtons();
  if (mode == TOUCH) loopTouch();
  else if (mode == BLINK) loopBlink();
  else loopSequence();
}
