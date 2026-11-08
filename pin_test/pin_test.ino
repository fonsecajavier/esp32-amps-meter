// pin_test: check every soldered header pin of the ESP32-S3-DevKitC-1 N16R8.
// Everything printed to the serial monitor is also shown on the 2" ST7789 TFT (optional:
// the sketch runs fine with no screen attached).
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
// Keys in the serial monitor:  t = touch   b = blink   s = sequence

#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <SPI.h>

// ---- TFT wiring (ST7789 240x320, SPI). Match the labels on the module. ----
#define TFT_SCK   12   // SCL / SCK
#define TFT_MOSI  11   // SDA / MOSI
#define TFT_CS    10   // CS   (if the module has no CS pin, leave this GPIO unused)
#define TFT_DC    15   // DC / RS
#define TFT_RST   16   // RES / RST
#define TFT_BL    17   // BLK / BL backlight (HIGH = on)
// VCC -> 3V3, GND -> GND

Adafruit_ST7789 tft(&SPI, TFT_CS, TFT_DC, TFT_RST);
// Frame buffer: everything is drawn here (320x240x2 = 150 KB of RAM), then pushed to the
// panel in one SPI burst, so the screen updates in one go instead of a visible crawl.
GFXcanvas16 canvas(320, 240);

// Pins the display uses are left out of the test list while the TFT is attached.
const int TEST_PINS[] = {
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 13, 14, 18,
  21, 38, 39, 40, 41, 42, 43, 45, 46, 47, 48
};
const int N = sizeof(TEST_PINS) / sizeof(TEST_PINS[0]);
// Skipped on purpose:
//   GPIO19, 20   native USB D-/D+: the serial console you are reading.
//   GPIO35-37    wired to the 8 MB OPI PSRAM on the N16R8. Never drive or short them.
//   GPIO44       UART0 RX, driven by the CP2102 chip. Not ours.
//   GPIO10-12, 15-17   the TFT (above).

enum Mode { TOUCH, BLINK, SEQUENCE };
Mode mode = TOUCH;

void flush() { tft.drawRGBBitmap(0, 0, canvas.getBuffer(), 320, 240); }

// ---------------------------------------------------------------- colours (RGB565)
#define C_BG      0x0000
#define C_HEADER  0x0A5F           // deep blue
#define C_TITLE   0xFFFF
#define C_TEXT    0xC618           // light grey
#define C_DIM     0x7BEF           // grey
#define C_OK      0x07E0           // green
#define C_WARN    0xFD20           // orange
#define C_BAD     0xF800           // red
#define C_INFO    0x07FF           // cyan
#define C_TOUCH   0x07E0
#define C_BLINK   0xFFE0           // yellow
#define C_SEQ     0xFD20

// ---------------------------------------------------------------- TFT log
// Landscape 320x240. Header 28 px, then 13 lines of size-2 text (16 px each, 26 chars).
const int HDR_H = 28, LINE_H = 16, LINES = 13, COLS = 26;
struct Line { String s; uint16_t c; };
Line lines[LINES];
int lineCount = 0;
String lastPin = "";

bool beat = false;                 // blink-mode heartbeat dot

void drawHeader() {
  canvas.fillRect(0, 0, 320, HDR_H, C_HEADER);
  canvas.setTextSize(2); canvas.setTextColor(C_TITLE, C_HEADER);
  canvas.setCursor(6, 6); canvas.print("PIN TEST");
  // mode badge
  const char* name = mode == TOUCH ? "TOUCH" : mode == BLINK ? "BLINK" : "SEQ";
  uint16_t col = mode == TOUCH ? C_TOUCH : mode == BLINK ? C_BLINK : C_SEQ;
  int w = strlen(name) * 12 + 12;
  canvas.fillRoundRect(120, 4, w, 20, 4, col);
  canvas.setTextColor(C_BG, col); canvas.setCursor(126, 6); canvas.print(name);
  if (mode == BLINK) canvas.fillCircle(310, 14, 6, beat ? C_BLINK : C_HEADER);
  // last touched pin, big and green on the right
  if (lastPin.length()) {
    canvas.setTextColor(C_OK, C_HEADER);
    canvas.setCursor(320 - 6 - lastPin.length() * 12, 6); canvas.print(lastPin);
  }
}

