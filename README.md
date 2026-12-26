# ESP32-S3-Zero + SH1107 128x128 port

Port of https://github.com/zpukr/ArduRower (original: Heltec WiFi Kit 32 + SSD1306 128x64).

## Arduino IDE setup
- Board package: **esp32 by Espressif 3.3.x** (Boards Manager; tested with 3.3.13 and 2.0.9, **not 4.x** - it has a new BLE API), board **ESP32S3 Dev Module**
- Tools > **USB CDC On Boot: Enabled**
- Library Manager: **U8g2**
- Open `ArduRower_S3_OLED/ArduRower_S3_OLED.ino` (RunningAverage.h/.cpp stay in the same folder)

## Compile and upload the firmware

1. Install [Arduino IDE](https://www.arduino.cc/en/software) 2.x or 1.8.x and add Espressif's board support:
   - Open **Preferences**.
   - Add `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json` to **Additional boards manager URLs**.
   - Open **Boards Manager**, search for `esp32`, and install **esp32 by Espressif Systems** version **3.3.x**.
2. Use **Tools** to configure:
   - Board: **ESP32S3 Dev Module**.
   - USB CDC On Boot: **Enabled**.
   - Flash Mode: **QIO** (normally a suitable default).
   - USB Mode: **Hardware CDC and JTAG**.
   - Upload mode: **UART0 / Hardware CDC** if available for the selected board package.
   - Port: select the serial port that appears when the ESP32-S3 is connected by USB.
3. Open **Sketch > Include Library > Manage Libraries**, search for `U8g2`, and install the library.
4. Open `ArduRower_S3_OLED/ArduRower_S3_OLED.ino` from this repository.
5. Check the hardware options near the top of the sketch:
   - The default OLED is SH1107 128x128 on I2C pins SDA=8 and SCL=9.
   - `SENSOR_MODE` defaults to `SENSOR_FLYWHEEL`; change to `SENSOR_PULLEY` only for the pulley sensor setup.
   - Set `ENABLE_BATTERY` to `1` and configure `BATPIN=1` only when the battery divider is fitted.
   - Set `MAGNETS_PER_ROUND` to match the number of magnets on the flywheel.
6. Select **Sketch > Verify/Compile**. Fix any compiler error about a missing board/BLE API before uploading.
7. Connect the board while holding **BOOT** if it is not detected. Select the new serial port, then use **Upload**.
8. On first boot, open **Tools > Serial Monitor** at `115200` baud. The OLED should show "ArduRower" and the board should advertise the BLE name configured by `BLE_SERVICE_NAME`.

### Alternative: ready-made firmware

Prebuilt `.bin` files are in [`firmware`](firmware). They may not match every sensor, OLED, battery, or board configuration. When in doubt, compile the sketch and check the constants for your hardware.

## Wiring (Waveshare ESP32-S3-Zero)
| Function | GPIO |
|---|---|
| OLED SDA / SCL (SH1107, 0x3C) | 8 / 9 (same as AirSuspension) |
| Reed switch (other side to GND) | 2 |
| Button (reset trip) | 0 (onboard BOOT) |
| Battery sense (optional, `ENABLE_BATTERY 1`) | 1, 1:1 divider from VBAT |

## Power / deep sleep
- CPU runs at 80 MHz (`CPU_MHZ`, the minimum with BLE active; default would be 240). That is the only measure while rowing.
- No reed pulse for 1 s (`IDLE_DETECT_MS`) = idle: the display refresh drops from 5x/s to 1x/s.
- No pulse for `IDLE_SLEEP_MS` (5 min) -> display off + deep sleep, whether a watch/app is connected or not
  (the BLE link drops). The next reed pulse (GPIO2 LOW, internal pull-up kept in sleep) wakes and restarts the sketch (~1 s boot).
- Make sure the reed switch is not parked closed, otherwise it wakes immediately.

## Raw pulse log
With `PULSE_LOG 1` every raw reed edge (before debouncing) is printed over USB serial (115200) as
`E,<micros>,<level>` (0 = contact closed, 1 = open). Used to analyse the pulse pattern, e.g. with the
magnet on the deflection pulley. Set to 0 for normal use.

## Garmin Connect IQ watch app

The app is in [`ConnectIQ`](ConnectIQ). It is a Connect IQ data field for the Garmin fenix 7X and connects to the ArduRower ESP32-S3 over BLE (FTMS Rower Data).

### Install a prebuilt app

1. Use a USB cable to connect the watch to a computer.
2. Copy [`ConnectIQ/ARower.prg`](ConnectIQ/ARower.prg) to the watch's `GARMIN/APPS/` folder.
3. Safely eject the watch.
4. Start **Indoor Rowing** (or another compatible activity).
5. Edit a data screen and add **Connect IQ data field > ArduRower S3**.
6. On the rower, start rowing or use the firmware demo mode. The app should scan and connect to the BLE service `WR S4BL3`.

The included `ARower.prg` is intended for devices compatible with the manifest. The manifest currently declares the Garmin fenix 7X (`fenix7x`).

### Compile and install the app from source

1. Install [Connect IQ SDK Manager](https://developer.garmin.com/connect-iq/sdk/) and install a current Connect IQ SDK.
2. Install the **Monkey C** extension for Visual Studio Code.
3. Open the `ConnectIQ` folder in VS Code.
4. Generate a developer key in the Connect IQ SDK if requested, and keep the key in a safe location.
5. In the Monkey C extension, run **Monkey C: Build for Device** and select `fenix7x`, or run the equivalent command for your target product.
   - The project entry is `ConnectIQ/monkey.jungle`.
   - Source files are in `ConnectIQ/source/` and resources are in `ConnectIQ/resources/`.
6. Install the generated `.prg` to `GARMIN/APPS/` on the watch by USB, or use Garmin's Connect IQ simulator/test workflow for development.

The simulator only supports BLE with a Nordic nRF52 dongle in the documented setup. BLE behavior should therefore be tested on the watch. Debug output from `System.println()` may appear in `GARMIN/APPS/LOGS/<name>.TXT` after creating an empty file with that name.

### Using the watch app

- The app scans for the FTMS service `0x1826` and also checks for the advertised name `WR S4BL3`.
- Full-screen field: rowing time, meters, pace/500 m, strokes/min, watts, stroke count, and rower battery.
- Start/stop in the activity controls the watch workout; the app reconnects to the rower automatically when possible.
- Pace is displayed in seconds per 500 m. Standing still is reported as 65535 by the original implementation.

Other watches: add their Connect IQ product ID to `manifest.xml` (for example, replace/add product entries alongside `fenix7x`).

## Timer and display
- Rowing time runs only while m/s and strokes/min are both non-zero. While paused, the display shows a
  **pause timer** instead (inverted, white box): time since the current pause started, from 0 for every
  pause. When rowing resumes, the rowing time continues. BLE always sends the rowing (moving) time.
  The pause is detected a few seconds after the last stroke (when the stroke rate times out).
- Rows: meters, m/s, strokes/min, strokes in this session.
- Bluetooth symbol (top left): blinks while advertising (waiting for the watch/app), solid while connected.
- Turn dot (top right) toggles filled/hollow on every full turn (`MAGNETS_PER_ROUND` pulses on the
  flywheel, every pulse on the pulley); it is sent to the display on its own 8x8 tile right away.

## Garmin data field
A Connect IQ data field for the fenix 7X is in [`ConnectIQ/`](ConnectIQ).

![garmin](https://raw.githubusercontent.com/zpukr/ArduRower/main/garmin.jpg)
![garmin_connect](https://raw.githubusercontent.com/zpukr/ArduRower/main/garmin_connect.jpg)

Rower side based on sketch **WaterRino**: https://github.com/adrduino-io/waterrino
Bluetooth side on sketch **WaterRower S4BL3 Bluetooth BLE for S4**: https://github.com/vibr77/wr_s4bl3_samd
