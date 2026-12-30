// Encoder (TRA/TRB/PSH on the TFT module) and the KEY0 button, plus the buzzer for clicks.
// Same decoding and buzzer handling as pin_test.
#pragma once
#include <Arduino.h>

#define ENC_A   13
#define ENC_B   14
#define ENC_SW  18
#define KEY0    21
#define BUZZER  41           // MH-FMD module, low-level trigger: PWM is inverted
#define STEPS_PER_DETENT 4

class Input {
public:
  void begin() {
    pinMode(ENC_A, INPUT_PULLUP); pinMode(ENC_B, INPUT_PULLUP);
    pinMode(ENC_SW, INPUT_PULLUP); pinMode(KEY0, INPUT_PULLUP);
    ledcAttach(BUZZER, 1000, 10); ledcWrite(BUZZER, 1023);   // idle HIGH = silent
  }

  // +1 per clockwise detent, -1 per counter-clockwise, 0 otherwise. Call often.
  int turn() {
    static const int8_t T[16] = { 0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0 };
    uint8_t cur = (digitalRead(ENC_A) << 1) | digitalRead(ENC_B);
    int8_t d = T[(prev << 2) | cur];
    prev = cur;
    if (d == 0) return 0;
    acc += d;
    if (abs(acc) < STEPS_PER_DETENT) return 0;
    int dir = acc > 0 ? 1 : -1;
    acc = 0;
    return dir;
  }
  bool pushed()  { return pressed(ENC_SW, swLevel, swT); }
  bool key0()    { return pressed(KEY0, k0Level, k0T); }

  // Short tones: tick on turn, blip on push. Non-blocking. Silent when disabled in Settings.
  void setBuzzer(bool on) { buzzerOn = on; }
  void tick() { if (buzzerOn) beep(2200, 35); }
  void blip() { if (buzzerOn) beep(1400, 90); }
  void update() { if (buzzEnd && millis() >= buzzEnd) { ledcWrite(BUZZER, 1023); buzzEnd = 0; } }

  // Event sounds. Each has its own shape so it can be told apart by ear:
  //   boot       3 rising notes
  //   OTA start  3 quick beeps on one pitch
  //   OTA done   short note, then a long higher one
  //   OTA failed 2 long falling low notes
  // These block (delay) on purpose: during an OTA upload loop() does not run, so the
  // non-blocking beep()/update() pair above would never end the tone.
  void bootSound()     { note(1047, 80); note(1319, 80); note(1568, 120); }
  // Power-fail sounds: gapless tones, and they play even with the buzzer setting off (safety alert).
  void powerFailChirp() { tone(2700, 30); }                                  // one sharp high tick: "going down" (2.7 kHz = the buzzer's loudest)
  void savedBeeps()     { tone(1175, 60); delay(40); tone(2349, 120); }      // rising octave D6 -> D7 "ta-DA": data on the card (boot melody is C-E-G, no D)
  void saveFailedTone() { tone(300, 300); }                                  // one long low buzz: the write failed
  void tone(int hz, int ms) { ledcChangeFrequency(BUZZER, hz, 10); ledcWrite(BUZZER, 1023 - 25); delay(ms); ledcWrite(BUZZER, 1023); buzzEnd = 0; }
  void otaStartSound() { note(1800, 50); note(1800, 50); note(1800, 50); }
  void otaDoneSound()  { note(1568, 80); note(2093, 250); }
  void otaFailSound()  { note(600, 200); note(400, 400); }
  void sdFailSound()   { note(500, 150); }     // once, when the card drops out

private:
  uint8_t prev = 3; int acc = 0;
  int swLevel = HIGH, k0Level = HIGH; unsigned long swT = 0, k0T = 0;
  unsigned long buzzEnd = 0;
  bool buzzerOn = true;
  bool pressed(int pin, int& last, unsigned long& t) {
    int v = digitalRead(pin);
    if (v != last && millis() - t > 30) { last = v; t = millis(); return v == LOW; }
    return false;
  }
  void beep(int hz, int ms) { ledcChangeFrequency(BUZZER, hz, 10); ledcWrite(BUZZER, 1023 - 25); buzzEnd = millis() + ms; }
  // One note of an event sound: play hz for ms, then 40 ms of silence so notes don't run together.
  void note(int hz, int ms) {
    if (!buzzerOn) return;
    ledcChangeFrequency(BUZZER, hz, 10); ledcWrite(BUZZER, 1023 - 25);
    delay(ms);
    ledcWrite(BUZZER, 1023); buzzEnd = 0;
    delay(40);
  }
};
