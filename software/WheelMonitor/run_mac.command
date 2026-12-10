#!/bin/bash
# Starts RC Cockpit from this folder with uv (https://docs.astral.sh/uv/). The face models are
# checked first and downloaded if missing; without them (offline) the app still starts, PIN only.
cd "$(dirname "$0")" || exit 1
RUN=(uv run --python 3.12 --with-requirements requirements.txt python)
"${RUN[@]}" tools/fetch_face_models.py
exec "${RUN[@]}" app/main.py
