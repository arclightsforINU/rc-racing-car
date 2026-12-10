import base64
import json
import struct

import pytest

from carlink import users
from carlink.users import (FACE_BYTES, LOCKOUT_S, MAX_FACES, MAX_PIN_FAILURES, Role, UserStore, load)
from helpers import FakeClock


def template(seed=0.0):
    return struct.pack("<128f", *[seed + i for i in range(128)])


@pytest.fixture
def store(tmp_path):
    return UserStore(tmp_path / "users.json", wall=FakeClock(1000.0))


def test_the_default_path_is_next_to_the_settings():
    from carlink import settings
    assert users.default_path() == settings.default_path().parent / "users.json"


def test_add_returns_a_user_with_a_hashed_pin(store):
    user = store.add("  Ada  ", Role.ADMIN, 3, "4321")
    assert (user.name, user.role, user.color, user.faces, user.created) == ("Ada", Role.ADMIN, 3, (), 1000.0)
    assert len(user.id) == 12 and store.find(user.id) == user
    assert "4321" not in user.pin and user.pin == store.find(user.id).pin
    salt, digest = user.pin.split(":")
    assert (len(salt), len(digest)) == (32, 64)


def test_the_same_pin_hashes_differently_and_the_pin_text_never_reaches_the_file(store):
    a = store.add("A", Role.ADMIN, 0, "123456")
    b = store.add("B", Role.DRIVER, 0, "123456")
    assert a.pin != b.pin
    assert store.save() == ""
    text = store.path.read_text(encoding="utf-8")
    assert "123456" not in text and a.pin in text


@pytest.mark.parametrize("name", ["", "   ", "x" * 25, None, 5])
def test_bad_names_are_refused(store, name):
    with pytest.raises(ValueError):
        store.add(name, Role.ADMIN, 0, "1234")


@pytest.mark.parametrize("pin", ["", "123", "1234567", "12a4", "\u0661\u0662\u0663\u0664", " 1234", 1234, None])
def test_bad_pins_are_refused(store, pin):
    with pytest.raises(ValueError):
        store.add("A", Role.ADMIN, 0, pin)
    assert store.users == ()


@pytest.mark.parametrize("color", [-1, 8, 1.5, True, "1"])
def test_bad_colors_are_refused(store, color):
    with pytest.raises(ValueError):
        store.add("A", Role.ADMIN, color, "1234")


def test_bad_roles_are_refused_and_plain_role_text_is_accepted(store):
    with pytest.raises(ValueError):
        store.add("A", "owner", 0, "1234")
    assert store.add("A", "driver", 0, "1234").role is Role.DRIVER


def test_names_are_unique_ignoring_case(store):
    a = store.add("Ada", Role.ADMIN, 0, "1234")
    with pytest.raises(ValueError):
        store.add("ADA", Role.DRIVER, 0, "1234")
    store.add("Bo", Role.DRIVER, 0, "1234")
    with pytest.raises(ValueError):
        store.rename(a.id, " bo ")
    assert store.rename(a.id, "ADA").name == "ADA"   # the same account may change its own case


def test_unknown_ids_are_refused(store):
    for call in (lambda: store.remove("nope"), lambda: store.set_role("nope", Role.ADMIN),
                 lambda: store.set_pin("nope", "1234"), lambda: store.set_faces("nope", []),
                 lambda: store.rename("nope", "X"), lambda: store.verify_pin("nope", "1234", 0.0)):
        with pytest.raises(ValueError):
            call()


def test_the_last_admin_can_be_neither_removed_nor_demoted(store):
    admin = store.add("A", Role.ADMIN, 0, "1234")
    driver = store.add("D", Role.DRIVER, 0, "1234")
    with pytest.raises(PermissionError):
        store.remove(admin.id)
    with pytest.raises(PermissionError):
        store.set_role(admin.id, Role.DRIVER)
    assert store.set_role(admin.id, Role.ADMIN).role is Role.ADMIN
    store.set_role(driver.id, Role.ADMIN)
    assert store.set_role(admin.id, Role.DRIVER).role is Role.DRIVER
    with pytest.raises(PermissionError):
        store.remove(driver.id)
    store.remove(admin.id)
    assert [u.name for u in store.users] == ["D"]


def test_pin_check_and_change(store):
    user = store.add("A", Role.ADMIN, 0, "1234")
    assert store.verify_pin(user.id, "1234", 0.0) == users.PinResult(True, 0.0, MAX_PIN_FAILURES)
    assert store.verify_pin(user.id, "0000", 0.0) == users.PinResult(False, 0.0, MAX_PIN_FAILURES - 1)
    store.set_pin(user.id, "654321")
    assert not store.verify_pin(user.id, "1234", 0.0).ok
    assert store.verify_pin(user.id, "654321", 0.0).ok
    with pytest.raises(ValueError):
        store.set_pin(user.id, "12")
    with pytest.raises(ValueError):
        store.verify_pin(user.id, 1234, 0.0)


