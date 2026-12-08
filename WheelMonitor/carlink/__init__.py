"""Platform-independent car link for WheelMonitor: protocol, serial thread,
car state, dashboard model, sound decisions and CSV logging.

The Tk (Windows) and Qt (macOS) programs import only this package for
everything that concerns the car; they keep wheel reading and drawing.
"""