void drawLog() {
  canvas.fillRect(0, HDR_H, 320, 240 - HDR_H, C_BG);
  canvas.setTextSize(2);
  for (int i = 0; i < lineCount; i++) {
    canvas.setTextColor(lines[i].c, C_BG);
    canvas.setCursor(4, HDR_H + 4 + i * LINE_H);
    canvas.print(lines[i].s);
  }
}

// Redraw the whole frame in RAM and push it once.
void render() { drawHeader(); drawLog(); flush(); }

void pushLine(const String& s, uint16_t c) {
  if (lineCount == LINES) {
    for (int i = 1; i < LINES; i++) lines[i - 1] = lines[i];
    lineCount--;
  }
  lines[lineCount++] = { s, c };
}

// Print to serial, and to the TFT wrapped at COLS characters (breaking on spaces).
void logLine(const String& s, uint16_t c = C_TEXT) {
  Serial.println(s);
  Serial.flush();
  String rest = s;
  while (rest.length() > COLS) {
    int cut = rest.lastIndexOf(' ', COLS);
    if (cut <= 0) cut = COLS;
    pushLine(rest.substring(0, cut), c);
    rest = rest.substring(cut);
    rest.trim();
  }
  pushLine(rest, c);
  render();
}

// ---------------------------------------------------------------- pins
void printPinList() {
  String s = "Test pins (" + String(N) + "): ";
  for (int i = 0; i < N; i++) s += "GPIO" + String(TEST_PINS[i]) + (i < N - 1 ? ", " : "");
  logLine(s, C_DIM);
  logLine("Skipped: 19/20 USB, 35-37 PSRAM, 44 UART RX, 10-12 15-17 TFT.", C_DIM);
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
      logLine("Mode: TOUCH. Jumper from GND, touch its free end to a pin.", C_INFO);
      break;
    case BLINK:
      setAllOutput(LOW);
      logLine("Mode: BLINK. All pins toggle together; probe each with the LED.", C_INFO);
      break;
    case SEQUENCE:
      setAllInput(INPUT_PULLDOWN);
      logLine("Mode: SEQUENCE. One pin HIGH at a time, 1 s each.", C_INFO);
      break;
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, HIGH);
  SPI.begin(TFT_SCK, -1, TFT_MOSI, TFT_CS);
  tft.init(240, 320);                // panel is 240 wide x 320 tall in portrait
  tft.setSPISpeed(40000000);
  tft.setRotation(1);                // landscape, 320x240
  // Fill test: red, green, blue, black, white, 200 ms each. If the colours come out in a
  // different order (e.g. red shows as cyan) the panel wants inverted colours.
  const uint16_t fills[] = { 0xF800, 0x07E0, 0x001F, 0x0000, 0xFFFF };
  for (uint16_t c : fills) { tft.fillScreen(c); delay(200); }
  canvas.fillScreen(C_BG);
  delay(1500);                       // give the USB CDC port a moment to come up
  Serial.println();
  logLine("=== ESP32-S3-DevKitC-1 pin test ===", C_TITLE);
  printPinList();
  logLine("Keys: t = touch, b = blink, s = sequence", C_DIM);
  enterMode(TOUCH);
}

void checkSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 't' || c == 'T') enterMode(TOUCH);
    else if (c == 'b' || c == 'B') enterMode(BLINK);
    else if (c == 's' || c == 'S') enterMode(SEQUENCE);
  }
}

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
        logLine(name + (v == LOW ? "  <-- touched (LOW)" : "  released"), v == LOW ? C_OK : C_DIM);
      }
    } else count[i] = 0;
    if (stable[i] == LOW) lowNow++;
  }
  static int lastLow = 0;
  if (lowNow > 1 && lowNow != lastLow) {
    logLine("  ! " + String(lowNow) + " pins LOW at once. One touch? Then they're bridged.", C_BAD);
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
  logLine(lastPin + " HIGH", C_WARN);
  idx = (idx + 1) % N;
  if (idx == 0) logLine("--- cycle done ---", C_DIM);
}

void loop() {
  checkSerial();
  if (mode == TOUCH) loopTouch();
  else if (mode == BLINK) loopBlink();
  else loopSequence();
}
