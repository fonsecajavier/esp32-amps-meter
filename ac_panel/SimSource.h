// Simulated ACs, driven from the serial monitor. Same interface as the real clamps.
//
//   <ac|all> <watts|off|sb> [r [seconds]]    ac = 1..4; off = 0 W; sb = 5 W standby
//                                            r = ramp, default 20 s, or r 5 for 5 s
//   speed <n>                                 one real second = n simulated seconds (default 1)
//   ?                                         print the current watts
// Every reading gets a fresh ±5 % random variance per AC.
#pragma once
#include "PowerSource.h"

class SimSource : public PowerSource {
public:
  static const int DEFAULT_RAMP_S = 20;

  void begin(uint32_t startEpoch) { simNow = startEpoch; lastTickMs = millis(); }

  // Set a target. rampSeconds = 0 means jump to it now.
  void set(int ac, float watts, int rampSeconds = 0) {
    AcState& a = acs[ac];
    a.from = currentWatts(ac); a.to = watts;
    a.rampStart = simNow; a.rampSeconds = rampSeconds;
  }
  void setAll(float watts, int rampSeconds = 0) { for (int i = 0; i < AC_COUNT; i++) set(i, watts, rampSeconds); }
  void setSpeed(int n) { speed = max(1, n); }
  void setVoltage(float v) { volts = v; }   // watts in the commands -> amps in the samples
  int  getSpeed() const { return speed; }

  // One simulated second per call, paced at `speed` calls per real second.
  bool read(Sample& out) override {
    uint32_t intervalMs = 1000 / speed;
    if (millis() - lastTickMs < intervalMs) return false;
    lastTickMs += intervalMs;
    simNow++;
    out.t = simNow;
    for (int i = 0; i < AC_COUNT; i++) {
      float w = currentWatts(i);
      float variance = 1.0f + random(-500, 501) / 10000.0f;   // ±5 %
      out.a[i] = w * variance / volts;
    }
    return true;
  }

  // Watts without variance (what the ramp says right now).
  float currentWatts(int ac) const {
    const AcState& a = acs[ac];
    if (a.rampSeconds <= 0) return a.to;
    float p = (float)(simNow - a.rampStart) / a.rampSeconds;
    if (p >= 1.0f) return a.to;
    return a.from + (a.to - a.from) * p;
  }
  uint32_t now() const { return simNow; }

  // Parse one command line. Returns a message to print.
  String command(const String& lineIn) {
    String line = lineIn; line.trim(); line.toLowerCase();
    if (line == "?") {
      String s;
      for (int i = 0; i < AC_COUNT; i++) s += String(i + 1) + " " + AC_NAMES[i] + " " + fmtW(currentWatts(i)) + " W  ";
      return s + "(speed " + speed + ")";
    }
    if (line.startsWith("speed ")) { setSpeed(line.substring(6).toInt()); return "speed " + String(speed); }
    // <ac|all> <watts|off|sb> [r [seconds]]
    int sp1 = line.indexOf(' ');
    if (sp1 < 0) return "? | <1-4|all> <watts|off|sb> [r [s]] | speed <n>";
    String who = line.substring(0, sp1);
    String rest = line.substring(sp1 + 1); rest.trim();
    int sp2 = rest.indexOf(' ');
    String what = sp2 < 0 ? rest : rest.substring(0, sp2);
    String opts = sp2 < 0 ? "" : rest.substring(sp2 + 1); opts.trim();
    float watts;
    if (what == "off") watts = 0; else if (what == "sb") watts = 5; else watts = what.toFloat();
    int ramp = 0;
    if (opts.startsWith("r")) { String n = opts.substring(1); n.trim(); ramp = n.length() ? n.toInt() : DEFAULT_RAMP_S; }
    if (who == "all") { setAll(watts, ramp); }
    else {
      int ac = who.toInt();
      if (ac < 1 || ac > AC_COUNT) return "AC must be 1-4 or all";
      set(ac - 1, watts, ramp);
    }
    return who + " -> " + fmtW(watts) + " W" + (ramp ? " over " + String(ramp) + " s" : " now");
  }

private:
  struct AcState { float from = 0, to = 0; uint32_t rampStart = 0; int rampSeconds = 0; };
  AcState acs[AC_COUNT];
  uint32_t simNow = 0;
  unsigned long lastTickMs = 0;
  int speed = 1;
  float volts = 220;
};
