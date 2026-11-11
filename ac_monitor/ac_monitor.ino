// AC current monitor, phase 1.
// Samples SCT-013-030 clamps on ADC1, computes RMS current, publishes to MQTT.
//
// Board: ESP32-S3-DevKitC-1 N16R8 (ESP32S3 Dev Module, CDC on boot, 16MB, OPI PSRAM)
// Circuit: see docs/clamp-circuit.md (10k/10k mid-rail bias + 10uF, clamp TIP -> GPIO)

#include <WiFi.h>
#include <PubSubClient.h>
#include "secrets.h"

// ---------- configuration ----------
// Only channel 0 is wired in phase 1. Add pins here as you build more channels.
// All pins must be ADC1 (GPIO1..GPIO10) so they keep working with WiFi on.
static const int CLAMP_PINS[] = { 4 /*, 5, 6, 7 */ };
static const int NUM_CHANNELS = sizeof(CLAMP_PINS) / sizeof(CLAMP_PINS[0]);

#define CLAMP_AMPS_PER_VOLT  30.0f     // SCT-013-030: 1 V RMS at 30 A
#define MAINS_VOLTAGE        220.0f    // for apparent power (VA). Set 120 if your circuits are 120 V.
#define MAINS_HZ             60
#define SAMPLE_CYCLES        20        // how many mains cycles to integrate per reading (20 = 333 ms at 60 Hz)
#define AVG_WINDOWS          3         // windows averaged (as mean square) per reading: 3 x 333 ms = 1 s
#define NOISE_RMS_AMPS       0.16f     // no-load reading on the breadboard (0.11-0.21 A seen). Subtracted in
                                       // quadrature: real = sqrt(measured^2 - noise^2). Re-measure on the perfboard.
#define NOISE_FLOOR_AMPS     0.08f     // after subtraction, anything below this is reported as 0
#define PUBLISH_EVERY_MS     5000
#define MQTT_CLIENT_ID       "ac-monitor"
#define TOPIC_PREFIX         "energy"

// ---------- state ----------
WiFiClient   wifiClient;
PubSubClient mqtt(wifiClient);
unsigned long lastPublish = 0;

// ---------- sampling ----------
// One window: samples SAMPLE_CYCLES mains cycles, removes the DC bias, returns the mean square
// of the AC part in V^2 (so several windows can be averaged before the square root).
double readMeanSquare(int pin) {
  const unsigned long windowUs = (1000000UL / MAINS_HZ) * SAMPLE_CYCLES;
  const int maxSamples = 8000;
  static uint16_t buf[maxSamples];

  unsigned long t0 = micros();
  int n = 0;
  while ((micros() - t0) < windowUs && n < maxSamples) {
    buf[n++] = (uint16_t)analogReadMilliVolts(pin);  // calibrated mV, ~0..3100
  }
  if (n < 10) return 0.0;

  // DC offset (the 1.65 V mid-rail) is the mean of the window.
  double sum = 0;
  for (int i = 0; i < n; i++) sum += buf[i];
  double offset = sum / n;

  double sq = 0;
  for (int i = 0; i < n; i++) {
    double v = buf[i] - offset;
    sq += v * v;
  }
  return (sq / n) / 1e6;                            // V^2 (buffer is in mV)
}

// RMS amps over AVG_WINDOWS windows, with the no-load noise removed in quadrature.
float readRmsAmps(int pin) {
  double ms = 0;
  for (int w = 0; w < AVG_WINDOWS; w++) ms += readMeanSquare(pin);
  float vrms = (float)sqrt(ms / AVG_WINDOWS);
  float amps = vrms * CLAMP_AMPS_PER_VOLT;
  float noise = NOISE_RMS_AMPS;
  amps = amps > noise ? sqrtf(amps * amps - noise * noise) : 0.0f;
  if (amps < NOISE_FLOOR_AMPS) amps = 0.0f;
  return amps;
}

// ---------- network ----------
void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  Serial.printf("WiFi: connecting to %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) {
    delay(250);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf(" ok, IP %s, RSSI %d dBm\n", WiFi.localIP().toString().c_str(), WiFi.RSSI());
  } else {
    Serial.println(" failed, will retry");
  }
}

void connectMqtt() {
  if (mqtt.connected() || WiFi.status() != WL_CONNECTED) return;
  Serial.printf("MQTT: connecting to %s:%d ", MQTT_HOST, MQTT_PORT);
  const char* statusTopic = TOPIC_PREFIX "/panel/status";
  // Last Will: broker publishes "offline" if we vanish without disconnecting.
  if (mqtt.connect(MQTT_CLIENT_ID, statusTopic, 1, true, "offline")) {
    mqtt.publish(statusTopic, "online", true);
    Serial.println("ok");
  } else {
    Serial.printf("failed, rc=%d\n", mqtt.state());
  }
}

void publishFloat(const char* topic, float value, int decimals) {
  char payload[16];
  dtostrf(value, 0, decimals, payload);
  mqtt.publish(topic, payload, true);
}

// ---------- arduino ----------
void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 3000) delay(10);
  Serial.println("\nAC monitor starting");

  analogReadResolution(12);
  for (int i = 0; i < NUM_CHANNELS; i++) {
    pinMode(CLAMP_PINS[i], INPUT);
    analogSetPinAttenuation(CLAMP_PINS[i], ADC_11db);  // full scale ~3.1 V
  }

  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setBufferSize(512);
  connectWiFi();
  connectMqtt();
}

void loop() {
  connectWiFi();
  connectMqtt();
  mqtt.loop();

  if (millis() - lastPublish < PUBLISH_EVERY_MS) return;
  lastPublish = millis();

  for (int i = 0; i < NUM_CHANNELS; i++) {
    float amps = readRmsAmps(CLAMP_PINS[i]);
    float va   = amps * MAINS_VOLTAGE;
    Serial.printf("AC%d: %.2f A  %.0f VA\n", i + 1, amps, va);

    if (mqtt.connected()) {
      char topic[64];
      snprintf(topic, sizeof(topic), TOPIC_PREFIX "/ac/%d/current_a", i + 1);
      publishFloat(topic, amps, 2);
      snprintf(topic, sizeof(topic), TOPIC_PREFIX "/ac/%d/power_va", i + 1);
      publishFloat(topic, va, 0);
    }
  }
  if (mqtt.connected()) {
    char payload[16];
    snprintf(payload, sizeof(payload), "%d", WiFi.RSSI());
    mqtt.publish(TOPIC_PREFIX "/panel/rssi", payload, true);
  }
}
