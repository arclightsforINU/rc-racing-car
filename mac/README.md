# WheelMonitor for macOS

This directory contains the macOS version of WheelMonitor for the Thrustmaster T98 Ferrari 296 GTB racing wheel.

The current macOS app uses Qt/PySide6 for the interface. It reads the T98 directly through macOS IOKit and retains `pygame`/SDL as a fallback. The older Tk prototype is kept as `wheel_monitor_mac.py`, but the distributed app and source launcher use `wheel_monitor_mac_qt.py`.

## Current Distribution

The ready-to-use macOS package is:

```text
mac/WheelMonitorMac.app.zip
```

Extract the archive and launch `WheelMonitorMac.app`. For the most reliable launch behavior, copy the app to the Desktop or `/Applications` before opening it.

During local testing, the working app bundle was also copied to:

```text
/Users/nabi/Desktop/WheelMonitorMac.app
```

If macOS blocks the first launch, Control-click `WheelMonitorMac.app`, choose `Open`, then approve the prompt. Depending on the connection method, macOS may request Input Monitoring, Bluetooth, or USB/HID permission.

## Run from Python

```zsh
cd mac
python3 -m pip install -r requirements.txt
python3 wheel_monitor_mac_qt.py
```

`requirements.txt` includes `pygame-ce` (the community edition of pygame, imported as `pygame`; it has wheels for current Python releases), which the car sound also uses. The car link, dashboard and sound live in `../carlink/` (shared with the Windows program); see the top-level README.

Sound: `RunWheelMonitor.command` exports `SDL_AUDIODRIVER=dummy`, so a program started with it is silent and the dashboard says "Sound off: SDL_AUDIODRIVER=dummy". The other launchers and `python3 wheel_monitor_mac_qt.py` leave the audio driver alone.

You can also double-click:

```text
mac/run_wheel_monitor.command
```

The launcher creates or reuses a virtual environment under the system temporary directory and runs `wheel_monitor_mac_qt.py`.

## Build a macOS App

```zsh
cd mac
./build_mac_app.command
```

The build includes a local PyInstaller workaround that extracts the arm64
slice from universal Mach-O files without Apple's `lipo` command. The bundled
PySide6 and pygame binaries already use relocatable loader paths. The helper
preserves those paths and rewrites the few remaining absolute dependencies to
`@loader_path`-relative locations instead of invoking `install_name_tool`.
Building the app therefore does not require accepting the Xcode license.

The build script creates:

```text
mac/dist/WheelMonitorMac.app
```

The distributable archive is:

```text
mac/WheelMonitorMac.app.zip
```

## Serial Protocol

The macOS version uses the same 14-byte serial protocol as the Windows version and the existing Arduino sketch can be used unchanged. The car's 24-byte status frames (`A5 5A ... 5A A5`) are read by `carlink/protocol.py`.

```text
[AA 55][steering][brake][accelerator][buttons][d-pad][55 AA]
```

Each payload value is a little-endian `uint16_t`.

## Controller Input Notes

- T98 controller input is read directly through IOKit. This avoids relying on the high-level GameController API, which may not list the wheel.
- On first launch, allow `WheelMonitorMac`, Terminal, iTerm, VS Code, or the relevant Python launcher under **System Settings > Privacy & Security > Input Monitoring**, then fully quit and reopen it.
- `pygame`/SDL remains available as a fallback for other game controllers.
- `SDL_JOYSTICK_HIDAPI` is disabled in the Qt app to avoid a crash observed when connecting the T98 wheel.
- A hidden pygame display is initialized so `pygame.event.pump()` keeps wheel, pedal, button, and D-pad values updating after startup.
- If steering, brake, accelerator, or D-pad values are mapped differently on another machine, adjust the constants near the top of `wheel_monitor_mac_qt.py`.
- Runtime logs are written to `~/Library/Logs/WheelMonitorMac.log`.

```python
STEERING_AXIS = 0
BRAKE_AXIS = 1
ACCELERATOR_AXIS = 2
HAT_INDEX = 0
```

## Window Credit

The app window footer displays:

```text
Copyright © 2026 Jinseong Lee, WCL, INU
```
