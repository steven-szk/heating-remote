// The only task that operates the panel. Apple Home and Telegram just send it requests,
// so they never fight over the button.
#pragma once
#include <atomic>
#include "hardware.h"

class Heating {
 public:
  void begin() {
    hw_.begin();
    queue_ = xQueueCreate(4, sizeof(Request));
    isOn = logic_.observe();
    xTaskCreatePinnedToCore([](void *self) { static_cast<Heating *>(self)->run(); },
                            "heating", 4096, this, 1, nullptr, 1);
  }

  // Returns the request number; 0 means the queue is full
  uint32_t request(bool on) {
    Request r{++lastId_, on};
    pending_++;
    if (xQueueSend(queue_, &r, 0) != pdTRUE) {
      pending_--;
      return 0;
    }
    return r.id;
  }

  bool busy() const { return pending_ > 0; }
  bool finished(uint32_t id) const { return doneId_ >= id; }

  std::atomic<bool> isOn{false};     // what the red lamp actually shows
  std::atomic<bool> lastOk{true};    // whether the last operation worked

 private:
  struct Request { uint32_t id; bool on; };

  void run() {
    Request r;
    for (;;) {
      if (xQueueReceive(queue_, &r, pdMS_TO_TICKS(200)) == pdTRUE) {
        bool ok = r.on ? logic_.turnOn() : logic_.turnOff();
        isOn = logic_.lampOn();
        lastOk = ok;
        doneId_ = r.id;
        pending_--;
        Serial.printf("[panel] request %s: %s, lamp %s\n", r.on ? "on" : "off",
                      ok ? "done" : "failed", isOn ? "lit" : "unlit");
      } else {
        isOn = logic_.observe();
      }
    }
  }

  Hardware hw_;
  PanelLogic logic_{hw_};
  QueueHandle_t queue_ = nullptr;
  std::atomic<uint32_t> lastId_{0}, doneId_{0};
  std::atomic<int> pending_{0};
};
