@echo off
rem Starts the RC Cockpit demo build from this folder with uv: the simulated car (built here first,
rem which needs g++ from MinGW-w64) and the keyboard as the wheel. F1 shows the keys.
cd /d "%~dp0"
uv run --python 3.12 --with-requirements requirements.txt python tools\build_car_sim.py || exit /b 1
uv run --python 3.12 --with-requirements requirements.txt python tools\fetch_face_models.py
uv run --python 3.12 --with-requirements requirements.txt python app\demo.py
