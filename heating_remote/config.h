// Pins and settings
#pragma once

// First use: 1 = test the servo and light sensor only, no network. Set to 0 once tuned.
#ifndef CALIBRATE
#define CALIBRATE 1
#endif

#ifndef USE_HOMEKIT
#define USE_HOMEKIT 1
#endif

// Pins for the classic ESP32 DevKit / WROOM-32; the S3, C3 and others need different ones
constexpr int PIN_SERVO = 18;
constexpr int PIN_LIGHT = 34;

// Servo angles, found in calibration mode. Rest and press are about 90 degrees apart.
constexpr int SERVO_REST_DEG  = 10;    // released, clear of the button
constexpr int SERVO_PRESS_DEG = 100;   // just presses the button, without forcing it
constexpr int PRESS_HOLD_MS   = 250;   // how long to hold the button
constexpr int SETTLE_MS       = 900;   // wait after release before reading the lamp

// Red lamp: note the mV for lit and unlit in calibration mode, then pick two values
// between them with a gap
constexpr int LAMP_ON_MV  = 1200;      // above this = lit
constexpr int LAMP_OFF_MV = 700;       // below this = unlit
