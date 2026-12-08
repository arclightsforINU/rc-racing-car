"""User accounts for the laptop program: roles, PIN checks, face templates and the JSON store.

Roles follow the Android Automotive multi-user model (admin / non-admin / guest), with a PIN
to drive as in Tesla's PIN to Drive. A guest is not a stored user: it is a session with no
user. This module only holds accounts and their rules; who may do what with them is decided
by the cockpit.

The store reads one JSON file. A file that cannot be read whole is never overwritten: the
store starts empty and every save returns an error until the file is fixed or removed, so
an unreadable file can not silently wipe the admin.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from dataclasses import asdict, dataclass, replace
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from . import settings as settings_store

FILE_VERSION = 1

NAME_MAX = 24
COLORS = 8
PIN_PATTERN = re.compile(r"[0-9]{4,6}")
FACE_BYTES = 128 * 4          # 128 little-endian float32 values
MAX_FACES = 10

SCRYPT_N = 2 ** 14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SALT_BYTES = 16

MAX_PIN_FAILURES = 5
LOCKOUT_S = 30.0


class Role(str, Enum):
    ADMIN = "admin"
    DRIVER = "driver"


@dataclass(frozen=True)
class User:
    id: str
    name: str
    role: Role
    color: int                  # avatar colour index, 0 to COLORS - 1
    pin: str                    # "<salt hex>:<scrypt hex>"; never the PIN itself
    faces: Tuple[bytes, ...]    # face templates, FACE_BYTES each; may be empty
    created: float             # wall seconds


@dataclass(frozen=True)
class PinResult:
    ok: bool
    locked_for_s: float         # > 0 while the PIN entry of this user is locked
    attempts_left: int          # wrong PINs left before the lock


# ---------- field rules ----------

def default_path() -> Path:
    return settings_store.default_path().parent / "users.json"


def _name(value: Any) -> str:
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= NAME_MAX:
        raise ValueError(f"name must be 1 to {NAME_MAX} characters")
    return value.strip()


def _role(value: Any) -> Role:
    try:
        return Role(value)
    except ValueError:
        raise ValueError("unknown role") from None


def _color(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < COLORS:
        raise ValueError(f"color must be 0 to {COLORS - 1}")
    return value


def _pin(value: Any) -> str:
    if not isinstance(value, str) or not PIN_PATTERN.fullmatch(value):
        raise ValueError("PIN must be 4 to 6 digits")
    return value


def _faces(values: Iterable[Any]) -> Tuple[bytes, ...]:
    faces = tuple(values)
    if len(faces) > MAX_FACES:
        raise ValueError(f"at most {MAX_FACES} face templates")
    if not all(isinstance(f, (bytes, bytearray)) and len(f) == FACE_BYTES for f in faces):
        raise ValueError(f"a face template is {FACE_BYTES} bytes")
    return tuple(bytes(f) for f in faces)


# ---------- PIN hashing ----------

def _derive(pin: str, salt: bytes) -> bytes:
    return hashlib.scrypt(pin.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P,
                          dklen=SCRYPT_DKLEN)


def hash_pin(pin: str) -> str:
    salt = secrets.token_bytes(SALT_BYTES)
    return f"{salt.hex()}:{_derive(_pin(pin), salt).hex()}"


def _pin_hash_parts(stored: Any) -> Tuple[bytes, bytes]:
    """Raises ValueError unless stored is "<salt hex>:<scrypt hex>" of the expected sizes."""
    if not isinstance(stored, str):
        raise ValueError("bad PIN hash")
    salt, _, digest = stored.partition(":")
    parts = bytes.fromhex(salt), bytes.fromhex(digest)
    if tuple(map(len, parts)) != (SALT_BYTES, SCRYPT_DKLEN):
        raise ValueError("bad PIN hash")
    return parts


def _pin_matches(stored: str, pin: str) -> bool:
    salt, expected = _pin_hash_parts(stored)
    return hmac.compare_digest(_derive(pin, salt), expected)


# ---------- file form ----------

def _to_json(user: User) -> Dict[str, Any]:
    raw = asdict(user)
    raw["role"] = user.role.value
    raw["faces"] = [base64.b64encode(f).decode("ascii") for f in user.faces]
    return raw


def _from_json(raw: Any) -> User:
    """Raises ValueError, KeyError or TypeError for an entry that is not a valid user."""
    if not isinstance(raw, dict):
        raise ValueError("user entry is not an object")
    created = raw["created"]
    if isinstance(created, bool) or not isinstance(created, (int, float)):
        raise ValueError("bad created time")
    if not isinstance(raw["id"], str) or not raw["id"]:
        raise ValueError("bad id")
    if not isinstance(raw["faces"], list):
        raise ValueError("faces is not a list")
    _pin_hash_parts(raw["pin"])
    return User(
        id=raw["id"], name=_name(raw["name"]), role=_role(raw["role"]), color=_color(raw["color"]),
        pin=raw["pin"], faces=_faces(base64.b64decode(f, validate=True) for f in raw["faces"]),
        created=float(created))


def _consistency_problem(users: List[User]) -> str:
    """The rule a set of users breaks, or "" when it holds."""
    names = [u.name.casefold() for u in users]
    if len({u.id for u in users}) != len(users):
        return "duplicate id"
    if len(set(names)) != len(names):
        return "duplicate name"
    if users and not any(u.role is Role.ADMIN for u in users):
        return "no admin"
    return ""


@dataclass
class _Attempts:
    failures: int = 0
    locked_until: float = 0.0


class UserStore:
    """The accounts and their rules. Changes stay in memory until save() is called."""

    def __init__(
        self,
        path: Path,
        wall: Callable[[], float] = time.time,
        users: Iterable[User] = (),
        unreadable: str = "",
    ) -> None:
        """unreadable: why the file at path could not be used; while set, save() refuses."""
        self.path = path
        self._wall = wall
        self._users: List[User] = list(users)
        self._unreadable = unreadable
        self._attempts: Dict[str, _Attempts] = {}

    # ---------- reading ----------

    @property
    def users(self) -> Tuple[User, ...]:
        return tuple(self._users)

    def find(self, user_id: str) -> Optional[User]:
        return next((u for u in self._users if u.id == user_id), None)

    def _get(self, user_id: str) -> User:
        user = self.find(user_id)
        if user is None:
            raise ValueError("unknown user")
        return user

    def _admins(self) -> List[User]:
        return [u for u in self._users if u.role is Role.ADMIN]

    def _replace(self, user: User) -> User:
        self._users[self._users.index(self._get(user.id))] = user
        return user

    def _check_name_free(self, name: str, except_id: str = "") -> None:
        taken = {u.name.casefold() for u in self._users if u.id != except_id}
        if name.casefold() in taken:
            raise ValueError("name already used")

    # ---------- changes ----------

    def add(self, name: str, role: Role, color: int, pin: str) -> User:
        """Raises ValueError for a bad or already used name, role, colour or PIN."""
        name = _name(name)
        self._check_name_free(name)
        user = User(
            id=self._new_id(), name=name, role=_role(role), color=_color(color), pin=hash_pin(pin),
            faces=(), created=self._wall())
        self._users.append(user)
        return user

    def _new_id(self) -> str:
        while True:
            candidate = secrets.token_hex(6)
            if self.find(candidate) is None:
                return candidate

    def remove(self, user_id: str) -> None:
        """Raises PermissionError when user_id is the last admin."""
        user = self._get(user_id)
        self._refuse_last_admin(user, "cannot remove the last admin")
        self._users.remove(user)
        self._attempts.pop(user_id, None)

    def remove_all(self) -> None:
        """Empties the store, admins included: the way back to the first run."""
        self._users.clear()
        self._attempts.clear()

    def set_role(self, user_id: str, role: Role) -> User:
        """Raises PermissionError when it would demote the last admin."""
        user, role = self._get(user_id), _role(role)
        if role is not Role.ADMIN:
            self._refuse_last_admin(user, "cannot demote the last admin")
        return self._replace(replace(user, role=role))

    def _refuse_last_admin(self, user: User, message: str) -> None:
        if user.role is Role.ADMIN and len(self._admins()) == 1:
            raise PermissionError(message)

    def set_pin(self, user_id: str, pin: str) -> User:
        user = self._get(user_id)
        self._attempts.pop(user_id, None)
        return self._replace(replace(user, pin=hash_pin(pin)))

    def set_faces(self, user_id: str, templates: Iterable[bytes]) -> User:
        """Replaces all face templates of the user."""
        user = self._get(user_id)
        return self._replace(replace(user, faces=_faces(templates)))

    def rename(self, user_id: str, name: str) -> User:
        user, name = self._get(user_id), _name(name)
        self._check_name_free(name, except_id=user_id)
        return self._replace(replace(user, name=name))

    # ---------- PIN ----------

    def verify_pin(self, user_id: str, pin: str, now: float) -> PinResult:
        """Checks a PIN. MAX_PIN_FAILURES wrong ones in a row lock the PIN entry of that user for
        LOCKOUT_S seconds (counted from now, any monotonic clock); while locked, even the right
        PIN is refused. The count lives in memory only."""
        user = self._get(user_id)
        if not isinstance(pin, str):
            raise ValueError("PIN must be text")
        attempts = self._attempts.setdefault(user_id, _Attempts())
        if attempts.failures >= MAX_PIN_FAILURES and now >= attempts.locked_until:
            attempts.failures = 0
        if attempts.failures >= MAX_PIN_FAILURES:
            return PinResult(False, attempts.locked_until - now, 0)
        if _pin_matches(user.pin, pin):
            del self._attempts[user_id]
            return PinResult(True, 0.0, MAX_PIN_FAILURES)
        attempts.failures += 1
        if attempts.failures >= MAX_PIN_FAILURES:
            attempts.locked_until = now + LOCKOUT_S
            return PinResult(False, LOCKOUT_S, 0)
        return PinResult(False, 0.0, MAX_PIN_FAILURES - attempts.failures)

    # ---------- file ----------

    def save(self) -> str:
        """Writes atomically; returns the error text, empty on success."""
        if self._unreadable:
            return f"{self.path.name} was not overwritten: {self._unreadable}"
        document = {"version": FILE_VERSION, "users": [_to_json(u) for u in self._users]}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
            os.chmod(temporary, 0o600)
            temporary.replace(self.path)
            return ""
        except OSError as error:
            return str(error)


def load(path: Path, wall: Callable[[], float] = time.time) -> Tuple[UserStore, List[str]]:
    """Returns the store and the problems met (empty when the file was fine or absent).

    A file that cannot be read, or holds anything invalid, is left on disk untouched; the
    store then starts empty and refuses to save over it."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        users = _parse(raw)
    except FileNotFoundError:
        return UserStore(path, wall), []
    except (OSError, ValueError, KeyError, TypeError) as error:
        problem = f"{path.name}: {error}"
        return UserStore(path, wall, unreadable=problem), [problem]
    return UserStore(path, wall, users), []


def _parse(raw: Any) -> List[User]:
    if not isinstance(raw, dict) or raw.get("version") != FILE_VERSION or not isinstance(raw.get("users"), list):
        raise ValueError(f"not a version {FILE_VERSION} users file")
    users = [_from_json(entry) for entry in raw["users"]]
    problem = _consistency_problem(users)
    if problem:
        raise ValueError(problem)
    return users
