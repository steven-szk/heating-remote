// The 72x40 OLED on the ESP32-C3 board
#pragma once
#include <Arduino.h>
#include "config.h"

#if USE_SCREEN
#define SSD1306_NO_SPLASH
#include <Adafruit_SSD1306.h>
#include <Wire.h>

class Screen {
 public:
  void begin() {
    pinMode(PIN_BUTTON, INPUT_PULLUP);
    Wire.begin(PIN_SDA, PIN_SCL);
    Wire.beginTransmission(0x3C);
    if (Wire.endTransmission() != 0 || !oled_.begin(SSD1306_SWITCHCAPVCC, 0x3C, false, false)) {
      Serial.println("[screen] not found, running without it");
      return;
    }
    // The library sets up a 128x64 panel. These values are for the 72x40 one.
    for (uint8_t c : {0xA8, 0x27, 0xAD, 0x30, 0xD9, 0x22, 0xDB, 0x20}) oled_.ssd1306_command(c);
    if (SCREEN_FLIP) {
      oled_.ssd1306_command(0xA0);
      oled_.ssd1306_command(0xC0);
    }
    oled_.setTextColor(SSD1306_WHITE);
    ok_ = true;
    wake();
  }

  // Call often. It only sends anything to the screen when something has changed.
  void show(const String &big, const String &small) {
    if (!ok_) return;
    uint32_t now = millis();
    if (big != big_ || small != small_) {
      big_ = big;
      small_ = small;
      wake();
      draw();
    }
    if (digitalRead(PIN_BUTTON) == LOW) wake();
    if (bright_ && now - wokeAt_ > SCREEN_BRIGHT_S * 1000UL) sleep();
    if (now - movedAt_ > 60000) {      // move the text a little, so it does not burn in
      movedAt_ = now;
      shift_ = (shift_ + 1) % 4;
      draw();
    }
  }

 private:
  void wake() {
    wokeAt_ = millis();
    if (bright_) return;
    bright_ = true;
    contrast(0xAF);
    oled_.ssd1306_command(SSD1306_DISPLAYON);
  }

  void sleep() {
    bright_ = false;
    if (SCREEN_STAYS_ON) contrast(0x01);
    else oled_.ssd1306_command(SSD1306_DISPLAYOFF);
  }

  void contrast(uint8_t level) {
    oled_.ssd1306_command(SSD1306_SETCONTRAST);
    oled_.ssd1306_command(level);
  }

  void draw() {
    constexpr int LEFT = 28;           // the visible 72 columns start here
    oled_.clearDisplay();
    oled_.setTextSize(3);
    oled_.setCursor(LEFT + shift_, 2);
    oled_.print(big_);
    oled_.setTextSize(1);
    oled_.setCursor(LEFT + shift_, 30);
    oled_.print(small_);
    oled_.display();
  }

  Adafruit_SSD1306 oled_{128, 64, &Wire, -1};
  String big_, small_;
  bool ok_ = false, bright_ = false;
  uint32_t wokeAt_ = 0, movedAt_ = 0;
  int shift_ = 0;
};

#else

// No screen fitted: the same functions, doing nothing
class Screen {
 public:
  void begin() {}
  void show(const String &, const String &) {}
};

#endif
