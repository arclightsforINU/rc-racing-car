import pytest

from carlink.lcd_text import lcd_name, romanise


@pytest.mark.parametrize("name, shown", [
    ("Jinseong", "JINSEONG"),
    ("김민지", "GIMMINJI"),
    ("이진성", "IJINSEON"),          # cut to the 8 characters a cue frame carries
    ("Hyun  Woo", "HYUN WOO"),
    ("Zoë", "ZO"),
    ("한", "HAN"),
    ("😀", ""),
])
def test_lcd_names_are_upper_case_ascii_of_at_most_eight_characters(name, shown):
    assert lcd_name(name) == shown


def test_romanisation_follows_the_revised_romanization_tables():
    assert romanise("서울 부산 광주") == "seoul busan gwangju"


def test_cue_lines_are_centred_like_the_car_centres_them():
    from carlink.lcd_text import lcd_lines
    from carlink.protocol import Cue
    assert lcd_lines(Cue.GREET, "MINJI") == ("     HELLO      ", "     MINJI      ")
    assert lcd_lines(Cue.LOCKED, "ADA") == ("   PIN LOCKED   ", "TRY AGAIN LATER ")
    assert lcd_lines(Cue.DENIED, "") == ("ACCESS DENIED".center(16), " " * 16)
