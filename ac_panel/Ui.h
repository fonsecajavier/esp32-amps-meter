// TFT views, drawn into a frame buffer and pushed in one SPI burst (see pin_test).
// Grid view: one frame per AC with border, "n Name" + live value, a chart with a min/max band
// and the average line, and max/avg/min on the Y axis. The selected frame has a thick
// coloured border. Single view: one AC full screen, with a time axis.
#pragma once
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <Fonts/FreeSansBold24pt7b.h>
#include <Fonts/FreeSansBold18pt7b.h>
#include <Fonts/FreeSans12pt7b.h>
#include <Fonts/FreeSansBold12pt7b.h>
#include <SPI.h>
#include "History.h"
#include "Settings.h"
#include "Store.h"
#include <time.h>

// What the top bar shows. Filled in by the sketch each second.
struct Status {
  String clock;          // "HH:MM:SS" or "" when no RTC
  float tempC = NAN, rh = NAN;
  bool wifi = false;     // connected?
  int rssi = 0;          // dBm when connected
  SdState sd = SD_NONE;  // card state for the bar and the Settings row
  float sdUsedGB = 0, sdTotalGB = 0;
};
#define C_WARN 0xFD20          // amber
#define BAR_H 16

#define TFT_SCK   12
#define TFT_MOSI  11
#define TFT_CS    10
#define TFT_DC    15
#define TFT_RST   16
#define TFT_BL    17

// RGB565 palette (dark theme)
#define C_BG      0x0000
#define C_FRAME   0x4208           // dim grey border
#define C_TEXT    0xC618
#define C_DIM     0x7BEF
#define C_GRID    0x2104
#define C_OFF     0xA000           // dark red: the OFF badge, readable from across the room
#define C_OFF_TXT 0xFFFF
static const uint16_t AC_COLOR[AC_COUNT] = { 0x2E8B /*green*/, 0x1C9F /*blue*/, 0xFC60 /*orange*/, 0x8A3C /*purple*/ };
static const uint16_t AC_BAND[AC_COUNT]  = { 0x0220, 0x0109, 0x2080, 0x2008 };  // darker, for the min/max band

// Settings view: which row the cursor is on, and whether the voltage is being edited.
enum SettingRow { SET_BUZZER, SET_UNIT, SET_VOLTAGE, SET_OFF, SET_SOURCE, SET_CAL, SET_SD, SET_BACK, SET_ROWS };   // SET_CAL and SET_SD are info rows

