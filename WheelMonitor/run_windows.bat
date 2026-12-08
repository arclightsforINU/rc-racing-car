@echo off
rem Starts RC Cockpit from this folder with uv (https://docs.astral.sh/uv/). The face models are
rem checked first and downloaded if missing; without them (offline) the app still starts, PIN only.
cd /d "%~dp0"
uv run --python 3.12 --with-requirements requirements.txt python tools\fetch_face_models.py
uv run --python 3.12 --with-requirements requirements.txt python app\main.py
