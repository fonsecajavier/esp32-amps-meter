// SD card storage: the per-second log (write-only) and the rollups (closed buckets per
// level) that rebuild the charts at boot. Design: PLAN.md "Local logging".
//
// Files (UTC epoch, amps):
//   seconds/YYYY-MM/YYYY-MM-DD.csv   epoch,a1,a2,a3,a4,tempC,rh         one line per second
//   rollup/fine-YYYY-MM.csv          epoch,level,n,min,avg,max x4      levels 1h 4h 12h (1/2/6-min buckets)
//   rollup/mid-YYYY-MM.csv           same                               level 24h (15-min buckets)
//   rollup/coarse.csv                same                               levels 30d 360d (6 h / 3 d buckets)
// Three rollup tiers so each level loads from a small file tail: the 360d level's 120 lines
// would otherwise be buried in a year of minute lines.
//
// Writes: RAM buffers; seconds flush at 4 KB (~70 s), rollups every ROLLUP_CAP_MS (or at
// 4 KB); seconds first, then rollups; flush + close each time; never rewrite a file.
// Boot: mount; load closed buckets per level from the tails; rebuild open buckets from the
// finer level; replay the seconds log after the newest fine rollup line.
#pragma once
#include <SD.h>
#include <SPI.h>
#include "History.h"

#define SD_SCK   39
#define SD_MOSI  40
#define SD_MISO  42
#define SD_CS    47
#define ROLLUP_CAP_MS   (2UL * 60 * 1000)
#define BUF_FLUSH_BYTES 4096
#define SECONDS_KEEP_MONTHS 24

enum SdState { SD_NONE, SD_OK, SD_SLOW, SD_FAIL };

class Store {
public:
  SdState state = SD_NONE;
  uint64_t totalBytes = 0, usedBytes = 0;
  float baselineMs = 0;      // learned typical flush time
  int slowEvents = 0;        // slow flushes in the last hour
  unsigned long lastFlushMs = 0;
  bool chirpPending = false; // set when the state turns FAIL; the sketch sounds it once

  void begin(History* hist, bool clockTrusted, uint32_t now) {
    h = hist; trusted = clockTrusted;
    sdSPI.begin(SD_SCK, SD_MISO, SD_MOSI, SD_CS);
    if (!mount()) return;
    loadAll(now);
    if (trusted) rotate(now);
    refreshSpace();
  }

  // Called once per sample. Appends the seconds line; flushes at 4 KB.
  void onSample(const Sample& s, float tempC, float rh) {
    if (state == SD_NONE || state == SD_FAIL) return;
    char line[96];
    snprintf(line, sizeof line, "%lu,%.3f,%.3f,%.3f,%.3f,%.1f,%.0f\n", (unsigned long)s.t,
             s.a[0], s.a[1], s.a[2], s.a[3], isnan(tempC) ? 0 : tempC, isnan(rh) ? 0 : rh);
    String f = secondsPath(s.t);
    if (secFile.length() && f != secFile) flushSeconds();   // date changed: finish the old day
    secFile = f; secBuf += line;
    if (secBuf.length() >= BUF_FLUSH_BYTES) flushSeconds();
  }

  // Called by History when a bucket closes (all four ACs at once). Appends a rollup line.
  void onBucketClosed(int L, uint32_t t0, const Bucket* b) {
    if (state == SD_NONE || state == SD_FAIL || L == 0) return;
    char line[200];
    int n = snprintf(line, sizeof line, "%lu,%s,%lu", (unsigned long)t0, LEVELS[L].name, (unsigned long)b[0].n);
    for (int ac = 0; ac < AC_COUNT; ac++)
      n += snprintf(line + n, sizeof line - n, ",%.3f,%.3f,%.3f", b[ac].minW, b[ac].avg(), b[ac].maxW);
    snprintf(line + n, sizeof line - n, "\n");
    int tier = tierOf(L);
    String f = rollupPath(tier, t0);
    if (rollFile[tier].length() && f != rollFile[tier]) flushRollup(tier);   // month changed
    rollFile[tier] = f; rollBuf[tier] += line;
    if (rollBuf[tier].length() >= BUF_FLUSH_BYTES) flushRollup(tier);
  }