class Ui {
public:
  void begin(const Settings* settings) {
    cfg = settings;
    pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, HIGH);
    SPI.begin(TFT_SCK, -1, TFT_MOSI, TFT_CS);
    tft.init(240, 320);
    tft.setSPISpeed(40000000);
    tft.setRotation(1);
    canvas.fillScreen(C_BG);
    flush();
  }

  void backlight(bool on) { digitalWrite(TFT_BL, on ? HIGH : LOW); }

  // Redraw everything from the history. Call at most a few times per second.
  void drawGrid(const History& h, int level, const Status& st, int selected) {
    canvas.fillScreen(C_BG);
    drawBar(st);
    int fh = (240 - BAR_H) / 2;
    for (int ac = 0; ac < AC_COUNT; ac++) {
      int x = (ac % 2) * 160, y = BAR_H + (ac / 2) * fh;
      drawFrame(h, ac, level, x, y, 160, fh, false);
      if (ac == selected) { canvas.drawRect(x, y, 160, fh, AC_COLOR[ac]); canvas.drawRect(x + 1, y + 1, 158, fh - 2, AC_COLOR[ac]); }
    }
    flush();
  }

  // One AC, numbers only: name, OFF label and the live value as big as the screen allows.
  void drawBig(const History& h, int ac, const Status& st) {
    canvas.fillScreen(C_BG);
    drawBar(st);
    const Bucket* last = h.latest(ac, 0);
    bool off = last && isOff(last->avg());
    // Proportional fonts: the cursor is the text BASELINE, and they draw with no background.
    // name, 18 pt bold, top left
    canvas.setFont(&FreeSansBold24pt7b); canvas.setTextSize(1);
    canvas.setTextColor(off ? C_DIM : AC_COLOR[ac]);
    canvas.setCursor(10, BAR_H + 48); canvas.print(ac + 1); canvas.print(' '); canvas.print(AC_NAMES[ac]);
    if (off) {   // OFF badge, top right
      canvas.setFont(&FreeSansBold18pt7b);
      int16_t bx, by; uint16_t bw, bh; canvas.getTextBounds("OFF", 0, 0, &bx, &by, &bw, &bh);
      canvas.fillRoundRect(320 - 10 - bw - 16, BAR_H + 12, bw + 16, bh + 14, 6, C_OFF);
      canvas.setTextColor(C_OFF_TXT); canvas.setCursor(320 - 10 - bw - 8, BAR_H + 12 + bh + 6); canvas.print("OFF");
    }
    // wattage: 18 pt bold at triple size (~78 px tall), centred with the unit after it
    String val = last ? fmtW(disp(last->avg())) : String("--");
    String unitS = String(" ") + unit();
    canvas.setFont(&FreeSansBold18pt7b); canvas.setTextSize(3);
    int16_t x1, y1; uint16_t wv, hv; canvas.getTextBounds(val, 0, 0, &x1, &y1, &wv, &hv);
    canvas.setFont(&FreeSans12pt7b); canvas.setTextSize(1);
    int16_t x2, y2; uint16_t wu, hu; canvas.getTextBounds(unitS, 0, 0, &x2, &y2, &wu, &hu);
    int x0 = (320 - (int)wv - (int)wu) / 2, base = BAR_H + 66 + (240 - BAR_H - 66) / 2 + hv / 2;
    canvas.setFont(&FreeSansBold18pt7b); canvas.setTextSize(3); canvas.setTextColor(off ? C_DIM : C_TEXT);
    canvas.setCursor(x0 - x1, base); canvas.print(val);
    canvas.setFont(&FreeSans12pt7b); canvas.setTextSize(1); canvas.setTextColor(C_DIM);
    canvas.setCursor(x0 + wv + 4, base); canvas.print(unitS);
    canvas.setFont(nullptr); canvas.setTextSize(1);     // back to the default font for the other views
    flush();
  }

  // Settings: a list of rows, the cursor row framed in the accent colour; editing shows
  // the voltage between < > and the turn changes it.
  void drawSettings(const Status& st, int cursor, bool editing) {
    canvas.fillScreen(C_BG);
    drawBar(st);
    // title: 18 pt bold in the accent colour with a rule under it
    canvas.setFont(&FreeSansBold12pt7b); canvas.setTextSize(1); canvas.setTextColor(AC_COLOR[0]);
    canvas.setCursor(10, BAR_H + 26); canvas.print("Settings");
    canvas.setFont(nullptr);
    canvas.drawFastHLine(10, BAR_H + 34, 300, C_FRAME);
    const char* labels[SET_ROWS] = { "Buzzer", "Unit", "Voltage", "Off below", "Source", "Cal", "SD card", "Back" };
    canvas.setTextSize(2);
    for (int i = 0; i < SET_ROWS; i++) {
      int y = BAR_H + 36 + i * 23;
      if (i == cursor) { canvas.fillRect(6, y - 4, 308, 22, 0x1082); canvas.drawRect(6, y - 4, 308, 22, AC_COLOR[0]); }
      canvas.setTextColor(C_TEXT, i == cursor ? 0x1082 : C_BG);
      canvas.setCursor(16, y); canvas.print(labels[i]);
      String v;
      if (i == SET_BUZZER)  v = cfg->buzzer ? "On" : "Off";
      if (i == SET_UNIT)    v = cfg->showAmps ? "Amps (A)" : "Watts (W)";
      bool ed = editing && i == cursor;              // the row being edited shows < value >
      if (i == SET_VOLTAGE) v = (ed ? "< " : "") + String(cfg->voltage) + " V" + (ed ? " >" : "");
      if (i == SET_OFF)     v = (ed ? "< " : "") + String(cfg->offWatts) + " W" + (ed ? " >" : "");
      if (i == SET_SOURCE)  v = cfg->simulate ? "Simulator" : "Clamps";
      if (i == SET_CAL)     v = String(cfg->cal[0], 2) + " " + String(cfg->cal[1], 2) + " " + String(cfg->cal[2], 2) + " " + String(cfg->cal[3], 2);   // clamps 1-4; set with `cal <ac> <f>` on serial
      if (i == SET_SD)      v = st.sd == SD_NONE ? "no card" : st.sd == SD_FAIL ? "FAILED" : String(st.sdUsedGB, 1) + "/" + String(st.sdTotalGB, 1) + " GB" + (st.sd == SD_SLOW ? " slow" : "");
      canvas.setTextColor(ed ? AC_COLOR[0] : C_TEXT, i == cursor ? 0x1082 : C_BG);
      canvas.setCursor(304 - v.length() * 12, y); canvas.print(v);
    }
    canvas.setTextSize(1); canvas.setTextColor(C_DIM, C_BG);
    canvas.setCursor(10, 228); canvas.print(editing ? "turn: change   push: done" : "turn: move   push: change   KEY0: back");
    flush();
  }

  // One AC on the whole screen (below the bar), with the level name and a time axis.
  void drawSingle(const History& h, int ac, int level, const Status& st) {
    canvas.fillScreen(C_BG);
    drawBar(st);
    drawFrame(h, ac, level, 0, BAR_H, 320, 240 - BAR_H, true);
    flush();
  }

  // Full-screen firmware-update screen: a title, and for pct 0-100 a big percentage + bar.
  // pct < 0 = title only (used for "Update failed").
  void drawOta(const char* title, int pct) {
    canvas.fillScreen(C_BG);
    canvas.setTextSize(1);
    canvas.setFont(&FreeSans12pt7b); canvas.setTextColor(C_TEXT);
    centerText(title, 70);
    if (pct >= 0) {
      char b[8]; snprintf(b, sizeof b, "%d%%", pct);
      canvas.setFont(&FreeSansBold24pt7b);
      centerText(b, 135);
      canvas.drawRect(30, 165, 260, 22, C_FRAME);
      canvas.fillRect(32, 167, 256 * pct / 100, 18, AC_COLOR[0]);
    }
    canvas.setFont(nullptr);     // back to the default font for the other views
    flush();
  }

