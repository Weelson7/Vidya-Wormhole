"""A mod package's manifest and members, checked before anything is written (doc 18.9): a
malformed manifest is refused by what is wrong (`invalid_request`), a listed file that is not in
the zip or whose bytes are not the ones its hash names is refused, and no mod writes ViWo's own
folders. Members are read in pieces: a large one never sits in memory."""

import hashlib
import re
import zipfile
from pathlib import Path

from viwo.contracts import workspace as ws
from viwo.contracts.errors import ViwoError

from .roundtrip import MARKER

OWN = {MARKER.lower(), ws.METADATA_DIR.lower()}  # ViWo's folders in a patched copy
SHA256 = re.compile(r"[0-9a-fA-F]{64}")
WRITTEN = "nothing was written"


def checked(mod: Path, manifest) -> dict:
    """The manifest, every field the run uses checked."""

    def bad(why: str):
        raise ViwoError("invalid_request", f"{mod.name}: {why}")

    if not isinstance(manifest, dict) or manifest.get("schema") != 1:
        bad("viwo-mod.json is an object with schema 1")
    if not isinstance(manifest.get("name", ""), str):
        bad("its name is not text")
    for key in ("requires", "after", "patches"):
        value = manifest.get(key, [])
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            bad(f"{key} is not a list of names")
    if not isinstance(manifest.get("files"), list):
        bad("files is not a list")
    for n, item in enumerate(manifest["files"], 1):
        _file(mod, n, item, bad)
    return manifest


def _file(mod: Path, n: int, item, bad) -> None:
    if not isinstance(item, dict) or not all(
        isinstance(item.get(k), str) for k in ("path", "original", "sha256")
    ):
        bad(f"file {n} needs path, original and sha256")
    if not SHA256.fullmatch(item["sha256"]) or not (
        item["original"] == "" or SHA256.fullmatch(item["original"])
    ):
        bad(f"file {n} ({item['path']}): its hashes are not sha256")
    rel = ws.safe_member(item["path"])
    if rel is None:
        raise ViwoError("refused", f"unsafe path in the mod: {item['path']}", hint=WRITTEN)
    if rel.parts[0].lower() in OWN:
        why = f"{item['path']}: a mod never writes ViWo's own folders"
        raise ViwoError("refused", f"{mod.name}: {why}", hint=WRITTEN)


def verify_members(mod: Path, manifest: dict) -> None:
    """Every listed file is in the zip with the bytes its hash names; every patch set it
    names is there."""
    with zipfile.ZipFile(mod) as archive:
        names = set(archive.namelist())
        for name in manifest.get("patches", []):
            if f"patches/{name}" not in names:
                raise ViwoError(
                    "failed", f"{mod.name}: patch set {name} is not in the zip", hint=WRITTEN
                )
        for item in manifest["files"]:
            member = f"files/{item['path']}"
            if member not in names:
                why = f"{item['path']} is listed but not in the zip"
                raise ViwoError("failed", f"{mod.name}: {why}", hint=WRITTEN)
            digest = hashlib.sha256()
            with archive.open(member) as src:
                for chunk in iter(lambda: src.read(1 << 20), b""):
                    digest.update(chunk)
            if digest.hexdigest() != item["sha256"].lower():
                why = f"{item['path']} is not the file its manifest names (sha256 differs)"
                raise ViwoError("failed", f"{mod.name}: {why}", hint=WRITTEN)