  // Periodic work: the rollup cap, the mount retry, the hourly slow-event decay.
  void loop(uint32_t now) {
    unsigned long ms = millis();
    if (state == SD_NONE || state == SD_FAIL) {
      if (ms - lastRetryMs >= 60000) { lastRetryMs = ms; if (mount()) { loadAll(now); refreshSpace(); } }
      return;
    }
    if (ms - lastCapMs >= ROLLUP_CAP_MS) { lastCapMs = ms; flushAll(); refreshSpace(); }
    if (ms - lastHourMs >= 3600000UL) { lastHourMs = ms; slowEvents = 0; if (state == SD_SLOW) state = SD_OK; }
    if (trusted && now / 2592000 != lastRotateMonth) rotate(now);   // ~monthly
  }

  // Everything to disk now (OTA, reboot, the cap).
  bool flushAll() { bool ok = flushSeconds(); for (int t = 0; t < 3; t++) ok = flushRollup(t) && ok; return ok; }

  // ---------------------------------------------------------------- diagnostics
  void printStatus(Print& out) {
    const char* names[] = { "no card", "ok", "slow", "FAIL" };
    out.printf("SD: %s", names[state]);
    if (state != SD_NONE) out.printf(", %.1f / %.1f GB used, baseline flush %.0f ms, slow events %d, last flush %lu s ago, buffers sec %u fine %u mid %u coarse %u B",
      usedBytes / 1e9, totalBytes / 1e9, baselineMs, slowEvents, (millis() - lastFlushMs) / 1000,
      secBuf.length(), rollBuf[0].length(), rollBuf[1].length(), rollBuf[2].length());
    out.println();
  }

  // Print the last n lines of a file: tail <sec|fine|mid|coarse> [n]
  void tail(Print& out, const String& which, int n, uint32_t now) {
    String f = which == "sec" ? secondsPath(now) : which == "fine" ? rollupPath(0, now) : which == "mid" ? rollupPath(1, now) : rollupPath(2, now);
    File fh = SD.open(f);
    if (!fh) { out.println("no file " + f); return; }
    out.println(f + " (" + String(fh.size()) + " B), last " + String(n) + " lines:");
    long want = (long)n * 110 + 200;
    if ((long)fh.size() > want) { fh.seek(fh.size() - want); fh.readStringUntil('\n'); }
    String lines[40]; int k = 0;
    while (fh.available()) { lines[k % 40] = fh.readStringUntil('\n'); k++; }
    for (int i = max(0, k - n); i < k; i++) out.println("  " + lines[i % 40]);
    fh.close();
  }

  // Test helper: delete everything the panel wrote (seconds/ and rollup/).
  void wipe(Print& out) {
    secBuf = ""; for (int t = 0; t < 3; t++) rollBuf[t] = "";   // drop, don't flush: nothing of the old data survives
    int n = rmTree("/seconds") + rmTree("/rollup");
    SD.mkdir("/seconds"); SD.mkdir("/rollup");
    secFile = ""; for (int t = 0; t < 3; t++) rollFile[t] = "";
    out.printf("wiped %d files\n", n);
  }
  int rmTree(const String& path) {
    int n = 0;
    File d = SD.open(path);
    if (!d) return 0;
    if (!d.isDirectory()) { d.close(); SD.remove(path); return 1; }
    String names[64]; int k = 0;
    for (File e = d.openNextFile(); e && k < 64; e = d.openNextFile()) { names[k++] = String(e.name()); e.close(); }
    d.close();
    for (int i = 0; i < k; i++) n += rmTree(path + "/" + names[i]);
    SD.rmdir(path);
    return n;
  }

