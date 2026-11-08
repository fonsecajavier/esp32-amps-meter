// pin_test: check every soldered header pin of the ESP32-S3-DevKitC-1 N16R8.
//
// TOUCH mode (default, no breadboard needed):
//   One jumper wire from any GND pin, other end free. Every test pin is an input with its
//   pull-up on. Touch the free end to a header pin: the serial monitor prints its name.
//   Two names at once = those pins are bridged with solder.
//
// BLINK / SEQUENCE modes (LED on a breadboard, see docs/pin-test.md):
//   DevKit GND ──► − rail;  probe ──► 220 Ω ──► LED(+)  LED(−) ──► − rail
//   BLINK: all pins toggle together. Touch the probe to a pin: LED blinks = pin OK.
//   SEQUENCE: one pin HIGH at a time, 1 s each, name printed. For spotting bridges.
//
// Keys in the serial monitor:  t = touch   b = blink   s = sequence

// Skipped on purpose:
//   GPIO19, 20   native USB D-/D+: the serial console you are reading.
//   GPIO35-37    wired to the 8 MB OPI PSRAM on the N16R8. Never drive or short them.
//   GPIO44       UART0 RX, driven by the CP2102 chip. Not ours.
const int TEST_PINS[] = {
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18,
  21, 38, 39, 40, 41, 42, 43, 45, 46, 47, 48
};
const int N = sizeof(TEST_PINS) / sizeof(TEST_PINS[0]);

enum Mode { TOUCH, BLINK, SEQUENCE };
Mode mode = TOUCH;

void printPinList() {
  Serial.print("Test pins (");
  Serial.print(N);
  Serial.print("): ");
  for (int i = 0; i < N; i++) {
    Serial.print("GPIO");
    Serial.print(TEST_PINS[i]);
    Serial.print(i < N - 1 ? ", " : "\n");
    Serial.flush();                  // USB CDC buffer is small; don't drop the tail of the list
  }
  Serial.println("Skipped: GPIO19/20 (USB), GPIO35/36/37 (PSRAM), GPIO44 (UART RX).");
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
  switch (mode) {
    case TOUCH:
      setAllInput();
      Serial.println("Mode: TOUCH. Jumper from GND, touch its free end to a pin; the pin name prints here.");
      break;
    case BLINK:
      setAllOutput(LOW);
      Serial.println("Mode: BLINK. All test pins toggle together; probe each pin with the LED.");
      break;
    case SEQUENCE:
      setAllInput(INPUT_PULLDOWN);
      Serial.println("Mode: SEQUENCE. One pin HIGH at a time, 1 s each. LED must light only on the printed pin.");
      break;
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);                       // give the USB CDC port a moment to come up
  Serial.println();
  Serial.println("=== ESP32-S3-DevKitC-1 pin test ===");
  printPinList();
  Serial.println("Keys: t = touch, b = blink, s = sequence");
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
        Serial.print("GPIO"); Serial.print(TEST_PINS[i]);
        Serial.println(v == LOW ? "  <-- touched (LOW)" : "  released");
      }
    } else count[i] = 0;
    if (stable[i] == LOW) lowNow++;
  }
  static int lastLow = 0;
  if (lowNow > 1 && lowNow != lastLow) {
    Serial.print("  ! ");
    Serial.print(lowNow);
    Serial.println(" pins LOW at the same time. If you touched only one, those pins are bridged.");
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
  Serial.print("GPIO"); Serial.print(TEST_PINS[idx]); Serial.println(" HIGH");
  idx = (idx + 1) % N;
  if (idx == 0) Serial.println("--- cycle done ---");
}

void loop() {
  checkSerial();
  if (mode == TOUCH) loopTouch();
  else if (mode == BLINK) loopBlink();
  else loopSequence();
}