private:
  const Settings* cfg = nullptr;
  // Display value from stored amps: watts (amps x baseline voltage) or amps.
  float disp(float amps) const { return cfg->showAmps ? amps : amps * cfg->voltage; }
  const char* unit() const { return cfg->showAmps ? "A" : "W"; }
  bool isOff(float amps) const { return amps * cfg->voltage <= cfg->offWatts; }   // threshold is in watts

  // Print s horizontally centred with its baseline at y (current font).
  void centerText(const char* s, int y) {
    int16_t bx, by; uint16_t bw, bh; canvas.getTextBounds(s, 0, 0, &bx, &by, &bw, &bh);
    canvas.setCursor((320 - bw) / 2 - bx, y); canvas.print(s);
  }
  Adafruit_ST7789 tft{&SPI, TFT_CS, TFT_DC, TFT_RST};
  GFXcanvas16 canvas{320, 240};
  void flush() { tft.drawRGBBitmap(0, 0, canvas.getBuffer(), 320, 240); }

  // Top bar: clock left, climate centre, WiFi right.
  void drawBar(const Status& st) {
    canvas.fillRect(0, 0, 320, BAR_H, 0x1082);
    canvas.setTextSize(1);
    canvas.setTextColor(C_TEXT, 0x1082);
    canvas.setCursor(4, 4); canvas.print(st.clock.length() ? st.clock : "--:--:--");
    String clim = isnan(st.tempC) ? "-- C  -- %" : String(st.tempC, 1) + " C  " + String((int)(st.rh + 0.5f)) + " %";
    canvas.setCursor(160 - clim.length() * 3, 4); canvas.print(clim);
    // SD card: silent when fine; "SD slow" in amber; "SD" in red when missing or failed
    if (st.sd == SD_SLOW) { canvas.setTextColor(C_WARN, 0x1082); canvas.setCursor(224, 4); canvas.print("SD slow"); }
    else if (st.sd == SD_FAIL || st.sd == SD_NONE) { canvas.fillRoundRect(236, 2, 20, 12, 2, C_OFF); canvas.setTextColor(C_OFF_TXT, C_OFF); canvas.setCursor(240, 4); canvas.print("SD"); }
    // WiFi: 4 signal bars by RSSI, then the dBm; grey "no wifi" when disconnected
    if (!st.wifi) { canvas.setTextColor(C_DIM, 0x1082); canvas.setCursor(320 - 4 - 7 * 6, 4); canvas.print("no wifi"); return; }
    int bars = st.rssi > -55 ? 4 : st.rssi > -65 ? 3 : st.rssi > -75 ? 2 : 1;
    String dbm = String(st.rssi);
    int bx = 320 - 4 - dbm.length() * 6 - 2 - 4 * 4;
    for (int i = 0; i < 4; i++) canvas.fillRect(bx + i * 4, 12 - (i + 1) * 2, 3, (i + 1) * 2 + 1, i < bars ? 0x07E0 : C_GRID);
    canvas.setTextColor(C_TEXT, 0x1082); canvas.setCursor(bx + 18, 4); canvas.print(dbm);
  }

  void drawFrame(const History& h, int ac, int level, int x, int y, int w, int hgt, bool big) {
    canvas.drawRect(x, y, w, hgt, C_FRAME);
    // title row: "1 Princ" left, live value right
    const Bucket* last = h.latest(ac, 0);          // live value: the latest second, at any zoom
    bool off = last && isOff(last->avg());
    canvas.setTextSize(2);
    canvas.setTextColor(off ? C_DIM : AC_COLOR[ac], C_BG);
    canvas.setCursor(x + 4, y + 4); canvas.print(ac + 1); canvas.print(' '); canvas.print(AC_NAMES[ac]);
    String val = last ? fmtW(disp(last->avg())) : String("--");
    String u = String(" ") + unit();                // " W" or " A" per the settings
    int valX;                                       // left edge of the value, for the OFF badge
    if (big) {
      // single view: the live value in the 18 pt bold proportional face (~26 px tall), right-aligned,
      // with a smaller unit after it. Proportional fonts: cursor = baseline, no background.
      canvas.setFont(&FreeSansBold18pt7b); canvas.setTextSize(1);
      int16_t bx1, by1; uint16_t wv, hv; canvas.getTextBounds(val, 0, 0, &bx1, &by1, &wv, &hv);
      canvas.setFont(&FreeSans12pt7b);
      int16_t bx2, by2; uint16_t wu, hu; canvas.getTextBounds(u, 0, 0, &bx2, &by2, &wu, &hu);
      int base = y + 30;
      valX = x + w - 4 - (int)wu - (int)wv;
      canvas.setFont(&FreeSansBold18pt7b); canvas.setTextColor(off ? C_DIM : C_TEXT);
      canvas.setCursor(valX - bx1, base); canvas.print(val);
      canvas.setFont(&FreeSans12pt7b); canvas.setTextColor(C_DIM);
      canvas.setCursor(valX + wv + 2, base); canvas.print(u);
      canvas.setFont(nullptr); canvas.setTextSize(2);
    } else {
      valX = x + w - 4 - val.length() * 12;
      canvas.setTextColor(off ? C_DIM : C_TEXT, C_BG);
      canvas.setCursor(valX, y + 4); canvas.print(val);
    }
    if (off) {   // OFF badge left of the value
      int bx = valX - 30, by = big ? y + 11 : y + 5;
      canvas.fillRoundRect(bx, by, 24, 12, 3, C_OFF);
      canvas.setTextSize(1); canvas.setTextColor(C_OFF_TXT, C_OFF); canvas.setCursor(bx + 4, by + 2); canvas.print("OFF");
    }
    if (big) {   // level name under the title, left; the chart gets an X axis strip
      canvas.setTextSize(1); canvas.setTextColor(C_DIM, C_BG);
      canvas.setCursor(x + 4 + (String(ac + 1) + " " + AC_NAMES[ac]).length() * 12 + 8, y + 8); canvas.print(LEVELS[level].name);
    }
    // chart area: Y labels on the left (4-5 chars; size 1 = 6 px/char, size 2 = 12), plot to the right
    int ts = big ? 2 : 1;
    // the taller value in the single view pushes the chart down by 14 px
    int lx = x + 3, px = x + 6 + 5 * 6 * ts, py = y + 24 + (big ? 14 : 0), pw = w - 10 - 5 * 6 * ts, ph = hgt - 30 - (big ? 24 : 0);
    drawChart(h, ac, level, lx, px, py, pw, ph, ts);
    if (big) drawXAxis(h, level, px, py + ph, pw);
  }

  // X axis: at the 1-minute level, seconds ago; at the others, clock times (step 4).
  void drawXAxis(const History& h, int level, int px, int yAxis, int pw) {
    const Level& lv = LEVELS[level];
    canvas.setTextSize(1); canvas.setTextColor(C_DIM, C_BG);
    int ticks = 4;
    for (int k = 0; k <= ticks; k++) {
      int i = (lv.count - 1) * k / ticks;                       // bucket index at this tick
      int cx = px + (int)((long)i * (pw - 1) / (lv.count - 1));
      canvas.drawFastVLine(cx, yAxis - 3, 3, C_DIM);
      String lab;
      if (level == 0) { int ago = (lv.count - 1 - i) * lv.bucketSec; lab = ago ? "-" + String(ago) + "s" : "now"; }
      else {
        // clock time of this bucket's start: HH:MM up to 24 h, DD/MM for 30 d and 360 d
        uint32_t newest = h.lastTime() / lv.bucketSec;
        time_t t = (time_t)(newest - (lv.count - 1 - i)) * lv.bucketSec;
        struct tm lt; localtime_r(&t, &lt);
        char b[12]; strftime(b, sizeof b, lv.bucketSec >= 21600 ? "%d/%m" : "%H:%M", &lt);
        lab = b;
      }
      int tx = cx - lab.length() * 3; tx = max(px, min(tx, px + pw - (int)lab.length() * 6));
      canvas.setCursor(tx, yAxis + 2); canvas.print(lab);
    }
  }

  void drawChart(const History& h, int ac, int level, int lx, int px, int py, int pw, int ph, int ts) {
    const Level& lv = LEVELS[level];
    // Y range over the visible buckets
    float lo = 1e9, hi = -1e9; double sum = 0; long n = 0;
    for (int i = 0; i < lv.count; i++) {
      const Bucket* b = h.at(ac, level, i);
      if (!b) continue;
      lo = min(lo, b->minW); hi = max(hi, b->maxW); sum += b->avg(); n++;
    }
    canvas.drawFastHLine(px, py + ph - 1, pw, C_GRID);
    if (n == 0) { canvas.setTextSize(1); canvas.setTextColor(C_DIM, C_BG); canvas.setCursor(px + 4, py + ph / 2 - 4); canvas.print("no data"); return; }
    float avg = sum / n;
    float loTrue = lo, hiTrue = hi;                        // the labels show these, not the padded range
    // Buckets are in amps. A flat line still needs some height: at least 1 W (or 0.01 A) of span.
    float minSpan = cfg->showAmps ? 0.01f : 1.0f / cfg->voltage;
    if (hi - lo < minSpan) { float c = (hi + lo) / 2; hi = c + minSpan / 2; lo = c - minSpan / 2; }
    float pad = (hi - lo) * 0.08f; hi += pad; lo = max(0.0f, lo - pad);
    auto Y = [&](float w) { return py + ph - 1 - (int)((w - lo) / (hi - lo) * (ph - 1)); };
    // band + line, one column per bucket, scaled to the plot width
    int prevY = -1, prevX = -1;
    for (int i = 0; i < lv.count; i++) {
      const Bucket* b = h.at(ac, level, i);
      int cx = px + (int)((long)i * (pw - 1) / (lv.count - 1));
      if (!b) { prevY = -1; continue; }
      int y1 = Y(b->maxW), y2 = Y(b->minW);
      bool offHere = isOff(b->avg());              // off periods draw in grey
      canvas.drawFastVLine(cx, y1, max(1, y2 - y1 + 1), offHere ? C_GRID : AC_BAND[ac]);
      int ya = Y(b->avg());
      uint16_t lc = offHere ? C_DIM : AC_COLOR[ac];
      if (prevY >= 0) canvas.drawLine(prevX, prevY, cx, ya, lc);
      else canvas.drawPixel(cx, ya, lc);
      prevY = ya; prevX = cx;
    }
    // average guide line and the three Y labels
    int yAvg = Y(avg);
    for (int gx = px; gx < px + pw; gx += 4) canvas.drawPixel(gx, yAvg, C_DIM);
    int th = 8 * ts;   // text height
    canvas.setTextSize(ts);
    canvas.setTextColor(C_TEXT, C_BG); canvas.setCursor(lx, py);                                  canvas.print(fmtW(disp(hiTrue)));
    canvas.setTextColor(C_DIM, C_BG);  canvas.setCursor(lx, constrain(yAvg - th / 2, py + th + 1, py + ph - 2 * th - 1)); canvas.print(fmtW(disp(avg)));
    canvas.setTextColor(C_TEXT, C_BG); canvas.setCursor(lx, py + ph - th);                        canvas.print(fmtW(disp(loTrue)));
  }
};
