# Heating Remote

**A small robotic finger for an old heating panel. Control it from your phone without opening the panel or touching the wiring.**

<img src="cad/turntable.gif" width="640" alt="Turntable animation: an orange clamp grips the right side of the heating panel, and a blue servo swings a green finger to press SELECT three times. A black shroud covers the red lamp. A small box on the clamp has a screen that changes from OFF to ON.">

[Watch in higher quality (MP4)](cad/turntable.mp4)

> **Temporary proof of concept (branch `s3-prototype`):** this version runs on an ESP32-S3-Zero or S3 Super Mini without a screen, to test the idea with parts already at hand. The box is still the one for the ESP32-C3 board, now with a screwed-on lid, and the animation still shows the version with a screen, which is on the `main` branch.

## Why

Many homes in the UK still have a heating programmer like this Drayton one. To turn the heating on, you walk over and press SELECT three times. If you forget to turn it off before you leave, it stays on. A smart thermostat means changing the wiring, which is often not an option in a rented home.

This project leaves the panel as it is. A small device presses the button for you, then looks at the red lamp to check that it worked.

## Features

- **At home:** appears in Apple Home as a switch, with no bridge or HomePod needed
- **Away from home:** check the status and turn the heating on or off in Telegram, from your account only
- **Real status:** it reads the panel's red lamp, so changes made by hand show up too
- **Manual control still works:** the finger rests clear of the SELECT button

> **Status:** the firmware compiles, and the bracket has been assembled and checked for interference in SolidWorks. **None of it has been tested on a real panel yet**, so expect to adjust some sizes and angles.

## How it works

Each press of SELECT moves the panel on by one mode:

```
OFF → AUTO → ALL DAY → ON → OFF …
```

In AUTO and ALL DAY the red lamp can be lit or unlit, so "press until it lights up" is not reliable. But it is always unlit in OFF and always lit in ON. So **if a press turns the lamp from lit to unlit, the panel has just reached OFF**:

- **Turn off:** press until the lamp goes from lit to unlit
- **Turn on:** make sure the panel is in OFF, press three times to reach ON, then check that the lamp is lit
- **If something goes wrong:** stop after a fixed number of presses and report the failure

This logic is in [`panel_logic.h`](heating_remote/panel_logic.h), separate from any hardware code.

## Parts

| Part | Notes |
|---|---|
| ESP32-S3-Zero or S3 Super Mini | 23.5 × 18 mm, with USB-C |
| MG90S servo | With its single-arm horn and screws |
| Phototransistor and 10 kΩ resistor | A visible-light type that responds to red, such as the TEPT5700 |
| 470 µF capacitor | Rated 10 V or higher |
| 5 V 2 A USB charger and cable | Use a thick 20–22 AWG cable for runs over 3 m |
| M4×20 screw and nut, M2 screws | To tighten the clamp and mount the servo |
| 2 × M3×12 screws and nuts | To hold the lid of the box |
| Hot glue | To attach the box to the clamp, and the board inside the box |
| Blu Tack | To attach the shroud to the panel and block stray light. It comes off again, unlike glue |
| Electrical tape | A few layers inside the clamp, to protect the panel |

## Wiring

![Wiring diagram](wiring.svg)

GPIO 1 and GPIO 10 are printed on both S3 boards as `1` and `10`. The ESP32-C3 board with a screen uses the same pins.

## 3D-printed bracket

Print files are in [`cad/stl/`](cad/stl). SolidWorks 2024 source files are in [`cad/solidworks/`](cad/solidworks).

| File | Purpose | Print orientation |
|---|---|---|
| `clamp.STL` | Grips the panel from the right and holds the servo | Wall side down, with supports under the front plate |
| `finger.STL` | Presses the button; fits over the servo horn | On its side, horn slot up, no supports |
| `pad.STL` | Keeps the clamp screw from marking the panel | Screw recess up |
| `box.STL` | Holds the board; glued to the right side of the clamp | Back down, no supports |
| `lid.STL` | Closes the box with two screws, with openings for the screen and the BOOT button | Front down, no supports |
| `light_shroud.STL` | Shields the light sensor; stuck over the red lamp with Blu Tack | Base down |

The box sticks out 37 mm past the right edge of the panel, and the USB cable leaves from the bottom. If there is no room there, stick it anywhere the servo wire reaches.

The box was made for the slightly larger ESP32-C3 board, so an S3 board sits loosely in it. Hold it in place with a little hot glue, with the USB-C socket in the middle of its opening. The hole in the lid does not line up with the BOOT button, so take the lid off if you need BOOT. Slide the two M3 nuts into the slots in the ears of the box before you put the lid on.

