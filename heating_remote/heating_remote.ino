// 暖气遥控：替你按 Drayton 面板的 SELECT，并用红灯确认状态
#include "config.h"
#include "hardware.h"

#if CALIBRATE

Hardware hw;

void setup() {
  Serial.begin(115200);
  hw.begin();
  Serial.println("\n校准模式（串口 115200，结尾选\"换行\"）");
  Serial.println("  输入 0-180：舵机转到这个角度");
  Serial.println("  输入 p：按一下（用 config.h 里的角度）");
}

void loop() {
  if (Serial.available()) {
    String s = Serial.readStringUntil('\n');
    s.trim();
    if (s == "p") hw.press();
    else if (s.length() && isDigit(s[0])) hw.moveTo(s.toInt());
  }
  Serial.printf("光线 %4d mV -> 红灯%s\n", hw.lightMv(), hw.lamp() ? "亮" : "灭");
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
