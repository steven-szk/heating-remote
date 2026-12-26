// Servo and light sensor
#pragma once
#include <Arduino.h>
#include "config.h"
#include "panel_logic.h"

class Hardware : public PanelIO {
 public:
  void begin() {
    analogSetPinAttenuation(PIN_LIGHT, ADC_11db);
    ledcAttach(PIN_SERVO, 50, 14);
    moveTo(SERVO_REST_DEG);
  }

  // Stop the signal once in position, so the servo does not keep buzzing
  void moveTo(int deg) {
    drive(deg);
    delay(350);
    ledcWrite(PIN_SERVO, 0);
  }

  void press() override {
    drive(SERVO_PRESS_DEG);
    delay(200 + PRESS_HOLD_MS);
    moveTo(SERVO_REST_DEG);
    delay(SETTLE_MS);
  }

  // Average over about 100 ms, to filter out flicker and noise
  int lightMv() {
    uint32_t sum = 0;
    for (int i = 0; i < 50; i++) {
      sum += analogReadMilliVolts(PIN_LIGHT);
      delay(2);
    }
    return sum / 50;
  }

  bool lamp() override {
    int mv = lightMv();
    if (mv >= LAMP_ON_MV) lamp_ = true;
    else if (mv <= LAMP_OFF_MV) lamp_ = false;
    return lamp_;
  }

 private:
  void drive(int deg) {
    uint32_t us = map(constrain(deg, 0, 180), 0, 180, 500, 2400);
    ledcWrite(PIN_SERVO, us * 16384 / 20000);
  }
  bool lamp_ = false;
};