  // Small-write vs big-write timing, to judge whether the card's controller merges writes.
  void test(Print& out) {
    if (state == SD_NONE || state == SD_FAIL) { out.println("no card"); return; }
    const char* path = "/sdtest.tmp";
    static char big[4096]; memset(big, 'x', sizeof big);
    SD.remove(path);
    unsigned long t0 = millis();
    for (int i = 0; i < 100; i++) { File f = SD.open(path, FILE_APPEND); f.write((uint8_t*)big, 64); f.flush(); f.close(); }
    unsigned long small = millis() - t0;
    SD.remove(path); t0 = millis();
    for (int i = 0; i < 20; i++) { File f = SD.open(path, FILE_APPEND); for (int k = 0; k < 16; k++) f.write((uint8_t*)big, 4096); f.flush(); f.close(); }
    unsigned long bigMs = millis() - t0;
    SD.remove(path);
    out.printf("sdtest: 100 x 64 B appends: %lu ms (%.1f ms each); 20 x 64 KB appends: %lu ms (%.1f ms each, %.2f MB/s)\n",
               small, small / 100.0, bigMs, bigMs / 20.0, 20 * 65536 / 1e6 / (bigMs / 1000.0));
    out.println(small / 100.0 < bigMs / 20.0 / 10 ? "  small writes are much cheaper than block writes: the controller merges them" :
                                                   "  small writes cost nearly a block write each: little or no merging");
  }

private:
  // Reads lines from a File in 1 KB chunks: readStringUntil() fetches one byte per call and
  // made the boot load take seconds.
  struct LineReader {
    File& f; char buf[1024]; int len = 0, pos = 0;
    LineReader(File& file) : f(file) {}
    bool next(String& line) {
      line = "";
      while (true) {
        if (pos >= len) { len = f.read((uint8_t*)buf, sizeof buf); pos = 0; if (len <= 0) return line.length() > 0; }
        char c = buf[pos++];
        if (c == '\n') return true;
        if (c != '\r') line += c;
      }
    }
  };
  History* h = nullptr;
  bool trusted = false;
  SPIClass sdSPI{HSPI};
  String secBuf, secFile;
  String rollBuf[3], rollFile[3];
  unsigned long lastCapMs = 0, lastRetryMs = 0, lastHourMs = 0;
  uint32_t lastRotateMonth = 0;

  static int tierOf(int L) { return L <= 3 ? 0 : L == 4 ? 1 : 2; }
  static String ymd(uint32_t t, const char* fmt) { time_t tt = t; struct tm g; gmtime_r(&tt, &g); char b[24]; strftime(b, sizeof b, fmt, &g); return String(b); }
  static String secondsPath(uint32_t t) { return "/seconds/" + ymd(t, "%Y-%m") + "/" + ymd(t, "%Y-%m-%d") + ".csv"; }
  static String rollupPath(int tier, uint32_t t) { return tier == 2 ? String("/rollup/coarse.csv") : "/rollup/" + String(tier == 0 ? "fine-" : "mid-") + ymd(t, "%Y-%m") + ".csv"; }

  bool mount() {
    if (!SD.begin(SD_CS, sdSPI, 20000000)) { if (state != SD_NONE) fail(); return false; }
    SD.mkdir("/seconds"); SD.mkdir("/rollup");
    state = SD_OK; secBuf.reserve(BUF_FLUSH_BYTES + 200);
    for (int t = 0; t < 3; t++) rollBuf[t].reserve(2048);
    lastCapMs = lastHourMs = millis();
    return true;
  }
  void fail() { if (state != SD_FAIL) chirpPending = true; state = SD_FAIL; SD.end(); }

