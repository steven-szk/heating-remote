// 引脚和可调参数
#pragma once

// 第一次使用：设为 1，只调舵机和传感器，不联网。调好后改成 0。
#ifndef CALIBRATE
#define CALIBRATE 1
#endif

#ifndef USE_HOMEKIT
#define USE_HOMEKIT 1
#endif

// 引脚（按经典 ESP32 DevKit / WROOM-32；S3、C3 等型号要换引脚）
constexpr int PIN_SERVO = 18;
constexpr int PIN_LIGHT = 34;

// 舵机：角度在校准模式里试出来。松开和按下大约差 90 度
constexpr int SERVO_REST_DEG  = 10;    // 松开，不碰按钮
constexpr int SERVO_PRESS_DEG = 100;   // 刚好按下，不要顶死
constexpr int PRESS_HOLD_MS   = 250;   // 按住多久
constexpr int SETTLE_MS       = 900;   // 松开后等多久再看灯

// 红灯：在校准模式里看亮、灭各是多少 mV，两个值取在中间并留出间隔
constexpr int LAMP_ON_MV  = 1200;      // 高于它 = 亮
constexpr int LAMP_OFF_MV = 700;       // 低于它 = 灭
