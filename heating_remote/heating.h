// 唯一操作面板的任务。Apple Home 和 Telegram 都只向它提交请求，不会互相抢。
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

  // 返回请求编号；0 表示排队已满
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

  std::atomic<bool> isOn{false};     // 红灯的实际状态
  std::atomic<bool> lastOk{true};    // 最近一次操作是否成功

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
        Serial.printf("[面板] 请求%s：%s，红灯%s\n", r.on ? "开" : "关",
                      ok ? "成功" : "失败", isOn ? "亮" : "灭");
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
