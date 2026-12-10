import numpy as np

from faceid import flows
from faceid.flows import (DUPLICATE, ENROLL_POSES, ENROLLED, ENROLLING, FAILED, MATCHED,
                          MATCHING, Enrollment, Recognition)
from faceid.matching import normalised, template_from_bytes
from faceid.observation import TOO_DARK, TOO_FAR, Observation, Pose

FRAME = np.zeros((4, 4, 3), dtype=np.uint8)
STEP_S = 1 / 15
BOX = (0.35, 0.25, 0.3, 0.5)
LANDMARKS = ((0.42, 0.4), (0.58, 0.4), (0.5, 0.5), (0.44, 0.6), (0.56, 0.6))
# Where a person looking straight at the screen reads on the estimator's scale: the camera sits above,
# below or beside the screen, and the estimator's face proportions are averages. Measured on a laptop
# camera: about +7 degrees yaw and +10 to +13 degrees pitch.
STRAIGHT_YAW, STRAIGHT_PITCH = 7.0, 12.0


def person(seed):
    return normalised(np.random.default_rng(seed).normal(size=128).astype(np.float32))


def sample_of(template, seed=0, noise=0.03):
    jitter = np.random.default_rng(seed).normal(size=128).astype(np.float32)
    return normalised(template + noise * jitter)


ANN, BOB, EVE = person(1), person(2), person(3)


def seen(template, yaw=0.0, pitch=0.0, box=BOX, issue=""):
    return Observation(box=box, landmarks=LANDMARKS, pose=Pose(yaw, pitch), issue=issue,
                       template=None if issue else template)


class FakeEngine:
    def __init__(self):
        self.next = None

    def analyse(self, frame_bgr):
        return self.next


class Runner:
    """Feeds one scripted observation per frame on a fake clock."""

    def __init__(self, make_flow):
        self.engine = FakeEngine()
        self.now = 1000.0
        self.flow = make_flow(self.engine, self.now)
        self.seed = 0

    def feed(self, obs, frames=1):
        view = None
        for _ in range(frames):
            self.engine.next = obs
            self.now += STEP_S
            view = self.flow.feed(FRAME, self.now)
        return view

    def idle(self, seconds, obs=None):
        return self.feed(obs, frames=round(seconds / STEP_S))

    def sample(self, template):
        self.seed += 1
        return sample_of(template, self.seed)


def enrol(existing=None):
    return Runner(lambda engine, now: Enrollment(engine, existing or {}, now))


def recognise(enrolled):
    return Runner(lambda engine, now: Recognition(engine, enrolled, now))


TURN = flows.ENROLL_TURN_DEG + 8     # a clear turn: what a person does when asked


def complete_pose(runner, who, target):
    view = None
    for _ in range(flows.ENROLL_HOLD_FRAMES):
        view = runner.feed(seen(runner.sample(who), TURN * target.yaw))
    return view


def test_enrollment_takes_three_poses_and_returns_three_512_byte_templates():
    runner = enrol()
    names = []
    for target in ENROLL_POSES:
        assert runner.flow.view.current_pose == target.name
        view = complete_pose(runner, ANN, target)
        names.append(target.name)
        assert list(view.poses_done) == names
    assert view.stage == ENROLLED
    assert view.progress == 1.0
    assert view.prompt == "face.enroll.done"
    assert [p.name for p in ENROLL_POSES] == ["front", "left", "right"]
    assert len(view.templates) == 3 and all(len(t) == 512 for t in view.templates)
    assert all(float(template_from_bytes(t) @ ANN) > 0.95 for t in view.templates)
    assert view.current_pose == ""


def test_enrollment_prompts_the_next_pose_and_progress_rises():
    runner = enrol()
    assert runner.flow.view.prompt == "face.enroll.look_straight"
    first = complete_pose(runner, ANN, ENROLL_POSES[0])
    assert first.prompt == "face.enroll.turn_left"
    assert 0.0 < first.progress < 1.0
    held = runner.feed(seen(ANN, 25.0, 0.0))
    assert held.prompt == "face.hold_still"
    assert held.progress > first.progress


def test_enrollment_wrong_pose_keeps_prompting_and_never_captures():
    runner = enrol()
    for _ in range(40):
        view = runner.feed(seen(ANN, yaw=flows.MAX_MATCH_YAW_DEG + 5))
    assert view.stage == ENROLLING and view.poses_done == ()
    assert view.prompt == "face.enroll.look_straight"