  // One timed append of a buffer to a file; the health logic lives here.
  bool append(const String& path, String& buf) {
    if (!buf.length()) return true;
    int slash = path.lastIndexOf('/');
    if (slash > 0) SD.mkdir(path.substring(0, slash));
    unsigned long t0 = millis();
    File f = SD.open(path, FILE_APPEND);
    if (!f) { fail(); return false; }
    bool newFile = f.size() == 0;
    if (newFile) f.print(path.startsWith("/seconds") ? "epoch,a1,a2,a3,a4,tempC,rh\n" : "epoch,level,n,min1,avg1,max1,min2,avg2,max2,min3,avg3,max3,min4,avg4,max4\n");
    size_t w = f.print(buf);
    f.flush(); f.close();
    if (w != buf.length()) { fail(); return false; }
    buf = "";
    unsigned long dt = millis() - t0;
    lastFlushMs = millis();
    if (baselineMs == 0) baselineMs = dt; else baselineMs = baselineMs * 0.9f + dt * 0.1f;
    if (baselineMs > 5 && dt > baselineMs * 10) { if (++slowEvents >= 2 && state == SD_OK) state = SD_SLOW; }
    return true;
  }
  bool flushSeconds() { return (state == SD_OK || state == SD_SLOW) ? append(secFile, secBuf) : true; }
  bool flushRollup(int t) { return (state == SD_OK || state == SD_SLOW) ? append(rollFile[t], rollBuf[t]) : true; }

  void refreshSpace() { if (state == SD_OK || state == SD_SLOW) { totalBytes = SD.totalBytes(); usedBytes = SD.usedBytes(); } }

  // ---------------------------------------------------------------- boot: load + rebuild
  // Parse rollup lines from the tail of a file into the history. Returns the newest end time seen.
  uint32_t loadTail(const String& path, long wantBytes, uint32_t newestEnd) {
    File f = SD.open(path);
    if (!f) return newestEnd;
    LineReader rd(f); String line;
    if (wantBytes > 0 && (long)f.size() > wantBytes) { f.seek(f.size() - wantBytes); rd.next(line); }
    while (rd.next(line)) {
      if (!line.length() || !isdigit(line[0])) continue;
      // epoch,level,n,min1,avg1,max1,...
      // epoch and n as integers (a float would round a 10-digit epoch to the nearest 128 s)
      float v[3 + 3 * AC_COUNT]; char lvl[8] = {0};
      char* p = (char*)line.c_str();
      uint32_t t0 = strtoul(p, &p, 10); if (*p != ',') continue; p++;
      int k = 0; while (*p && *p != ',' && k < 7) lvl[k++] = *p++; if (*p != ',') continue; p++;
      uint32_t n = strtoul(p, &p, 10);
      int got = 3;
      while (*p == ',' && got < 3 + 3 * AC_COUNT) { p++; v[got++] = strtod(p, &p); }
      if (got < 3 + 3 * AC_COUNT) continue;   // torn line
      int L = -1; for (int i = 0; i < LEVEL_COUNT; i++) if (!strcmp(LEVELS[i].name, lvl)) L = i;
      if (L < 0) continue;
      float mn[AC_COUNT], av[AC_COUNT], mx[AC_COUNT];
      for (int ac = 0; ac < AC_COUNT; ac++) { mn[ac] = v[3 + ac * 3]; av[ac] = v[4 + ac * 3]; mx[ac] = v[5 + ac * 3]; }
      h->load(L, t0, mn, av, mx, n);
      uint32_t end = t0 + LEVELS[L].bucketSec;
      if (L <= 3 && end > newestEnd) newestEnd = end;   // the fine tier decides where the replay starts
    }
    f.close();
    return newestEnd;
  }

  // The newest file in a folder whose name starts with `prefix` (names sort by date), and the
  // one before it. Clock-independent: with no RTC the card still says what is newest.
  void newestTwo(const String& dir, const String& prefix, String& newest, String& prev) {
    newest = ""; prev = "";
    File d = SD.open(dir);
    if (!d) return;
    for (File e = d.openNextFile(); e; e = d.openNextFile()) {
      String n = e.name(); e.close();
      if (!n.startsWith(prefix)) continue;
      if (n > newest) { prev = newest; newest = n; } else if (n > prev) prev = n;
    }
    d.close();
    if (newest.length()) newest = dir + "/" + newest;
    if (prev.length()) prev = dir + "/" + prev;
  }

