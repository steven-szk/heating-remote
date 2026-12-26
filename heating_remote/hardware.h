// 舵机和光敏传感器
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

  // 转到位后停掉信号，舵机不会一直嗡嗡响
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

  // 约 100ms 的平均值，滤掉灯闪和噪声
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
