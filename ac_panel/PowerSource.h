// The one interface the UI and the history depend on. The real clamp reader and the
// simulator both implement it: once per second, a timestamp and four AMP values. Watts
// are amps x the baseline voltage from Settings, applied at display time, so changing the
// voltage rescales the whole history consistently.
#pragma once
#include <Arduino.h>

const int AC_COUNT = 4;
// The "off" threshold (watts) is a setting: Settings::offWatts, default 10 (standby is 5 W).
// Short names, always visible in the frames. Index 0 = AC1.
static const char* const AC_NAMES[AC_COUNT] = { "Princ", "Gio", "Ofic", "Sala" };

struct Sample {
  uint32_t t;            // unix seconds (real clock, or the simulator's clock)
  float a[AC_COUNT];     // amps RMS per AC
};

class PowerSource {
public:
  virtual ~PowerSource() {}
  // Returns true when a new one-second sample is ready and fills it in.
  virtual bool read(Sample& out) = 0;
};

// Number rule for the display (watts or amps): <10 → 2 decimals, <100 → 1 decimal, otherwise none.
inline String fmtW(float w) {
  if (w < 10)  return String(w, 2);
  if (w < 100) return String(w, 1);
  return String((long)(w + 0.5f));
}
