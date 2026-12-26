// The switch in Apple Home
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

  // The switch was tapped on the phone
  boolean update() override {
    return heating.request(power->getNewVal()) != 0;
  }

  // Keep the phone in step with the red lamp. Hold still while pressing, to avoid flicker.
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
  new Characteristic::Name("Heating");
  new HeatingSwitch(heating);
}