def test_enrollment_hold_restarts_when_the_pose_slips():
    runner = enrol()
    for _ in range(40):
        runner.feed(seen(ANN, 0.0, 0.0), frames=flows.ENROLL_HOLD_FRAMES - 1)
        runner.feed(seen(ANN, flows.MAX_MATCH_YAW_DEG + 5, 0.0))
    assert runner.flow.view.poses_done == ()


def test_enrollment_measures_every_pose_from_where_the_person_looks_straight():
    runner = enrol()
    view = None
    for target in ENROLL_POSES:
        for _ in range(flows.ENROLL_HOLD_FRAMES):
            view = runner.feed(seen(runner.sample(ANN), STRAIGHT_YAW + TURN * target.yaw, STRAIGHT_PITCH))
    assert view.stage == ENROLLED


def test_the_step_follows_the_poses_not_each_frames_prompt():
    runner = enrol()
    assert runner.flow.view.step == "face.enroll.look_straight"
    first = complete_pose(runner, ANN, ENROLL_POSES[0])
    assert first.step == "face.enroll.turn_left"
    views = [runner.feed(frame) for frame in (seen(None, issue=TOO_DARK), None, seen(ANN, 25.0), seen(ANN, 2.0))]
    assert [v.prompt for v in views] == ["face.too_dark", "face.no_face", "face.hold_still", "face.enroll.turn_left"]
    assert {v.step for v in views} == {"face.enroll.turn_left"}
    for target in ENROLL_POSES[1:]:
        view = complete_pose(runner, ANN, target)
    assert view.stage == ENROLLED and view.step == "face.enroll.done"


def test_a_turn_tilted_far_up_or_down_does_not_count():
    runner = enrol()
    complete_pose(runner, ANN, ENROLL_POSES[0])
    view = runner.feed(seen(runner.sample(ANN), TURN, flows.ENROLL_CROSS_DEG + 3), frames=20)
    assert view.poses_done == ("front",)
    view = complete_pose(runner, ANN, ENROLL_POSES[1])
    assert view.poses_done == ("front", "left")


def test_enrollment_does_not_count_a_turn_that_is_small_from_where_the_person_looks_straight():
    runner = enrol()
    runner.feed(seen(runner.sample(ANN), STRAIGHT_YAW), frames=flows.ENROLL_HOLD_FRAMES)
    left = ENROLL_POSES[1]
    view = runner.feed(seen(runner.sample(ANN), STRAIGHT_YAW + flows.ENROLL_TURN_DEG - 2), frames=20)
    assert view.poses_done == ("front",) and view.prompt == left.prompt


def test_enrollment_reports_face_box_and_landmarks_in_frame_fractions():
    runner = enrol()
    view = runner.feed(seen(ANN))
    assert view.box == BOX and view.landmarks == LANDMARKS
    assert all(0.0 <= v <= 1.0 for v in view.box + tuple(c for p in view.landmarks for c in p))


def test_enrollment_without_a_face():
    view = enrol().feed(None)
    assert view.prompt == "face.no_face" and view.box is None and view.landmarks == ()


def test_enrollment_too_dark_blocks_capture_and_resets_the_hold():
    runner = enrol()
    runner.feed(seen(ANN), frames=flows.ENROLL_HOLD_FRAMES - 1)
    dark = runner.feed(seen(None, issue=TOO_DARK))
    assert dark.prompt == "face.too_dark" and dark.box == BOX
    runner.feed(seen(ANN), frames=flows.ENROLL_HOLD_FRAMES - 1)
    assert runner.flow.view.poses_done == ()
    assert runner.feed(seen(None, issue=TOO_FAR)).prompt == "face.too_far"


def test_enrollment_times_out():
    runner = enrol()
    view = runner.idle(flows.ENROLL_TIMEOUT_S + 1)
    assert view.stage == FAILED and view.prompt == "face.failed.timeout"
    assert runner.flow.finished
    assert runner.feed(seen(ANN)) is view


def test_enrollment_rejects_a_face_that_is_already_enrolled():
    runner = enrol({"bob": [sample_of(BOB, 99)], "ann": [sample_of(ANN, 98)]})
    view = complete_pose(runner, ANN, ENROLL_POSES[0])
    assert view.stage == DUPLICATE
    assert view.duplicate_of == "ann"
    assert view.prompt == "face.enroll.duplicate"
    assert view.templates == () and runner.flow.finished


def test_enrollment_accepts_a_new_face_next_to_other_users():
    runner = enrol({"bob": [sample_of(BOB, 99)]})
    for target in ENROLL_POSES:
        view = complete_pose(runner, ANN, target)
    assert view.stage == ENROLLED


