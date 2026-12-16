// User settings, kept in the ESP32's NVS flash (Preferences). They survive reboots, a
// missing SD card and firmware updates, and are written only when changed.
#pragma once
#include <Preferences.h>

struct Settings {
  bool buzzer = true;        // clicks on encoder turn / push
  bool showAmps = false;     // false = watts (amps x voltage), true = amps
  uint16_t voltage = 220;    // baseline mains voltage used to turn clamp amps into watts

  void load() {
    Preferences p; p.begin("panel", true);
    buzzer = p.getBool("buzzer", true);
    showAmps = p.getBool("amps", false);
    voltage = p.getUShort("volt", 220);
    p.end();
  }
  void save() const {
    Preferences p; p.begin("panel", false);
    p.putBool("buzzer", buzzer);
    p.putBool("amps", showAmps);
    p.putUShort("volt", voltage);
    p.end();
  }
};
