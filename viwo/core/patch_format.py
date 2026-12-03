"""The patch set file (doc 18.8): reading it and checking every entry before anything is looked
for, so a malformed entry is refused by number and cause (`invalid_request`), never an internal
error halfway through a plan."""

import json
import re
from pathlib import Path

from viwo.contracts.errors import ViwoError

HEX = re.compile(r"^([0-9A-Fa-f]{2}|\?\?)$")
PLACES = ("offset", "rva", "pattern")


def _bytes(text: str, wild: bool = False) -> tuple[bytes, list[bool]]:
    """`74 ?? 8B` -> (bytes, mask); `??` only where wild is allowed."""
    data, mask = bytearray(), []
    for token in str(text).split():
        if not HEX.match(token) or (token == "??" and not wild):
            raise ViwoError("invalid_request", f"bad byte {token!r} in {text!r}")
        data.append(0 if token == "??" else int(token, 16))
        mask.append(token != "??")
    if not data:
        raise ViwoError("invalid_request", "empty byte string in a patch")
    return bytes(data), mask


def _regex(pattern: bytes, mask: list[bool]) -> bytes:
    return b"".join(re.escape(bytes([b])) if m else b"." for b, m in zip(pattern, mask))


def aob(text: str) -> tuple[bytes, list[bool], re.Pattern]:
    """An AOB pattern (`48 8B ?? 05`) parsed as a patch set's is, with the regex its matcher
    uses: content search (core/search_query.py) looks for it the same way."""
    pattern, mask = _bytes(text, wild=True)
    return pattern, mask, re.compile(_regex(pattern, mask), re.DOTALL)


def _entry(n: int, patch) -> str:
    """Why patch number n is malformed, "" when it is well formed."""
    if not isinstance(patch, dict):
        return "is not an object"
    if not isinstance(patch.get("file"), str) or not patch["file"].strip():
        return "names no file"
    given = [key for key in PLACES if key in patch]
    if len(given) != 1:
        return f"gives {' and '.join(given) or 'none'} of offset, rva, pattern: give exactly one"
    if ("patched" in patch) == ("asm" in patch):
        return "gives patched bytes or asm: exactly one of them"
    if "at" in patch and ("pattern" not in patch or type(patch["at"]) is not int):
        return "at is a whole number counted from the pattern's first byte"
    try:
        for key in ("patched", "original"):
            if key in patch:
                _bytes(patch[key])
        if "pattern" in patch:
            pattern = _bytes(patch["pattern"], wild=True)[0]
            if not 0 <= patch.get("at", 0) < len(pattern):
                return f"at {patch['at']} lies outside its {len(pattern)}-byte pattern"
    except ViwoError as exc:
        return exc.message
    return ""


def load(path: Path) -> dict:
    """A patch set, every entry checked (a byte-order mark is read past)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ViwoError("invalid_request", f"cannot read the patch set {path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ViwoError("invalid_request", "a patch set is an object with schema 1")
    if not isinstance(data.get("patches"), list) or not data["patches"]:
        raise ViwoError("invalid_request", "a patch set needs a non-empty patches list")
    for n, patch in enumerate(data["patches"], 1):
        if why := _entry(n, patch):
            raise ViwoError("invalid_request", f"{Path(path).name}: patch {n} {why}")
    return data