def test_enrollment_catches_a_duplicate_found_only_in_a_later_pose():
    runner = enrol({"bob": [sample_of(BOB, 99)]})
    complete_pose(runner, ANN, ENROLL_POSES[0])
    view = complete_pose(runner, BOB, ENROLL_POSES[1])
    assert view.stage == DUPLICATE and view.duplicate_of == "bob"


ENROLLED_USERS = {"ann": [sample_of(ANN, 10)], "bob": [sample_of(BOB, 11)]}


def lock_in(runner, who=ANN, straight_yaw=0.0):
    view = None
    for _ in range(flows.RECOGNITION_VOTES):
        view = runner.feed(seen(runner.sample(who), yaw=straight_yaw))
    return view


def test_recognition_signs_in_as_soon_as_the_votes_agree():
    runner = recognise(ENROLLED_USERS)
    view = lock_in(runner)
    assert view.stage == MATCHED and view.user_id == "ann" and view.progress == 1.0
    assert view.prompt == "face.matched"
    assert runner.flow.finished
    assert runner.feed(None) is view


def test_recognition_does_not_sign_in_before_enough_frames_agree():
    runner = recognise(ENROLLED_USERS)
    for _ in range(flows.RECOGNITION_VOTES - 1):
        view = runner.feed(seen(runner.sample(ANN)))
    assert view.stage == MATCHING and view.candidate == "ann"


def test_recognition_progress_never_goes_backwards_on_the_way_to_matched():
    runner = recognise(ENROLLED_USERS)
    seen_progress = [runner.flow.view.progress]
    for _ in range(flows.RECOGNITION_VOTES):
        seen_progress.append(runner.feed(seen(runner.sample(ANN))).progress)
    assert seen_progress == sorted(seen_progress) and seen_progress[-1] == 1.0


def test_recognition_view_carries_geometry_candidate_and_score():
    runner = recognise(ENROLLED_USERS)
    view = runner.feed(seen(runner.sample(ANN)))
    assert view.stage == MATCHING and view.candidate == "ann"
    assert view.score > 0.9 and view.box == BOX and view.landmarks == LANDMARKS


def test_recognition_needs_n_of_the_last_m_frames_to_agree():
    runner = recognise(ENROLLED_USERS)
    votes_needed = flows.RECOGNITION_VOTES
    pattern = ([ANN] * (votes_needed - 1) + [BOB] * (flows.RECOGNITION_WINDOW - votes_needed + 1)) * 2
    for who in pattern:
        view = runner.feed(seen(runner.sample(who)))
    assert view.stage == MATCHING


def test_recognition_one_stray_frame_does_not_block_the_vote():
    runner = recognise(ENROLLED_USERS)
    runner.feed(seen(runner.sample(EVE)))
    for _ in range(flows.RECOGNITION_VOTES - 1):
        view = runner.feed(seen(runner.sample(ANN)))
    assert view.stage == MATCHING
    assert runner.feed(seen(runner.sample(ANN))).stage == MATCHED


def test_recognition_ignores_turned_faces_while_matching():
    runner = recognise(ENROLLED_USERS)
    view = runner.feed(seen(runner.sample(ANN), yaw=flows.MAX_MATCH_YAW_DEG + 5), frames=20)
    assert view.stage == MATCHING and view.prompt == "face.look_straight" and view.candidate == ""
    view = runner.feed(seen(runner.sample(ANN), pitch=flows.MAX_MATCH_PITCH_DEG + 5), frames=20)
    assert view.prompt == "face.look_straight"


def test_recognition_too_dark_and_no_face_prompts():
    runner = recognise(ENROLLED_USERS)
    assert runner.feed(seen(None, issue=TOO_DARK)).prompt == "face.too_dark"
    assert runner.feed(None).prompt == "face.no_face"
    assert runner.feed(None).box is None


def test_recognition_unknown_face_times_out_without_a_candidate():
    runner = recognise(ENROLLED_USERS)
    for _ in range(round(flows.RECOGNITION_TIMEOUT_S / STEP_S) + 5):
        view = runner.feed(seen(runner.sample(EVE)))
    assert view.stage == FAILED and view.prompt == "face.failed.timeout" and view.user_id == ""


def test_recognition_without_a_face_times_out():
    runner = recognise(ENROLLED_USERS)
    view = runner.idle(flows.RECOGNITION_TIMEOUT_S + 1)
    assert view.stage == FAILED and view.prompt == "face.failed.timeout"


def test_recognition_two_alike_users_never_accept_an_ambiguous_face():
    twin = normalised(ANN + 0.02 * BOB)
    runner = recognise({"ann": [ANN], "twin": [twin]})
    for _ in range(40):
        view = runner.feed(seen(ANN))
    assert view.stage == MATCHING and view.candidate == ""