def test_lockout_after_five_wrong_pins_for_thirty_seconds(store):
    assert (MAX_PIN_FAILURES, LOCKOUT_S) == (5, 30.0)
    user = store.add("A", Role.ADMIN, 0, "1234")
    other = store.add("B", Role.DRIVER, 0, "1234")
    for left in (4, 3, 2, 1):
        assert store.verify_pin(user.id, "0000", 10.0) == users.PinResult(False, 0.0, left)
    assert store.verify_pin(user.id, "0000", 10.0) == users.PinResult(False, 30.0, 0)
    assert store.verify_pin(user.id, "1234", 25.0) == users.PinResult(False, 15.0, 0)   # right PIN refused too
    assert store.verify_pin(user.id, "0000", 39.9).locked_for_s == pytest.approx(0.1)
    assert store.verify_pin(other.id, "1234", 25.0).ok                                   # per user
    after = store.verify_pin(user.id, "0000", 40.0)                                      # expired: counting restarts
    assert after == users.PinResult(False, 0.0, 4)
    assert store.verify_pin(user.id, "1234", 40.0).ok


def test_a_right_pin_resets_the_count(store):
    user = store.add("A", Role.ADMIN, 0, "1234")
    for _ in range(4):
        store.verify_pin(user.id, "0000", 0.0)
    assert store.verify_pin(user.id, "1234", 0.0).ok
    assert store.verify_pin(user.id, "0000", 0.0).attempts_left == 4


def test_the_lockout_is_not_saved(store, tmp_path):
    user = store.add("A", Role.ADMIN, 0, "1234")
    for _ in range(5):
        store.verify_pin(user.id, "0000", 0.0)
    assert store.save() == ""
    reloaded, problems = load(store.path)
    assert problems == [] and reloaded.verify_pin(user.id, "1234", 0.0).ok


def test_faces_are_validated_and_round_trip(store):
    user = store.add("A", Role.ADMIN, 0, "1234")
    faces = [template(0), template(1.5)]
    assert store.set_faces(user.id, faces).faces == tuple(faces)
    for bad in ([b"short"], [template(), "text"], [template()] * (MAX_FACES + 1), [template() + b"x"]):
        with pytest.raises(ValueError):
            store.set_faces(user.id, bad)
    assert store.find(user.id).faces == tuple(faces)
    assert len(store.set_faces(user.id, [template()] * MAX_FACES).faces) == MAX_FACES
    assert store.set_faces(user.id, []).faces == ()


def test_the_store_round_trips_through_the_file(store):
    admin = store.add("Ada", Role.ADMIN, 2, "1234")
    store.add("Bo", Role.DRIVER, 7, "999999")
    store.set_faces(admin.id, [template(3.0)])
    assert store.save() == ""
    document = json.loads(store.path.read_text(encoding="utf-8"))
    assert document["version"] == 1
    assert document["users"][0]["faces"] == [base64.b64encode(template(3.0)).decode()]
    assert document["users"][0]["role"] == "admin"
    reloaded, problems = load(store.path)
    assert problems == [] and reloaded.users == store.users
    assert reloaded.verify_pin(admin.id, "1234", 0.0).ok
    assert len(reloaded.users[0].faces[0]) == FACE_BYTES


def test_a_missing_file_is_an_empty_store_that_saves(tmp_path):
    path = tmp_path / "deep" / "users.json"
    loaded, problems = load(path)
    assert (loaded.users, problems) == ((), [])
    loaded.add("A", Role.ADMIN, 0, "1234")
    assert loaded.save() == "" and path.exists() and not path.with_suffix(".tmp").exists()


def test_save_reports_an_unwritable_place(store, tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    broken = UserStore(blocker / "users.json")
    broken.add("A", Role.ADMIN, 0, "1234")
    assert broken.save() != ""


def valid_entry(store):
    store.add("Ada", Role.ADMIN, 0, "1234")
    store.save()
    return json.loads(store.path.read_text(encoding="utf-8"))


def corrupt_cases(document):
    entry = document["users"][0]
    yield "not json {"
    yield "[]"
    yield json.dumps({"version": 2, "users": []})
    yield json.dumps({"version": 1})
    yield json.dumps({"version": 1, "users": [5]})
    yield json.dumps({"version": 1, "users": [{**entry, "role": "owner"}]})
    yield json.dumps({"version": 1, "users": [{**entry, "pin": "1234"}]})
    yield json.dumps({"version": 1, "users": [{**entry, "faces": ["!!!"]}]})
    yield json.dumps({"version": 1, "users": [{**entry, "faces": [base64.b64encode(b"x").decode()]}]})
    yield json.dumps({"version": 1, "users": [{k: v for k, v in entry.items() if k != "name"}]})
    yield json.dumps({"version": 1, "users": [entry, entry]})
    yield json.dumps({"version": 1, "users": [{**entry, "role": "driver"}]})   # users but no admin


def test_a_corrupt_file_is_reported_kept_and_never_overwritten(store):
    document = valid_entry(store)
    for text in corrupt_cases(document):
        store.path.write_text(text, encoding="utf-8")
        loaded, problems = load(store.path)
        assert loaded.users == () and len(problems) == 1 and problems[0].startswith("users.json")
        loaded.add("New", Role.ADMIN, 0, "1234")           # works for this session ...
        assert "users.json" in loaded.save()               # ... but is not written
        assert store.path.read_text(encoding="utf-8") == text


def test_an_unreadable_file_is_reported(tmp_path):
    path = tmp_path / "users.json"
    path.mkdir()
    loaded, problems = load(path)
    assert loaded.users == () and len(problems) == 1 and loaded.save() != ""
