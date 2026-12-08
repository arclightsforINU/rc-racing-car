# PyInstaller build of both editions: uv run --python 3.12 --with-requirements requirements.txt --with pyinstaller pyinstaller RCCockpit.spec
# Produces dist/RCCockpit/ (the program) and dist/RCCockpitDemo/ (the demo build: a simulated car and the
# keyboard as the wheel; build the car first with python tools/build_car_sim.py). One folder each: start
# RCCockpit.exe / RCCockpitDemo.exe, or the .app. Data files keep their source paths so code that finds
# them from __file__ works unchanged.
import sys

sys.path.insert(0, "app")
sys.path.insert(0, "tools")
from build_car_sim import EXECUTABLE  # noqa: E402
from strings import MODULES  # noqa: E402

DATAS = [
    ("app/qml", "app/qml"),
    ("app/fonts", "app/fonts"),
    ("carlink/sounds", "carlink/sounds"),
    ("carlink/circuit_data", "carlink/circuit_data"),
    ("faceid/models", "faceid/models"),
]

# script, name, macOS bundle id, extra binaries
EDITIONS = (
    ("app/main.py", "RCCockpit", "kr.ac.inu.wcl.rccockpit", []),
    ("app/demo.py", "RCCockpitDemo", "kr.ac.inu.wcl.rccockpit.demo", [(f"carlink/car_sim/{EXECUTABLE}", "carlink/car_sim")]),
)

for script, name, bundle_id, binaries in EDITIONS:
    a = Analysis(
        [script],
        pathex=[".", "app"],
        binaries=binaries,
        datas=DATAS,
        hiddenimports=["strings." + module for module in MODULES] + ["wheel.windows", "wheel.macos", "serial.tools.list_ports"],
        excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.Qt3DCore"],
    )
    pyz = PYZ(a.pure)
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=name, console=False)
    coll = COLLECT(exe, a.binaries, a.datas, name=name)
    if sys.platform == "darwin":
        BUNDLE(coll, name=f"{name}.app", bundle_identifier=bundle_id,
               info_plist={"NSCameraUsageDescription": "Face sign-in uses the camera; no image is stored.",
                           "NSHighResolutionCapable": True})
