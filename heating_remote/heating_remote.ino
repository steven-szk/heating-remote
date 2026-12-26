// Heating remote: presses SELECT on a Drayton panel and checks the result by its red lamp
#include "config.h"
#include "hardware.h"
#include "screen.h"

Screen screen;

#if CALIBRATE

Hardware hw;

void setup() {
  Serial.begin(115200);
  screen.begin();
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
  int mv = hw.lightMv();
  const char *lamp = hw.lamp() ? "lit" : "unlit";
  Serial.printf("light %4d mV -> lamp %s\n", mv, lamp);
  screen.show(String(mv), String("mV ") + lamp);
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

void showStatus() {
  const char *note = heating.busy()                  ? "Pressing"
                     : !heating.lastOk               ? "Check panel"
                     : WiFi.status() != WL_CONNECTED ? "No WiFi"
                                                     : "WiFi OK";
  screen.show(heating.isOn ? "ON" : "OFF", note);
}

void setup() {
  setCpuFrequencyMhz(CPU_MHZ);
  Serial.begin(115200);
  screen.begin();
  heating.begin();
#if USE_HOMEKIT
  homekitBegin(heating);
#else
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
#endif
  WiFi.setSleep(WIFI_PS_MIN_MODEM);    // the radio sleeps between the router's beacons
  telegram.begin();
}

void loop() {
#if USE_HOMEKIT
  homeSpan.poll();
#endif
  showStatus();
  delay(20);                           // lets the processor rest between checks
}

#endif
