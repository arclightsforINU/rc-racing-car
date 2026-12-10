import math

import numpy as np
import pytest

from faceid.matching import (MATCH_THRESHOLD, MIN_MARGIN, TEMPLATE_BYTES, match, normalised,
                             template_from_bytes, template_to_bytes)
from faceid.pose import estimate_pose

# Generic face in millimetres, x right in the image, y down, z towards the camera, origin at the
# nose tip: right eye, left eye, nose, right mouth corner, left mouth corner.
FACE_MM = np.array([[-31.5, -39.6, -30.0], [31.5, -39.6, -30.0], [0.0, 0.0, 0.0],
                    [-25.0, 26.4, -25.0], [25.0, 26.4, -25.0]])


def project(yaw=0.0, pitch=0.0, roll=0.0, face=FACE_MM, scale=3.0, centre=(640.0, 360.0)):
    yaw, pitch, roll = (math.radians(a) for a in (yaw, pitch, roll))
    x = face[:, 0] * math.cos(yaw) + face[:, 2] * math.sin(yaw)
    z = -face[:, 0] * math.sin(yaw) + face[:, 2] * math.cos(yaw)
    y = face[:, 1] * math.cos(pitch) - z * math.sin(pitch)
    xr = x * math.cos(roll) - y * math.sin(roll)
    yr = x * math.sin(roll) + y * math.cos(roll)
    return [(centre[0] + scale * a, centre[1] + scale * b) for a, b in zip(xr, yr)]


def test_frontal_face_reads_zero():
    pose = estimate_pose(project())
    assert pose.yaw == pytest.approx(0.0, abs=0.5)
    assert pose.pitch == pytest.approx(0.0, abs=0.5)


@pytest.mark.parametrize("yaw", [-35, -25, -10, 10, 25, 35])
def test_yaw_has_the_sign_of_a_turn_to_the_persons_left(yaw):
    assert estimate_pose(project(yaw=yaw)).yaw == pytest.approx(yaw, abs=2.0)


@pytest.mark.parametrize("pitch", [-25, -15, 15, 25])
def test_pitch_is_positive_when_looking_up(pitch):
    assert estimate_pose(project(pitch=pitch)).pitch == pytest.approx(pitch, abs=3.0)


def test_head_roll_does_not_change_yaw_or_pitch():
    tilted = estimate_pose(project(yaw=20, pitch=10, roll=25))
    upright = estimate_pose(project(yaw=20, pitch=10))
    assert tilted.yaw == pytest.approx(upright.yaw, abs=0.5)
    assert tilted.pitch == pytest.approx(upright.pitch, abs=0.5)


def test_scale_and_position_do_not_matter():
    near = estimate_pose(project(yaw=20, scale=4.0, centre=(300.0, 200.0)))
    far = estimate_pose(project(yaw=20, scale=1.5, centre=(900.0, 500.0)))
    assert near.yaw == pytest.approx(far.yaw, abs=1e-6)


def test_a_flat_photo_does_not_read_as_a_turn():
    flat = FACE_MM * np.array([1.0, 1.0, 0.0])
    for angle in (-35, 35):
        assert abs(estimate_pose(project(yaw=angle, face=flat)).yaw) < 1.0


def test_a_nose_6_mm_longer_than_assumed_reads_within_6_degrees():
    longer_nose = FACE_MM.copy()
    longer_nose[2, 2] = 6.0
    assert abs(estimate_pose(project(yaw=25, face=longer_nose)).yaw - 25) < 6.0


def test_degenerate_landmarks_read_zero():
    pose = estimate_pose([(5.0, 5.0)] * 5)
    assert (pose.yaw, pose.pitch) == (0.0, 0.0)


def unit(*values):
    return normalised(np.array(values, dtype=np.float32))


def with_cosine(base, other_axis, cosine):
    return normalised(base * cosine + other_axis * math.sqrt(1 - cosine ** 2))


A = unit(1, 0, 0)
B = unit(0, 1, 0)
C = unit(0, 0, 1)


def test_no_enrolled_user_never_matches():
    result = match(A, {})
    assert (result.user_id, result.accepted) == (None, False)
    assert match(A, {"x": []}).user_id is None


def test_single_user_is_accepted_above_the_threshold_only():
    assert match(with_cosine(A, B, MATCH_THRESHOLD + 0.02), {"ann": [A]}).accepted
    result = match(with_cosine(A, B, MATCH_THRESHOLD - 0.02), {"ann": [A]})
    assert not result.accepted and result.user_id == "ann"


def test_single_user_ignores_the_margin_rule():
    result = match(A, {"ann": [A]})
    assert result.accepted and result.margin == pytest.approx(1.0)


def test_best_template_of_a_user_counts():
    result = match(A, {"ann": [B, C, A]})
    assert result.score == pytest.approx(1.0)


def test_margin_is_best_minus_second_best_user():
    probe = with_cosine(A, B, 0.8)
    result = match(probe, {"ann": [A], "bob": [B]})
    assert result.user_id == "ann"
    assert result.margin == pytest.approx(float(probe @ A) - float(probe @ B))
    assert result.accepted


def test_ambiguous_probe_between_two_users_is_rejected():
    probe = normalised(A + B)
    result = match(probe, {"ann": [A], "bob": [with_cosine(B, A, 0.05)]})
    assert result.score >= MATCH_THRESHOLD
    assert result.margin < MIN_MARGIN
    assert not result.accepted


def test_margin_just_above_minimum_is_accepted():
    near = with_cosine(A, B, 0.9)
    other = with_cosine(A, C, 0.9 - MIN_MARGIN - 0.05)
    assert match(A, {"ann": [near], "bob": [other]}).accepted


def test_template_bytes_round_trip_as_512_little_endian_float32():
    data = template_to_bytes(unit(*range(1, 129)))
    assert len(data) == TEMPLATE_BYTES == 512
    assert np.array_equal(template_from_bytes(data), unit(*range(1, 129)))
    assert data[:4] == np.float32(unit(*range(1, 129))[0]).astype("<f4").tobytes()


def test_template_from_bytes_rejects_bad_input():
    with pytest.raises(ValueError):
        template_from_bytes(b"\x00" * 511)
    with pytest.raises(ValueError):
        template_from_bytes(np.full(128, np.nan, dtype="<f4").tobytes())
