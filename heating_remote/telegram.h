// 在外面用的遥控。ESP32 主动去问 Telegram 有没有新消息，路由器不用开端口。
#pragma once
#include <WiFi.h>
#include <cJSON.h>
#include <esp_crt_bundle.h>
#include <esp_http_client.h>
#include <string>
#include <time.h>
#include "heating.h"
#include "secrets.h"

class TelegramRemote {
 public:
  explicit TelegramRemote(Heating &h) : heating_(h) {}

  void begin() {
    if (!strlen(TELEGRAM_TOKEN)) {
      Serial.println("[Telegram] 没有填 token，不启用");
      return;
    }
    xTaskCreatePinnedToCore([](void *self) { static_cast<TelegramRemote *>(self)->run(); },
                            "telegram", 10240, this, 1, nullptr, 0);
  }

 private:
  static constexpr int MAX_AGE_S = 120;          // 太旧的指令不执行
  static constexpr size_t MAX_REPLY = 32 * 1024;

  void run() {
    while (WiFi.status() != WL_CONNECTED) delay(500);
    configTime(0, 0, "pool.ntp.org", "time.google.com");
    while (time(nullptr) < 1700000000) delay(500);   // 要有准确时间才能判断指令新旧
    Serial.println("[Telegram] 已启动");

    for (;;) {
      std::string reply;
      if (!call("getUpdates", updatesBody(25), reply)) {
        delay(5000);
        continue;
      }
      // 先取编号：哪怕这条消息太长解析不了，也要能跳过它
      size_t at = reply.find("\"update_id\":");
      if (at == std::string::npos) continue;
      offset_ = strtoll(reply.c_str() + at + 12, nullptr, 10) + 1;

      // 先告诉 Telegram "收到"，再动手。万一中途重启，不会把同一条指令再执行一遍。
      std::string ignored;
      if (!call("getUpdates", updatesBody(0), ignored)) continue;
      handle(reply);
    }
  }

  std::string updatesBody(int waitSeconds) {
    char b[128];
    snprintf(b, sizeof b,
             "{\"offset\":%lld,\"limit\":1,\"timeout\":%d,\"allowed_updates\":[\"message\"]}",
             (long long)offset_, waitSeconds);
    return b;
  }

  void handle(const std::string &reply) {
    cJSON *root = cJSON_Parse(reply.c_str());
    cJSON *msg = cJSON_GetObjectItem(
        cJSON_GetArrayItem(cJSON_GetObjectItem(root, "result"), 0), "message");
    cJSON *id = cJSON_GetObjectItem(cJSON_GetObjectItem(msg, "chat"), "id");
    cJSON *text = cJSON_GetObjectItem(msg, "text");
    cJSON *date = cJSON_GetObjectItem(msg, "date");
    if (cJSON_IsNumber(id) && cJSON_IsNumber(date)) {
      int64_t chat = (int64_t)id->valuedouble;
      if (chat != TELEGRAM_OWNER) {
        Serial.printf("[Telegram] 忽略陌生 chat ID：%lld（是你的话，填进 secrets.h）\n",
                      (long long)chat);
      } else if (cJSON_IsString(text)) {
        command(text->valuestring, time(nullptr) - (time_t)date->valuedouble);
      }
    }
    cJSON_Delete(root);
  }

  void command(const std::string &text, long age) {
    bool on = text == "打开", off = text == "关闭";
    if (!on && !off) {
      say(heating_.isOn ? "🔴 暖气：开" : "⚪ 暖气：关");
      return;
    }
    if (age > MAX_AGE_S) {
      say("这条指令发出太久了，没有执行。需要的话请再按一次。");
      return;
    }
    uint32_t req = heating_.request(on);
    if (!req) {
      say("正忙，请稍后再试。");
      return;
    }
    say(on ? "正在打开…" : "正在关闭…");
    while (!heating_.finished(req)) delay(200);
    const char *state = heating_.isOn ? "开" : "关";
    say(heating_.lastOk ? std::string("✅ 完成，暖气：") + state
                        : std::string("⚠️ 没有成功，请检查装置。红灯显示：") + state);
  }

  void say(const std::string &text) {
    cJSON *o = cJSON_CreateObject();
    cJSON_AddNumberToObject(o, "chat_id", (double)TELEGRAM_OWNER);
    cJSON_AddStringToObject(o, "text", text.c_str());
    cJSON_AddItemToObject(o, "reply_markup", cJSON_Parse(
        "{\"keyboard\":[[\"状态\"],[\"打开\",\"关闭\"]],\"resize_keyboard\":true}"));
    char *body = cJSON_PrintUnformatted(o);
    std::string reply;
    if (body && !call("sendMessage", body, reply)) Serial.println("[Telegram] 回复失败");
    cJSON_free(body);
    cJSON_Delete(o);
  }

  // HTTPS 请求，用系统自带的根证书验证对方确实是 Telegram
  bool call(const char *method, const std::string &body, std::string &reply) {
    std::string url = std::string("https://api.telegram.org/bot") + TELEGRAM_TOKEN + "/" + method;
    esp_http_client_config_t cfg = {};
    cfg.url = url.c_str();
    cfg.method = HTTP_METHOD_POST;
    cfg.timeout_ms = 35000;
    cfg.crt_bundle_attach = esp_crt_bundle_attach;
    esp_http_client_handle_t c = esp_http_client_init(&cfg);
    if (!c) return false;
    esp_http_client_set_header(c, "Content-Type", "application/json");

    int status = 0;
    if (esp_http_client_open(c, body.size()) == ESP_OK &&
        esp_http_client_write(c, body.data(), body.size()) == (int)body.size() &&
        esp_http_client_fetch_headers(c) >= 0) {
      status = esp_http_client_get_status_code(c);
      char buf[512];
      int n;
      while (reply.size() < MAX_REPLY && (n = esp_http_client_read(c, buf, sizeof buf)) > 0)
        reply.append(buf, n);
    }
    esp_http_client_cleanup(c);
    if (status != 200) Serial.printf("[Telegram] %s 失败，HTTP %d\n", method, status);
    return status == 200;
  }

  Heating &heating_;
  int64_t offset_ = 0;
};
