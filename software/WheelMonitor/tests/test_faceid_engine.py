import numpy as np
import pytest

from faceid import engine
from faceid.modelfiles import DETECTOR, MODELS_DIR, RECOGNISER
from faceid.observation import BLURRY, TOO_ANGLED, TOO_BRIGHT, TOO_DARK, TOO_FAR, Pose

cv2 = pytest.importorskip("cv2")

WIDTH, HEIGHT = 640, 480
FRONTAL = Pose(0.0, 0.0)


def textured_frame(mean):
    noise = np.random.default_rng(0).normal(0.0, 30.0, (HEIGHT, WIDTH))
    grey = np.clip(mean + noise, 0, 255).astype(np.uint8)
    return cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR)


def face_box(width_fraction):
    w = WIDTH * width_fraction
    return np.array([100.0, 100.0, w, w * 1.2])


def test_a_textured_mid_grey_face_is_usable():
    assert engine.quality_issue(textured_frame(130), face_box(0.3), FRONTAL) == ""


def test_face_narrower_than_the_minimum_is_too_far():
    assert engine.quality_issue(textured_frame(130), face_box(engine.MIN_FACE_WIDTH - 0.02), FRONTAL) == TOO_FAR
    assert engine.quality_issue(textured_frame(130), face_box(engine.MIN_FACE_WIDTH + 0.02), FRONTAL) == ""


def test_dark_and_bright_faces_are_rejected():
    assert engine.quality_issue(textured_frame(20), face_box(0.3), FRONTAL) == TOO_DARK
    assert engine.quality_issue(textured_frame(250), face_box(0.3), FRONTAL) == TOO_BRIGHT


def test_a_blurred_face_is_rejected_and_the_sharp_one_is_not():
    sharp = textured_frame(130)
    blurred = cv2.GaussianBlur(sharp, (0, 0), 6)
    assert engine.quality_issue(sharp, face_box(0.3), FRONTAL) == ""
    assert engine.quality_issue(blurred, face_box(0.3), FRONTAL) == BLURRY


def test_an_extreme_pose_is_rejected():
    frame = textured_frame(130)
    assert engine.quality_issue(frame, face_box(0.3), Pose(engine.MAX_ABS_YAW_DEG + 1, 0.0)) == TOO_ANGLED
    assert engine.quality_issue(frame, face_box(0.3), Pose(0.0, -engine.MAX_ABS_PITCH_DEG - 1)) == TOO_ANGLED


def test_a_box_outside_the_frame_is_too_far_not_a_crash():
    assert engine.quality_issue(textured_frame(130), np.array([-500.0, -500.0, 10.0, 10.0]), FRONTAL) == TOO_FAR


def test_available_names_what_is_missing(tmp_path):
    ok, reason = engine.available(tmp_path)
    assert not ok
    assert DETECTOR.name in reason and RECOGNISER.name in reason and "fetch_face_models" in reason


needs_models = pytest.mark.skipif(not engine.available(MODELS_DIR)[0], reason="run tools/fetch_face_models.py")


@needs_models
def test_real_models_load_and_find_no_face_in_a_blank_image():
    face_engine = engine.FaceEngine(MODELS_DIR)
    assert face_engine.available() == (True, "")
    assert face_engine.analyse(np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)) is None
    assert face_engine.analyse(np.full((720, 1280, 3), 128, dtype=np.uint8)) is None
