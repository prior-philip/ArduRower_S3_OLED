# ESP32-S3-Zero + SH1107 128x128 port

Port of https://github.com/zpukr/ArduRower (original: Heltec WiFi Kit 32 + SSD1306 128x64).

## Arduino IDE setup
- Board package: **esp32 by Espressif 3.3.x** (Boards Manager; tested with 3.3.13 and 2.0.9, **not 4.x** - it has a new BLE API), board **ESP32S3 Dev Module**
- Tools > **USB CDC On Boot: Enabled**
- Library Manager: **U8g2**
- Open `ArduRower_S3_OLED/ArduRower_S3_OLED.ino` (RunningAverage.h/.cpp stay in the same folder)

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

## Timer and display
- Rowing time runs only while m/s and strokes/min are both non-zero. While paused, the display shows a
  **pause timer** instead (inverted, white box): time since the current pause started, from 0 for every
  pause. When rowing resumes, the rowing time continues. BLE always sends the rowing (moving) time.
  The pause is detected a few seconds after the last stroke (when the stroke rate times out).
- Rows: meters, m/s, strokes/min, strokes in this session.
- Turn dot (top right) toggles filled/hollow on every full turn (`MAGNETS_PER_ROUND` pulses on the
  flywheel, every pulse on the pulley); it is sent to the display on its own 8x8 tile right away.

## Garmin data field
A Connect IQ data field for the fenix 7X is in [`ConnectIQ/`](ConnectIQ/README.md).

## Sensor concept (`SENSOR_MODE`)
- `SENSOR_PULLEY` (default): one magnet on the strap deflection pulley (`PULLEY_DIAMETER_CM`, 11 cm).
  The pulley turns forward on the drive and back on the recovery, so a stroke shows as
  3 drive pulses, a pause at the finish, 3 recovery pulses and a longer pause at the catch.
  A stroke is counted at the first pulse after the catch pause (gap >= `STROKE_GAP_MIN_MS` and
  >= `STROKE_GAP_PCT` % of the median pulse interval, not earlier than `STROKE_LOCKOUT_PCT` % of the
  last stroke). Stroke rate = average of the last 3 stroke periods.
  Boat speed is **estimated**: `SPEED_FACTOR_K` x handle speed over the first `DRIVE_SPEED_INTERVALS`
  intervals of the drive (average of the last 3 strokes); distance = speed integrated over time,
  power = 2.8 x speed^3. Without a reference monitor, K = 2.8 is a starting value: if you know a real
  distance, set `K_new = K_old x real / shown`.
- `SENSOR_FLYWHEEL` (default on this branch): magnet(s) on the paddle/flywheel shaft
  (`MAGNETS_PER_ROUND`, default 2). Distance = pulses / (`MAGNETS_PER_ROUND` x `CLICKS_PER_METER_PER_MAGNET`);
  0.789 is the WaterRower value, raise it if the pace feels too fast.
  Stroke detection compares each pulse interval with the interval of the same magnet one revolution
  earlier (uneven magnet spacing cancels out): a stroke is counted when the flywheel speeds up by more
  than `FLY_ACCEL_PCT` (6 %) per revolution, at most once per `FLY_LOCKOUT_PCT` (50 %) of the last stroke
  period (min `FLY_LOCKOUT_MIN_MS`). Stroke rate = average of the last 3 strokes.
  Replay tested on a Skandika log (2 magnets) at 17, 25 and 36 spm.

`tools/replay_pulse_log.py <log>` (pulley) and `tools/replay_flywheel_log.py <log> [magnets] [accel_pct]` (flywheel)
replay a raw pulse log (`PULSE_LOG 1`) through the firmware logic on a PC.

## Options (top of the sketch)
- `MAGNETS_PER_ROUND` (default 4): magnets on the rotor = reed pulses per revolution. Meters per pulse
  and the stroke-detection thresholds scale with it (4 -> 3.156 pulses/m as in the original firmware).
  Values other than 4 are scaled from the original 4-magnet/1-magnet settings and not tested on a rower.
- Demo mode (in pulley mode it replays the recorded pulley pulse pattern): on the "Waiting for start" screen hold BOOT for 1 s. A simulated rower (`SIM_SPM` = 30 strokes/min,
  about 3.7 m/s) feeds the normal chain, so display and BLE data to the watch/app can be checked without a rower.
  "SIM" is shown top-left; any button press ends it. Allow ~20 s for the stroke rate average to settle.

Screen rotation: `DISPLAY_ROTATION` (default U8G2_R1 like AirSuspension).

---

# ArduRower
The project was created on the basis of the ESP32 board (Heltec WiFi Kit 32 - cheap ESP32 board with OLED & LiPo battery interface) for equipping chinese clones of waterrower like Incline, XtremepowerUS, Hunter, Fit-On or DIY rowing machines with a 0.96-inch OLED screen and bluetooth interface. The device have emulates the work of the original WaterRower S4 equipped with a bluetooth comm module. Tested work with the **Coxswain** app, which allows to record and export your workouts to Garmin Connect and/or Strava, work with **Kinomap**, **HOLOFIT** and probably other applications that support the **FiTness Machine Service** protocol better known as **FTMS**. To connect to your rowing machine, you only need to attach two GND and GPIO2 wires to the RPM sensor (you can add 1kΩ resistor or similar on each wire for protection ESP32 board). You can also connect the battery to GPIO33 through a divider of two resistors: 220kΩ resistance connects to "+" of LiPo battery and GPIO33, 100kΩ resistance to GND and GPIO33

![alt tag](https://raw.githubusercontent.com/zpukr/ArduRower/main/onrower.jpg)
![alt tag](https://raw.githubusercontent.com/zpukr/ArduRower/main/heltec.jpg)
![alt tag](https://raw.githubusercontent.com/zpukr/ArduRower/main/Coxswain.jpg)
![alt tag](https://raw.githubusercontent.com/zpukr/ArduRower/main/kinomap.jpg)

It is possible to write directly to the Garmin Connect using the Connect IQ DataField **ArduRower-IQ** https://apps.garmin.com/en-US/apps/0e10bae1-9753-4915-b856-040d0cbdd82a 

![alt tag](https://raw.githubusercontent.com/zpukr/ArduRower/main/garmin.jpg)
![alt tag](https://raw.githubusercontent.com/zpukr/ArduRower/main/garmin_connect.jpg)

Rower side based on sketch **WaterRino**: https://github.com/adruino-io/waterrino                          
Bluetooth side on sketch **WaterRower S4BL3 Bluetooth BLE for S4**: https://github.com/vibr77/wr_s4bl3_samd
