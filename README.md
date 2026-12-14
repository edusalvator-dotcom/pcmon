# pcmon

Reverse scrcpy: your Android phone works as a monitor for your Linux PC over USB (adb). Nothing gets installed on the phone. A small `.jar` is pushed to `/data/local/tmp` and started with `app_process`, the same way scrcpy does it, and it disappears on reboot.

## Requirements (PC)
- Linux with X11 (not Wayland)
- Python 3, adb, ffmpeg with libx264

## Usage
```
python3 pcmon.py                     # mirror the main screen
python3 pcmon.py --extend            # extra monitor (spacedesk mode)
python3 pcmon.py --extend --landscape
python3 pcmon.py --touch             # touching the phone moves and clicks the mouse
```
Press Ctrl+C to stop. It cleans up the phone process, the adb forward, and the screen-on setting.

## How it works
- PC: `ffmpeg x11grab` → H.264 (single slice, AUD) → `adb forward tcp:27183`
- Phone: `PcView` (src/) decodes with MediaCodec onto a SurfaceFlinger layer on top of everything

## Build the jar
```
javac -source 8 -target 8 -cp android.jar -d cls src/PcView.java
d8 --min-api 29 --lib android.jar --output out cls/*.class
(cd out && jar cf ../pcview.jar classes.dex)
```
