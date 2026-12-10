#!/bin/bash
# Starts the RC Cockpit demo build from this folder with uv: the simulated car (built here first,
# which needs the Xcode command line tools) and the keyboard as the wheel. F1 shows the keys.
cd "$(dirname "$0")" || exit 1
RUN=(uv run --python 3.12 --with-requirements requirements.txt python)
"${RUN[@]}" tools/build_car_sim.py || exit 1
"${RUN[@]}" tools/fetch_face_models.py
exec "${RUN[@]}" app/demo.py
