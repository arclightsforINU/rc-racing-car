import re
import pytest

from carlink import car_rules
from carlink.car_state import Gear

from helpers import needs_sketch, sketch_text

pytestmark = needs_sketch


def sketch_value(name):
    match = re.search(rf"\b{name}\s*=\s*([^;]+);", sketch_text("settings.h"))
    return eval(match.group(1), {})  # the values are integer expressions such as 8 * 60


def test_rules_match_the_car_sketch():
    assert car_rules.GEAR_SHARE_PCT == {Gear.R: sketch_value("GEAR_SHARE_R_PCT"), Gear.P: 0,
                                        Gear.FIRST: sketch_value("GEAR_SHARE_1_PCT"),
                                        Gear.SECOND: sketch_value("GEAR_SHARE_2_PCT"),
                                        Gear.THIRD: sketch_value("GEAR_SHARE_3_PCT")}
    for name in ("REAR_STOP_CM", "RUN_WARN_S", "RUN_STOP_S", "SHIFT_STOP_MS", "MAX_OUTPUT_STEP_PCT"):
        assert getattr(car_rules, name) == sketch_value(name), name




def test_limit_numbers_match_the_car_sketch():
    from carlink.car_state import Limit
    body = re.search(r"enum Limit : uint8_t \{(.*?)\};", sketch_text("car_types.h"), re.S).group(1)
    names = [re.sub(r"//.*", "", line).strip().rstrip(",") for line in body.splitlines()]
    assert [n for n in names if n] == ["LIMIT_" + limit.name for limit in Limit]


def test_cue_numbers_and_name_length_match_the_car_sketch():
    from carlink.protocol import CUE_NAME_BYTES, Cue
    source = sketch_text("car_types.h")
    body = re.search(r"enum Cue : uint8_t \{(.*?)\};", source, re.S).group(1)
    names = [n for n in (re.sub(r"//.*", "", line).strip().rstrip(",") for line in body.splitlines()) if n]
    assert names == ["CUE_NONE", *("CUE_" + cue.name for cue in Cue), "CUE_COUNT"]
    assert int(re.search(r"CUE_NAME_CHARS = (\d+);", source).group(1)) == CUE_NAME_BYTES


def test_lcd_messages_match_the_car_sketch():
    from carlink.lcd_text import CUE_MESSAGES
    from carlink.protocol import Cue
    body = re.search(r"CUE_MESSAGES\[CUE_COUNT\] = \{(.*?)\};", sketch_text("settings.h"), re.S).group(1)
    rows = re.findall(r'\{("[^"]*"|nullptr), ("[^"]*"|nullptr)\}', body)
    parsed = [tuple(None if part == "nullptr" else part.strip('"') for part in row) for row in rows]
    assert parsed[1:] == [CUE_MESSAGES[cue] for cue in Cue]




def test_the_sonar_of_each_gear_matches_the_car_sketch():
    row = re.search(r"SONAR_FOR_GEAR\[GEAR_COUNT\]\s*=\s*\{([^}]*)\}", sketch_text("car.cpp")).group(1)
    names = {"SONAR_REAR": "rear", "SONAR_FRONT": "front"}
    # The sketch lists the gears in the order of the Gear enum (R, P, 1, 2, 3); P and any other gear use none.
    by_gear = {gear: names.get(token.strip()) for gear, token in zip(Gear, row.split(","))}
    assert car_rules.SONAR_FOR_GEAR == {gear: sonar for gear, sonar in by_gear.items() if sonar}
