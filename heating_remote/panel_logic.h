// 按键逻辑，不含任何硬件代码。
// SELECT 每按一下：OFF -> AUTO -> ALL DAY -> ON -> OFF
// OFF 时灯一定灭，ON 时灯一定亮；AUTO 和 ALL DAY 时都有可能。
// 所以按一下后灯由亮变灭，就说明现在是 OFF。
#pragma once

struct PanelIO {
  virtual void press() = 0;   // 按一下并等面板反应
  virtual bool lamp() = 0;    // 红灯是否亮
};

class PanelLogic {
 public:
  enum { UNKNOWN = -1, OFF = 0, AUTO = 1, ALL_DAY = 2, ON = 3 };
  static constexpr int MAX_OFF_PRESSES = 5;
  static constexpr int MAX_ON_PRESSES = 12;

  explicit PanelLogic(PanelIO &io) : io_(io) {}

  // 平时定期调用。灯自己变了，说明有人按过或定时器动作，档位不再可信。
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
    // 推算和红灯矛盾：漏按过，或有人动过。重新找 OFF。
    if ((pos_ == OFF && lamp_) || (pos_ == ON && !lamp_)) pos_ = UNKNOWN;
  }

  PanelIO &io_;
  int pos_ = UNKNOWN;
  bool lamp_ = false;
};
