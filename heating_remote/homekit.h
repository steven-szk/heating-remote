// Apple Home 里的开关
#pragma once
#include <HomeSpan.h>
#include "heating.h"
#include "secrets.h"

struct HeatingSwitch : Service::Switch {
  Heating &heating;
  SpanCharacteristic *power;

  explicit HeatingSwitch(Heating &h) : heating(h) {
    power = new Characteristic::On(h.isOn);
  }

  // 在手机上点了开关
  boolean update() override {
    return heating.request(power->getNewVal()) != 0;
  }

  // 让手机上的状态跟着红灯走。正在按的时候先不动，免得来回跳。
  void loop() override {
    if (!heating.busy() && power->timeVal() > 1000 && power->getVal<bool>() != heating.isOn)
      power->setVal(heating.isOn.load());
  }
};

inline void homekitBegin(Heating &heating) {
  homeSpan.setWifiCredentials(WIFI_NAME, WIFI_PASSWORD);
  homeSpan.begin(Category::Switches, "Heating");
  new SpanAccessory();
  new Service::AccessoryInformation();
  new Characteristic::Identify();
  new Characteristic::Name("暖气");
  new HeatingSwitch(heating);
}
