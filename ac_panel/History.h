// In-memory history: for each AC and each zoom level, a ring of buckets holding
// min / max / sum / count of the one-second samples that fell into them.
// Buckets are aligned to the clock (a 1-minute bucket starts on a real minute), and the
// open bucket is updated every second, so the last point of any chart is live.
#pragma once
#include "PowerSource.h"

struct Level { const char* name; uint32_t bucketSec; int count; };
// Chart resolution ~60-120 points, which fits a 320 px wide screen.
static const Level LEVELS[] = {
  { "1m",   1,          60  },
  { "1h",   60,         60  },
  { "4h",   120,        120 },
  { "12h",  360,        120 },
  { "24h",  900,        96  },
  { "30d",  21600,      120 },
  { "360d", 259200,     120 },
};
const int LEVEL_COUNT = sizeof(LEVELS) / sizeof(LEVELS[0]);

struct Bucket {
  uint32_t t0 = 0;       // start time of the bucket; 0 = empty
  float minW = 0, maxW = 0, sumW = 0;
  uint32_t n = 0;
  float avg() const { return n ? sumW / n : 0; }
  bool empty() const { return n == 0; }
};

class History {
public:
  void add(const Sample& s) {
    lastT = s.t;
    for (int L = 0; L < LEVEL_COUNT; L++) {
      const Level& lv = LEVELS[L];
      uint32_t t0 = s.t - s.t % lv.bucketSec;
      int idx = (s.t / lv.bucketSec) % lv.count;
      for (int ac = 0; ac < AC_COUNT; ac++) {
        Bucket& b = rings[ac][L][idx];
        if (b.t0 != t0) { b.t0 = t0; b.minW = b.maxW = s.a[ac]; b.sumW = 0; b.n = 0; }  // new bucket
        float w = s.a[ac];   // buckets hold amps; the 'W' in the field names is historical
        if (w < b.minW) b.minW = w;
        if (w > b.maxW) b.maxW = w;
        b.sumW += w; b.n++;
      }
    }
  }

  // Bucket i of a level, oldest first (i = 0) to newest (i = count-1), or nullptr if that
  // slot holds nothing from the current window.
  const Bucket* at(int ac, int L, int i) const {
    const Level& lv = LEVELS[L];
    uint32_t newest = lastT / lv.bucketSec;                       // bucket id of the open bucket
    long id = (long)newest - (lv.count - 1 - i);
    if (id < 0) return nullptr;
    const Bucket& b = rings[ac][L][id % lv.count];
    if (b.n == 0 || b.t0 != (uint32_t)id * lv.bucketSec) return nullptr;   // stale slot
    return &b;
  }
  const Bucket* latest(int ac, int L) const { return at(ac, L, LEVELS[L].count - 1); }
  uint32_t lastTime() const { return lastT; }

  // Serial dump of the newest `n` buckets of one level for one AC.
  void dump(Print& out, int ac, int L, int n) const {
    const Level& lv = LEVELS[L];
    out.printf("AC%d %s level %s (%lu s buckets), newest last:\n", ac + 1, AC_NAMES[ac], lv.name, (unsigned long)lv.bucketSec);
    for (int i = max(0, lv.count - n); i < lv.count; i++) {
      const Bucket* b = at(ac, L, i);
      if (!b) continue;
      out.printf("  t0=%lu  n=%lu  min=%s avg=%s max=%s\n", (unsigned long)b->t0, (unsigned long)b->n,
                 fmtW(b->minW).c_str(), fmtW(b->avg()).c_str(), fmtW(b->maxW).c_str());
    }
  }

private:
  // 4 ACs x 7 levels x up to 120 buckets x 20 B ≈ 67 KB. Static, in internal RAM.
  Bucket rings[AC_COUNT][LEVEL_COUNT][120];
  uint32_t lastT = 0;
};
