// TFT views, drawn into a frame buffer and pushed in one SPI burst (see pin_test).
// Step 2: the 2x2 live grid. One frame per AC: border, "n Name" + live value, a chart of
// the 1-minute level with a min/max band and the average line, and max/avg/min on the Y axis.
#pragma once
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <SPI.h>
#include "History.h"

// What the top bar shows. Filled in by the sketch each second.
struct Status {
  String clock;          // "HH:MM:SS" or "" when no RTC
  float tempC = NAN, rh = NAN;
  bool wifi = false;     // connected?
  int rssi = 0;          // dBm when connected
};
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
static const uint16_t AC_COLOR[AC_COUNT] = { 0x2E8B /*green*/, 0x1C9F /*blue*/, 0xFC60 /*orange*/, 0x8A3C /*purple*/ };
static const uint16_t AC_BAND[AC_COUNT]  = { 0x0220, 0x0109, 0x2080, 0x2008 };  // darker, for the min/max band

class Ui {
public:
  void begin() {
    pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, HIGH);
    SPI.begin(TFT_SCK, -1, TFT_MOSI, TFT_CS);
    tft.init(240, 320);
    tft.setSPISpeed(40000000);
    tft.setRotation(1);
    canvas.fillScreen(C_BG);
    flush();
  }

  // Redraw everything from the history. Call at most a few times per second.
  void drawGrid(const History& h, int level, const Status& st) {
    canvas.fillScreen(C_BG);
    drawBar(st);
    int fh = (240 - BAR_H) / 2;
    for (int ac = 0; ac < AC_COUNT; ac++) {
      int x = (ac % 2) * 160, y = BAR_H + (ac / 2) * fh;
      drawFrame(h, ac, level, x, y, 160, fh);
    }
    flush();
  }

private:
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
    // WiFi: 4 signal bars by RSSI, then the dBm; grey "no wifi" when disconnected
    if (!st.wifi) { canvas.setTextColor(C_DIM, 0x1082); canvas.setCursor(320 - 4 - 7 * 6, 4); canvas.print("no wifi"); return; }
    int bars = st.rssi > -55 ? 4 : st.rssi > -65 ? 3 : st.rssi > -75 ? 2 : 1;
    String dbm = String(st.rssi);
    int bx = 320 - 4 - dbm.length() * 6 - 2 - 4 * 4;
    for (int i = 0; i < 4; i++) canvas.fillRect(bx + i * 4, 12 - (i + 1) * 2, 3, (i + 1) * 2 + 1, i < bars ? 0x07E0 : C_GRID);
    canvas.setTextColor(C_TEXT, 0x1082); canvas.setCursor(bx + 18, 4); canvas.print(dbm);
  }

  void drawFrame(const History& h, int ac, int level, int x, int y, int w, int hgt) {
    canvas.drawRect(x, y, w, hgt, C_FRAME);
    // title row: "1 Princ" left, live value right
    canvas.setTextSize(2);
    canvas.setTextColor(AC_COLOR[ac], C_BG);
    canvas.setCursor(x + 4, y + 4); canvas.print(ac + 1); canvas.print(' '); canvas.print(AC_NAMES[ac]);
    const Bucket* last = h.latest(ac, level);
    String val = last ? fmtW(last->avg()) : String("--");
    canvas.setTextColor(C_TEXT, C_BG);
    canvas.setCursor(x + w - 4 - val.length() * 12, y + 4); canvas.print(val);
    // chart area: Y labels on the left (4 chars at size 1 = 24 px), plot to the right
    int lx = x + 3, px = x + 30, py = y + 24, pw = w - 34, ph = hgt - 30;
    drawChart(h, ac, level, lx, px, py, pw, ph);
  }

  void drawChart(const History& h, int ac, int level, int lx, int px, int py, int pw, int ph) {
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
    if (hi - lo < 1) { hi += 0.5f; lo -= 0.5f; }         // flat line: give it a little height
    float pad = (hi - lo) * 0.08f; hi += pad; lo = max(0.0f, lo - pad);
    float avg = sum / n;
    auto Y = [&](float w) { return py + ph - 1 - (int)((w - lo) / (hi - lo) * (ph - 1)); };
    // band + line, one column per bucket, scaled to the plot width
    int prevY = -1, prevX = -1;
    for (int i = 0; i < lv.count; i++) {
      const Bucket* b = h.at(ac, level, i);
      int cx = px + (int)((long)i * (pw - 1) / (lv.count - 1));
      if (!b) { prevY = -1; continue; }
      int y1 = Y(b->maxW), y2 = Y(b->minW);
      canvas.drawFastVLine(cx, y1, max(1, y2 - y1 + 1), AC_BAND[ac]);
      int ya = Y(b->avg());
      if (prevY >= 0) canvas.drawLine(prevX, prevY, cx, ya, AC_COLOR[ac]);
      else canvas.drawPixel(cx, ya, AC_COLOR[ac]);
      prevY = ya; prevX = cx;
    }
    // average guide line and the three Y labels
    int yAvg = Y(avg);
    for (int gx = px; gx < px + pw; gx += 4) canvas.drawPixel(gx, yAvg, C_DIM);
    canvas.setTextSize(1);
    canvas.setTextColor(C_TEXT, C_BG); canvas.setCursor(lx, py);                    canvas.print(fmtW(hi - pad));
    canvas.setTextColor(C_DIM, C_BG);  canvas.setCursor(lx, constrain(yAvg - 4, py + 9, py + ph - 18)); canvas.print(fmtW(avg));
    canvas.setTextColor(C_TEXT, C_BG); canvas.setCursor(lx, py + ph - 8);           canvas.print(fmtW(lo + pad > 0 ? lo + pad : 0));
  }
};