  void loadAll(uint32_t now) {
    unsigned long t0 = millis();
    uint32_t replayFrom = 0;
    String a, b;
    // fine tier: the last ~16 h of 1/2/6-min lines ≈ 180 KB; the previous month too when the month is young
    newestTwo("/rollup", "fine-", a, b);
    if (b.length()) replayFrom = loadTail(b, 200000, replayFrom);
    if (a.length()) replayFrom = loadTail(a, 200000, replayFrom);
    newestTwo("/rollup", "mid-", a, b);                   // mid: 24 h of 15-min lines
    if (b.length()) loadTail(b, 20000, 0);
    if (a.length()) loadTail(a, 20000, 0);
    loadTail("/rollup/coarse.csv", 0, 0);                 // coarse: whole file (small)
    // seconds: the newest day file (and the one before it), skipping lines before replayFrom
    int lines = 0;
    String month, prevMonth; newestTwo("/seconds", "", month, prevMonth);
    a = ""; b = "";
    if (month.length()) {
      newestTwo(month, "", a, b);
      if (!b.length() && prevMonth.length()) { String x, y; newestTwo(prevMonth, "", x, y); b = x; }
      if (replayFrom == 0) replayFrom = h->lastTime() > 7200 ? h->lastTime() - 7200 : 0;   // no fine rollups: last 2 h at most
    }
    // open buckets, fine to coarse, from the loaded closed buckets; then the seconds replay
    // adds everything after the newest rollup line to all levels at once
    // `from` = where the rollups stop; the buckets containing it are the open ones
    uint32_t from = replayFrom ? replayFrom : h->lastTime();
    if (from) for (int L = 2; L < LEVEL_COUNT; L++) h->mergeOpenFromFiner(L, from);
    if (b.length()) lines += replaySeconds(b, replayFrom);
    if (a.length()) lines += replaySeconds(a, replayFrom);
    Serial.printf("SD: loaded rollups, replayed %d seconds-lines from %lu, newest %lu, in %lu ms\n", lines, (unsigned long)replayFrom, (unsigned long)h->lastTime(), millis() - t0);
  }

  int replaySeconds(const String& path, uint32_t from) {
    File f = SD.open(path);
    if (!f) return 0;
    long want = 40L * 7200;                                // ~2 h of lines at most (~36 B/line)
    LineReader rd(f); String line;
    if ((long)f.size() > want) { f.seek(f.size() - want); rd.next(line); }
    int n = 0;
    while (rd.next(line)) {
      if (!line.length() || !isdigit(line[0])) continue;
      Sample s; char* p = (char*)line.c_str();
      s.t = strtoul(p, &p, 10);
      if (s.t < from) continue;
      int k = 0;
      while (*p == ',' && k < AC_COUNT) { p++; s.a[k++] = strtod(p, &p); }
      if (k < AC_COUNT) continue;                          // torn line
      h->add(s); n++;
    }
    f.close();
    return n;
  }

  // Delete seconds month folders older than SECONDS_KEEP_MONTHS. Only with a trusted clock.
  void rotate(uint32_t now) {
    lastRotateMonth = now / 2592000;
    time_t tt = now; struct tm g; gmtime_r(&tt, &g);
    int cutoff = (g.tm_year + 1900) * 12 + g.tm_mon - SECONDS_KEEP_MONTHS;
    File dir = SD.open("/seconds");
    if (!dir) return;
    for (File e = dir.openNextFile(); e; e = dir.openNextFile()) {
      String name = e.name(); e.close();                   // "YYYY-MM"
      if (name.length() != 7) continue;
      int months = name.substring(0, 4).toInt() * 12 + name.substring(5, 7).toInt() - 1;
      if (months >= cutoff) continue;
      String folder = "/seconds/" + name;
      File d = SD.open(folder);
      for (File x = d.openNextFile(); x; x = d.openNextFile()) { String fp = folder + "/" + x.name(); x.close(); SD.remove(fp); }
      d.close(); SD.rmdir(folder);
      Serial.println("SD: rotated out " + folder);
    }
    dir.close();
  }
};
