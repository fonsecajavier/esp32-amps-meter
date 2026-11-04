// Hello world for LilyGO T-Energy-S3: prints battery voltage once per second.
// The battery (VBAT) is wired to IO3 through a 1:2 resistor divider (100k/100k),
// so the real voltage is twice what the ADC pin sees.

#define BAT_ADC_PIN 3
#define DIVIDER_RATIO 2.0f
#define NUM_SAMPLES 16

void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 5000) {
    delay(10);  // give USB CDC a moment to enumerate, but don't block forever
  }

  analogReadResolution(12);
  analogSetPinAttenuation(BAT_ADC_PIN, ADC_11db);  // full-scale ~3.1 V on the pin

  Serial.println();
  Serial.println("Hello from LilyGO T-Energy-S3!");
}

float readBatteryVoltage() {
  uint32_t sum = 0;
  for (int i = 0; i < NUM_SAMPLES; i++) {
    sum += analogReadMilliVolts(BAT_ADC_PIN);  // factory-calibrated mV reading
    delay(2);
  }
  float pinMv = (float)sum / NUM_SAMPLES;
  return pinMv * DIVIDER_RATIO / 1000.0f;
}

void loop() {
  float vbat = readBatteryVoltage();
  Serial.printf("Battery voltage: %.3f V\n", vbat);
  delay(1000);
}
