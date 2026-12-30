// The real thing: four SCT-013-030 clamps on ADC1 pins, each biased to the 1.65 V mid-rail
// (docs/clamp-circuit.md). A task on core 0 samples the four pins round-robin without
// pause; once a second it publishes RMS amps per channel, which read() hands to the panel.
//
// RMS in one pass: with sum and sum-of-squares of the raw millivolts, the AC part is the
// variance (E[x²] − E[x]²), so the mid-rail offset needs no second pass.
// A channel whose mean sits far from the mid-rail has no jack or no clamp: it reports 0 A.
#pragma once
#include "PowerSource.h"
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

static const int CLAMP_PINS[AC_COUNT] = { 4, 5, 6, 7 };   // ADC1 only: ADC2 dies when WiFi is on
#define CLAMP_AMPS_PER_VOLT 30.0f     // SCT-013-030: 1 V RMS at 30 A
#define NOISE_RMS_AMPS      0.22f     // no-load reading (7.2 mV rms x 30 A/V, 2026-12-24, filter in); subtracted in quadrature
#define NOISE_FLOOR_AMPS    0.10f     // below this, report 0 (dead band around the noise level)
#define MIDRAIL_MIN_MV      1200      // channel mean outside this band = not connected
#define MIDRAIL_MAX_MV      2100
#define VBUS_PIN            2         // 10k/10k divider from the 5 V bus (hold-up): reads VBUS/2. Floats if not fitted.

class ClampSource : public PowerSource {
public:
  void begin() {
    analogReadResolution(12);
    for (int i = 0; i < AC_COUNT; i++) analogSetPinAttenuation(CLAMP_PINS[i], ADC_11db);   // 0..~3.1 V
    for (int i = 0; i < AC_COUNT; i++) pinMode(CLAMP_PINS[i], INPUT);                      // no pull-up: it would shift the mid-rail
    analogSetPinAttenuation(VBUS_PIN, ADC_11db); pinMode(VBUS_PIN, INPUT);
    xTaskCreatePinnedToCore(taskEntry, "clamps", 4096, this, 1, nullptr, 0);
  }

  // Per-channel calibration factors (from Settings): reported amps = measured x cal.
  void setCalibration(const float* c) { for (int i = 0; i < AC_COUNT; i++) cal[i] = c[i]; }

  // Supply voltage from the divider on GPIO2, refreshed every sampling round (~every ms).
  float vbusVolts() const { return vbusMv * 2 / 1000.0f; }

  // The time stamped on the samples. Set from the RTC; advances by itself in between.
  void setEpoch(uint32_t epoch) { baseEpoch = epoch; baseMs = millis(); }

  bool read(Sample& out) override {
    if (!ready) return false;
    ready = false;
    out.t = baseEpoch + (millis() - baseMs) / 1000;
    for (int i = 0; i < AC_COUNT; i++) out.a[i] = amps[i] * cal[i];
    return true;
  }

  // Diagnostics for the serial 'clamps' command: last window's mean (mV), rms (mV), samples.
  void printStatus(Print& p) {
    for (int i = 0; i < AC_COUNT; i++)
      p.printf("AC%d GPIO%d: mean %4.0f mV %s, ac rms %5.1f mV, %5lu samples/s -> %s A raw, x%.3f = %s A\n", i + 1, CLAMP_PINS[i],
               meanMv[i], connected[i] ? "(biased ok)" : "(NOT connected)", rmsMv[i], (unsigned long)count[i], fmtW(amps[i]).c_str(), cal[i], fmtW(amps[i] * cal[i]).c_str());
  }

private:
  volatile bool ready = false;
  float amps[AC_COUNT] = {0}, meanMv[AC_COUNT] = {0}, rmsMv[AC_COUNT] = {0};
  uint32_t count[AC_COUNT] = {0};
  bool connected[AC_COUNT] = {false}, pendingOn[AC_COUNT] = {false};
  uint32_t baseEpoch = 0; unsigned long baseMs = 0;
  volatile uint16_t vbusMv = 0;
  float cal[AC_COUNT] = {1, 1, 1, 1};

  static void taskEntry(void* self) { ((ClampSource*)self)->run(); }

  void run() {
    double sum[AC_COUNT], sumsq[AC_COUNT]; uint32_t n[AC_COUNT];
    for (int i = 0; i < AC_COUNT; i++) { sum[i] = sumsq[i] = 0; n[i] = 0; }
    unsigned long windowStart = millis();
    while (true) {
      for (int i = 0; i < AC_COUNT; i++) {
        float v = analogReadMilliVolts(CLAMP_PINS[i]);    // (reading twice per switch was tried: no change)
        sum[i] += v; sumsq[i] += v * v; n[i]++;
      }
      vbusMv = analogReadMilliVolts(VBUS_PIN);
      if (millis() - windowStart >= 1000) {
        windowStart += 1000;
        for (int i = 0; i < AC_COUNT; i++) {
          double mean = n[i] ? sum[i] / n[i] : 0;
          double var = n[i] ? sumsq[i] / n[i] - mean * mean : 0;
          float rms = var > 0 ? sqrt(var) : 0;                       // mV RMS of the AC part
          meanMv[i] = mean; rmsMv[i] = rms; count[i] = n[i];
          connected[i] = mean > MIDRAIL_MIN_MV && mean < MIDRAIL_MAX_MV;
          float a = rms / 1000.0f * CLAMP_AMPS_PER_VOLT;
          a = a > NOISE_RMS_AMPS ? sqrtf(a * a - NOISE_RMS_AMPS * NOISE_RMS_AMPS) : 0;
          if (a < NOISE_FLOOR_AMPS || !connected[i]) a = 0;
          // Turn-on debounce: from 0, current must be present for two consecutive seconds
          // before it is reported. A real start-up lasts far longer; a one-second glitch
          // (mains transient, radio burst) never reaches the history.
          if (amps[i] == 0 && a > 0 && !pendingOn[i]) { pendingOn[i] = true; a = 0; }
          else pendingOn[i] = false;
          amps[i] = a;
          sum[i] = sumsq[i] = 0; n[i] = 0;
        }
        ready = true;
        vTaskDelay(1);   // 1 ms a second for the core-0 idle task, or its watchdog reboots the chip
      }
    }
  }
};
