// Remote control for when you are out. The ESP32 asks Telegram for new messages, so no router
// port has to be opened.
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
      Serial.println("[Telegram] no token set, disabled");
      return;
    }
    xTaskCreate([](void *self) { static_cast<TelegramRemote *>(self)->run(); },
                "telegram", 10240, this, 1, nullptr);
  }

 private:
  static constexpr int MAX_AGE_S = 120;          // ignore commands older than this
  static constexpr int POLL_S = 50;              // how long Telegram holds a request open
  static constexpr size_t MAX_REPLY = 32 * 1024;

  void run() {
    while (WiFi.status() != WL_CONNECTED) delay(500);
    configTime(0, 0, "pool.ntp.org", "time.google.com");
    while (time(nullptr) < 1700000000) delay(500);   // needed to tell how old a command is
    Serial.println("[Telegram] running");

    for (;;) {
      std::string reply;
      if (!call("getUpdates", updatesBody(POLL_S), reply)) {
        delay(5000);
        continue;
      }
      // Read the number first, so that a message too long to parse can still be skipped
      size_t at = reply.find("\"update_id\":");
      if (at == std::string::npos) continue;
      offset_ = strtoll(reply.c_str() + at + 12, nullptr, 10) + 1;

      // Confirm receipt before acting, so a restart halfway never runs the same command twice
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
        Serial.printf("[Telegram] ignored unknown chat ID %lld (if it is yours, put it in secrets.h)\n",
                      (long long)chat);
      } else if (cJSON_IsString(text)) {
        command(text->valuestring, time(nullptr) - (time_t)date->valuedouble);
      }
    }
    cJSON_Delete(root);
  }

  void command(const std::string &text, long age) {
    bool on = text == "Turn on", off = text == "Turn off";
    if (!on && !off) {
      say(heating_.isOn ? "🔴 Heating is on" : "⚪ Heating is off");
      return;
    }
    if (age > MAX_AGE_S) {
      say("That command was too old, so I ignored it. Send it again if you still want it.");
      return;
    }
    uint32_t req = heating_.request(on);
    if (!req) {
      say("Busy, please try again in a moment.");
      return;
    }
    say(on ? "Turning on…" : "Turning off…");
    while (!heating_.finished(req)) delay(200);
    const char *state = heating_.isOn ? "on" : "off";
    say(heating_.lastOk ? std::string("✅ Done, heating is ") + state
                        : std::string("⚠️ That did not work, please check the device. The lamp says: ") + state);
  }

  void say(const std::string &text) {
    cJSON *o = cJSON_CreateObject();
    cJSON_AddNumberToObject(o, "chat_id", (double)TELEGRAM_OWNER);
    cJSON_AddStringToObject(o, "text", text.c_str());
    cJSON_AddItemToObject(o, "reply_markup", cJSON_Parse(
        "{\"keyboard\":[[\"Status\"],[\"Turn on\",\"Turn off\"]],\"resize_keyboard\":true}"));
    char *body = cJSON_PrintUnformatted(o);
    std::string reply;
    if (body && !call("sendMessage", body, reply)) Serial.println("[Telegram] reply failed");
    cJSON_free(body);
    cJSON_Delete(o);
  }

  // HTTPS request, checked against the built-in root certificates to make sure it is Telegram.
  // The connection stays open between requests, because setting up a new one takes a lot of work.
  bool call(const char *method, const std::string &body, std::string &reply) {
    bool reused = client_ != nullptr;
    int status = send(method, body, reply);
    if (status < 0 && reused) status = send(method, body, reply);   // it had gone stale, so start afresh
    if (status != 200) Serial.printf("[Telegram] %s failed, HTTP %d\n", method, status);
    return status == 200;
  }

  // Returns the HTTP status, or -1 if there was no answer
  int send(const char *method, const std::string &body, std::string &reply) {
    std::string url = std::string("https://api.telegram.org/bot") + TELEGRAM_TOKEN + "/" + method;
    if (!client_) {
      esp_http_client_config_t cfg = {};
      cfg.url = url.c_str();
      cfg.method = HTTP_METHOD_POST;
      cfg.timeout_ms = (POLL_S + 10) * 1000;
      cfg.crt_bundle_attach = esp_crt_bundle_attach;
      cfg.keep_alive_enable = true;
      cfg.user_data = this;
      cfg.event_handler = [](esp_http_client_event_t *e) {
        auto *self = static_cast<TelegramRemote *>(e->user_data);
        if (e->event_id == HTTP_EVENT_ON_DATA && self->reply_ && self->reply_->size() < MAX_REPLY)
          self->reply_->append(static_cast<char *>(e->data), e->data_len);
        return ESP_OK;
      };
      client_ = esp_http_client_init(&cfg);
      if (!client_) return -1;
      esp_http_client_set_header(client_, "Content-Type", "application/json");
    }
    reply.clear();
    reply_ = &reply;
    esp_http_client_set_url(client_, url.c_str());
    esp_http_client_set_post_field(client_, body.data(), body.size());
    esp_err_t err = esp_http_client_perform(client_);
    int status = err == ESP_OK ? esp_http_client_get_status_code(client_) : -1;
    reply_ = nullptr;
    esp_http_client_set_post_field(client_, nullptr, 0);
    if (err != ESP_OK) {
      esp_http_client_cleanup(client_);
      client_ = nullptr;
    }
    return status;
  }

  esp_http_client_handle_t client_ = nullptr;
  std::string *reply_ = nullptr;
  Heating &heating_;
  int64_t offset_ = 0;
};
