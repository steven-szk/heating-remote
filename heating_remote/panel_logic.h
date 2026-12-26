// Button logic, with no hardware code.
// Each press of SELECT moves on one mode: OFF -> AUTO -> ALL DAY -> ON -> OFF
// The lamp is always unlit in OFF and always lit in ON; in AUTO and ALL DAY it can be either.
// So if a press turns the lamp from lit to unlit, the panel is now in OFF.
#pragma once

struct PanelIO {
  virtual void press() = 0;   // press once and wait for the panel to react
  virtual bool lamp() = 0;    // is the red lamp lit
};

class PanelLogic {
 public:
  enum { UNKNOWN = -1, OFF = 0, AUTO = 1, ALL_DAY = 2, ON = 3 };
  static constexpr int MAX_OFF_PRESSES = 5;
  static constexpr int MAX_ON_PRESSES = 12;

  explicit PanelLogic(PanelIO &io) : io_(io) {}

  // Call regularly when idle. If the lamp changes by itself, someone pressed a button or the
  // timer switched, so the tracked mode can no longer be trusted.
  bool observe() {
    bool now = io_.lamp();
    if (now != lamp_) pos_ = UNKNOWN;
    lamp_ = now;
    return lamp_;
  }

  bool turnOff() {
    observe();
    for (int n = 0; lamp_ && n < MAX_OFF_PRESSES; n++) step();
    return !lamp_;
  }

  bool turnOn() {
    observe();
    if (lamp_) return true;
    for (int n = 0; n < MAX_ON_PRESSES; n++) {
      step();
      if (pos_ == ON) return true;
    }
    return false;
  }

  bool lampOn() const { return lamp_; }

 private:
  void step() {
    bool before = lamp_;
    io_.press();
    lamp_ = io_.lamp();
    if (before && !lamp_) pos_ = OFF;
    else if (pos_ != UNKNOWN) pos_ = (pos_ + 1) % 4;
    // The tracked mode contradicts the lamp: a press was missed or someone touched the panel.
    // Look for OFF again.
    if ((pos_ == OFF && lamp_) || (pos_ == ON && !lamp_)) pos_ = UNKNOWN;
  }

  PanelIO &io_;
  int pos_ = UNKNOWN;
  bool lamp_ = false;
};
