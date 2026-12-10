"""The model files faceid needs, pinned to one opencv_zoo commit and one SHA-256 each.

tools/fetch_face_models.py downloads them into MODELS_DIR; FaceEngine only reads them.
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple, Tuple

MODELS_DIR = Path(__file__).resolve().parent / "models"

ZOO_COMMIT = "48b10fa505aeb51fbd127fc60a5c660040e823b7"
_ZOO_URL = "https://github.com/opencv/opencv_zoo/raw/" + ZOO_COMMIT + "/models/"


class ModelFile(NamedTuple):
    name: str
    url: str
    sha256: str


# YuNet 2023mar is the fixed-shape export that FaceDetectorYN loads on OpenCV 4.x and 5.x.
DETECTOR = ModelFile(
    "face_detection_yunet_2023mar.onnx",
    _ZOO_URL + "face_detection_yunet/face_detection_yunet_2023mar.onnx",
    "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4")
RECOGNISER = ModelFile(
    "face_recognition_sface_2021dec.onnx",
    _ZOO_URL + "face_recognition_sface/face_recognition_sface_2021dec.onnx",
    "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79")
LICENSE_YUNET = ModelFile(
    "LICENSE-yunet.txt",
    _ZOO_URL + "face_detection_yunet/LICENSE",
    "c83b8120c50ccbd4c4f96edf53141bdd566ebb8f8e9227e415326aa1b1aba958")
LICENSE_SFACE = ModelFile(
    "LICENSE-sface.txt",
    _ZOO_URL + "face_recognition_sface/LICENSE",
    "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30")

FETCHED_FILES: Tuple[ModelFile, ...] = (DETECTOR, RECOGNISER, LICENSE_YUNET, LICENSE_SFACE)
