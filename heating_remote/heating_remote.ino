// Heating remote: presses SELECT on a Drayton panel and checks the result by its red lamp
#include "config.h"
#include "hardware.h"

#if CALIBRATE

Hardware hw;

void setup() {
  Serial.begin(115200);
  hw.begin();
  Serial.println("\nCalibration mode (115200 baud, line ending: New Line)");
  Serial.println("  0-180: move the servo to this angle");
  Serial.println("  p: press once, using the angles in config.h");
}

void loop() {
  if (Serial.available()) {
    String s = Serial.readStringUntil('\n');
    s.trim();
    if (s == "p") hw.press();
    else if (s.length() && isDigit(s[0])) hw.moveTo(s.toInt());
  }
  Serial.printf("light %4d mV -> lamp %s\n", hw.lightMv(), hw.lamp() ? "lit" : "unlit");
  delay(500);
}

#else

#include "heating.h"
#include "telegram.h"
#if USE_HOMEKIT
#include "homekit.h"
#endif

Heating heating;
TelegramRemote telegram(heating);

void setup() {
  Serial.begin(115200);
  heating.begin();
#if USE_HOMEKIT
  homekitBegin(heating);
#else
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
#endif
  telegram.begin();
}

void loop() {
#if USE_HOMEKIT
  homeSpan.poll();
#else
  delay(1000);
#endif
}

#endif