The bracket is designed for the sizes below. If your panel is different, change the numbers at the top of [`cad/build.py`](cad/build.py).

| Measurement | Size |
|---|---|
| Panel width × height × depth | 152 × 90 × 27 mm |
| Center of SELECT | 47 mm from the top, 17 mm from the right |
| Center of the red lamp | 46 mm from the top, about 52.5 mm from the right |

To rebuild the parts you need Windows, SolidWorks 2024, and Python with `pywin32`:

```
python cad/build.py       # create the parts and STL files
python cad/assemble.py    # assemble them and check the finger's full swing for interference
```

To render the animation again, you need Blender 5.2 and Pillow. The steps are at the top of [`cad/render/render.py`](cad/render/render.py).

## Setup

### 1. Calibrate (no network)

1. Open `heating_remote/heating_remote.ino` in the Arduino IDE and install ESP32 board support (compiled with 3.3.7).
2. Copy `secrets.example.h` and name the copy `secrets.h`.
3. Select the board **ESP32S3 Dev Module**, set **USB CDC On Boot** to **Enabled**, and choose the partition scheme **Minimal SPIFFS (1.9MB APP with OTA)**. If the board does not show up, hold BOOT while you plug it in. For the ESP32-C3 board with a screen, select **ESP32C3 Dev Module**, install **Adafruit SSD1306**, and set `USE_SCREEN` to `1` in `config.h`.
4. Upload, then open the serial monitor at 115200 baud with the line ending set to New Line.
5. Hold the sensor over the red lamp and note the mV reading when it is lit and unlit. Use them to set `LAMP_ON_MV` and `LAMP_OFF_MV` in `config.h`.
6. Enter `90`, then fit the finger so that it almost touches SELECT. Increase the angle a little at a time until it just presses the button, and put that angle in `SERVO_PRESS_DEG`. If the finger moves the wrong way, decrease the angle instead, and set `SERVO_REST_DEG` to about 90 more than the press angle.
7. Upload again and enter `p` to test. Each press should move the panel on by exactly one mode.

### 2. Connect

1. Install **HomeSpan** from the Library Manager (compiled with 2.1.8).
2. Put your WiFi name and password in `secrets.h`. It must be a 2.4 GHz network.
3. In Telegram, send `/newbot` to **@BotFather** and put the token it gives you in `secrets.h`.
4. Set `CALIBRATE` to `0` in `config.h` and upload.
5. Send your bot any message. The serial monitor shows your chat ID. Put it in `TELEGRAM_OWNER` and upload once more.

### 3. Add it to Apple Home

In the Home app, choose Add Accessory, then More Options, then Heating. The setup code is `466-37-726`, the HomeSpan default. When the app warns about an uncertified accessory, choose Add Anyway.

## Power use

It runs from a USB charger, because WiFi has to stay connected for Apple Home. To keep the power low:

- The WiFi radio sleeps between the router's beacons, and the processor runs at 80 MHz and rests between checks
- The lamp is checked once a second, and one Telegram connection is kept open instead of making a new one each time
- The servo gets no signal except while it moves

Espressif measured [about 21 mA](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32c3/api-guides/low-power-mode/low-power-mode-wifi.html) for an ESP32-C3 chip alone with WiFi connected in this sleep mode, at 160 MHz. The S3 may differ. The whole device has not been measured yet.

## Safety

- **Do not open the heating panel.** It may contain 230 V mains wiring. This device only touches the case and the button, and takes no power from the panel.
- Tighten the clamp screw only until the bracket stops moving, so that it does not bend the case.
- `secrets.h` holds your WiFi password and Telegram token. Git ignores it; do not upload it.

## Known limits

- A lit lamp counts as "on". The device does not tell AUTO, ALL DAY and ON apart.
- The lamp shows that the panel is calling for heat, not that the boiler is firing at that moment.
- If a press is missed on the way from OFF to ON while the lamp is also lit in ALL DAY, the device stops in ALL DAY and reports success. A well-calibrated press avoids this.
- If the internet or the device's power fails, you cannot control it remotely, and the panel stays as it was.
- Without a HomePod or Apple TV, Apple Home only works on your home WiFi.

## Files

```
heating_remote/   ESP32 firmware (Arduino)
cad/              SolidWorks scripts, source files, STL files and the animation
wiring.svg        Wiring diagram
```

This project is not affiliated with Drayton, Apple or Telegram.
