// Pins and settings
#pragma once

// First use: 1 = test the servo and light sensor only, no network. Set to 0 once tuned.
#ifndef CALIBRATE
#define CALIBRATE 1
#endif

#ifndef USE_HOMEKIT
#define USE_HOMEKIT 1
#endif

// 0 = ESP32-S3-Zero or S3 Super Mini without a screen, 1 = ESP32-C3 board with the 0.42 inch OLED
#ifndef USE_SCREEN
#define USE_SCREEN 0
#endif

// Pins. The servo and the light sensor use the same ones on all three boards.
constexpr int PIN_SERVO = 10;
constexpr int PIN_LIGHT = 1;           // must be one of GPIO 0-4, which can read a voltage
#if CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BUTTON = 0;
#else
constexpr int PIN_BUTTON = 9;          // BOOT button on the board: wakes the screen
#endif
constexpr int PIN_SDA = 5, PIN_SCL = 6;   // wired to the OLED on the board

// Servo angles, found in calibration mode. Rest and press are about 90 degrees apart.
constexpr int SERVO_REST_DEG  = 10;    // released, clear of the button
constexpr int SERVO_PRESS_DEG = 100;   // just presses the button, without forcing it
constexpr int PRESS_HOLD_MS   = 250;   // how long to hold the button
constexpr int SETTLE_MS       = 900;   // wait after release before reading the lamp

// Red lamp: note the mV for lit and unlit in calibration mode, then pick two values
// between them with a gap
constexpr int LAMP_ON_MV  = 1200;      // above this = lit
constexpr int LAMP_OFF_MV = 700;       // below this = unlit

// Power saving
constexpr int CPU_MHZ       = 80;      // the lowest speed that WiFi works at
constexpr int LAMP_CHECK_MS = 1000;    // how often to look at the lamp when idle
constexpr int SCREEN_BRIGHT_S = 30;    // full brightness for this long after a change
constexpr bool SCREEN_STAYS_ON = true; // true = then dim the screen, false = switch it off
constexpr bool SCREEN_FLIP = false;    // set to true if the text is upside down
