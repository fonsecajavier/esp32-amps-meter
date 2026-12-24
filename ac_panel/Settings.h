// User settings, kept in the ESP32's NVS flash (Preferences). They survive reboots, a
// missing SD card and firmware updates, and are written only when changed.
#pragma once
#include <Preferences.h>

struct Settings {
  bool buzzer = true;        // clicks on encoder turn / push
  bool showAmps = false;     // false = watts (amps x voltage), true = amps
  uint16_t voltage = 220;    // baseline mains voltage used to turn clamp amps into watts
  uint16_t offWatts = 10;    // at or below this many watts an AC counts as off (standby ~5 W)
  bool simulate = true;      // true = simulator (serial commands), false = the real clamps
  float cal[4] = {1, 1, 1, 1}; // per-clamp calibration: measured amps x cal = true amps (set against a reference meter)

  void load() {
    Preferences p; p.begin("panel", true);
    buzzer = p.getBool("buzzer", true);
    showAmps = p.getBool("amps", false);
    voltage = p.getUShort("volt", 220);
    offWatts = p.getUShort("offw", 10);
    simulate = p.getBool("sim", true);
    for (int i = 0; i < 4; i++) cal[i] = p.getFloat(("cal" + String(i)).c_str(), 1.0f);
    p.end();
  }
  void save() const {
    Preferences p; p.begin("panel", false);
    p.putBool("buzzer", buzzer);
    p.putBool("amps", showAmps);
    p.putUShort("volt", voltage);
    p.putUShort("offw", offWatts);
    p.putBool("sim", simulate);
    for (int i = 0; i < 4; i++) p.putFloat(("cal" + String(i)).c_str(), cal[i]);
    p.end();
  }
};
