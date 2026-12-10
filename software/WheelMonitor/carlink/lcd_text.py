"""Text for the car's 1602 LCD, whose character set is ASCII: a user's name as the car greets it,
and the two lines the car shows for a cue (CUE_MESSAGES in rc_car/settings.h).

Hangul is romanised syllable by syllable with the Revised Romanization of Korean tables (2000),
without the sound-change rules that need a dictionary; anything else non-ASCII is dropped.
"""
from __future__ import annotations

import re

from typing import Optional, Tuple

from .protocol import CUE_NAME_BYTES, Cue

LCD_COLUMNS = 16
# Line 2 None: the name the cue carried.
CUE_MESSAGES = {
    Cue.WELCOME: ("WELCOME", None),
    Cue.DENIED: ("ACCESS DENIED", None),
    Cue.LOCKED: ("PIN LOCKED", "TRY AGAIN LATER"),
    Cue.GOODBYE: ("GOODBYE", None),
    Cue.GREET: ("HELLO", None),
}

_HANGUL_FIRST, _HANGUL_LAST = 0xAC00, 0xD7A3
_INITIALS = ("g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj", "ch", "k", "t", "p", "h")
_MEDIALS = ("a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo", "u", "wo", "we", "wi",
            "yu", "eu", "ui", "i")
_FINALS = ("", "k", "k", "k", "n", "n", "n", "t", "l", "k", "m", "l", "l", "l", "p", "l", "m", "p", "p", "t", "t",
           "ng", "t", "t", "k", "t", "p", "t")
_KEPT = re.compile(r"[^A-Z0-9 .'-]")


def romanise(text: str) -> str:
    out = []
    for char in text:
        code = ord(char) - _HANGUL_FIRST
        if 0 <= code <= _HANGUL_LAST - _HANGUL_FIRST:
            initial, rest = divmod(code, 21 * 28)
            medial, final = divmod(rest, 28)
            out.append(_INITIALS[initial] + _MEDIALS[medial] + _FINALS[final])
        else:
            out.append(char)
    return "".join(out)


def lcd_name(name: str) -> str:
    """Upper-case printable ASCII, single spaces, at most CUE_NAME_BYTES characters."""
    text = _KEPT.sub("", romanise(name).upper())
    return " ".join(text.split())[:CUE_NAME_BYTES].rstrip()


def _centred(text: str) -> str:
    text = text[:LCD_COLUMNS]
    left = (LCD_COLUMNS - len(text)) // 2
    return (" " * left + text).ljust(LCD_COLUMNS)


def lcd_lines(cue: Cue, name: str) -> Tuple[str, str]:
    """The two 16-character rows the car shows for a cue, centred as the car centres them."""
    line1, line2 = CUE_MESSAGES[cue]
    return _centred(line1), _centred(name if line2 is None else line2)
