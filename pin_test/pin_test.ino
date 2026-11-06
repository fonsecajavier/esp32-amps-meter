// pin_test: check every soldered header pin of the ESP32-S3-DevKitC-1 N16R8 with one LED.
//
// Circuit (see docs/pin-test.md and docs/img/00-pin-test.png):
//   DevKit GND ──► breadboard − rail
//   probe wire ──► 220 Ω ──► LED long leg (+)   LED short leg (−) ──► − rail
//
// All pins in TEST_PINS blink together (0.5 s on, 0.5 s off). Touch the free end of the
// probe wire to a header pin: the LED blinks  = that pin is soldered OK.
// Send any character in the serial monitor to switch to SEQUENCE mode: pins go HIGH one at
// a time (1 s each) while the others float, and the pin name is printed. Use it to spot a
// solder bridge: the LED must light ONLY when the printed name matches the pin you touch.

// Skipped on purpose:
//   GPIO19, 20   native USB D-/D+: the serial console you are reading.
//   GPIO35-37    wired to the 8 MB OPI PSRAM on the N16R8. Never drive them.
//   GPIO44       UART0 RX, driven by the CP2102 chip. Not ours to drive.
//   GPIO0        BOOT button + strapping. Tested as an input instead (see below).
const int TEST_PINS[] = {
  1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18,
  21, 38, 39, 40, 41, 42, 43, 45, 46, 47, 48
};
const int N = sizeof(TEST_PINS) / sizeof(TEST_PINS[0]);
const int BOOT_BTN_PIN = 0;

bool sequenceMode = false;

void printPinList() {
  Serial.print("Driving ");
  Serial.print(N);
  Serial.print(" pins: ");
  for (int i = 0; i < N; i++) {
    Serial.print("GPIO");
    Serial.print(TEST_PINS[i]);
    Serial.print(i < N - 1 ? ", " : "\n");
    Serial.flush();                  // USB CDC buffer is small; don't drop the tail of the list
  }
  Serial.println("Skipped: GPIO19/20 (USB), GPIO35/36/37 (PSRAM), GPIO44 (UART RX).");
  Serial.println("GPIO0 is an input: jumper it to GND (or press BOOT) and watch for the message.");
}

void setAll(int level) {
  for (int i = 0; i < N; i++) digitalWrite(TEST_PINS[i], level);
}

void setup() {
  Serial.begin(115200);
  delay(1500);                       // give the USB CDC port a moment to come up
  for (int i = 0; i < N; i++) {
    pinMode(TEST_PINS[i], OUTPUT);
    digitalWrite(TEST_PINS[i], LOW);
  }
  pinMode(BOOT_BTN_PIN, INPUT_PULLUP);
  Serial.println();
  Serial.println("=== ESP32-S3-DevKitC-1 pin test ===");
  printPinList();
  Serial.println("Mode: ALL BLINK. Send any character to toggle SEQUENCE mode.");
}

void checkSerial() {
  if (Serial.available()) {
    while (Serial.available()) Serial.read();
    sequenceMode = !sequenceMode;
    setAll(LOW);
    Serial.println(sequenceMode ? "Mode: SEQUENCE (one pin HIGH at a time, 1 s each)"
                                : "Mode: ALL BLINK (every test pin toggles together)");
  }
}

void checkBoot() {
  static int last = HIGH;
  int now = digitalRead(BOOT_BTN_PIN);
  if (now != last) {
    Serial.println(now == LOW ? "GPIO0 is LOW (BOOT pressed or jumpered to GND): OK"
                              : "GPIO0 back to HIGH");
    last = now;
  }
}

void loop() {
  checkSerial();
  checkBoot();
  if (!sequenceMode) {
    static bool on = false;
    static unsigned long t = 0;
    if (millis() - t >= 500) {
      t = millis();
      on = !on;
      setAll(on ? HIGH : LOW);
      if (on) {
        static int beat = 0;
        if (++beat % 10 == 0) Serial.println("blinking... (touch the probe to each pin)");
      }
    }
  } else {
    static int idx = 0;
    static unsigned long t = 0;
    if (millis() - t >= 1000) {
      t = millis();
      setAll(LOW);
      // Park every other pin as a floating input, so a bridge to a neighbour shows up.
      for (int i = 0; i < N; i++) pinMode(TEST_PINS[i], INPUT);
      pinMode(TEST_PINS[idx], OUTPUT);
      digitalWrite(TEST_PINS[idx], HIGH);
      Serial.print("GPIO");
      Serial.print(TEST_PINS[idx]);
      Serial.println(" HIGH");
      idx = (idx + 1) % N;
      if (idx == 0) Serial.println("--- cycle done ---");
    }
  }
}
