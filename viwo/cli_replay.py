"""`viwo replay RECORD` (doc 12.3): the extraction a run record stores, run again. Secrets are
given again; any other option given goes over the stored one, said; where the new result is not
the record's, that is said (same record and same tools give the same workspace)."""

import json
from pathlib import Path

from viwo.contracts.errors import ViwoError
from viwo.contracts.pipeline import (
    CarveMode,
    ExtractionMode,
    ExtractionRequest,
    MixedPolicy,
    OnExisting,
)

from .core.records import SECRET, effective

DAMAGED = "replay a record ViWo wrote, as it wrote it"


def replay_request(record_path: Path, workspace: Path, on_existing: OnExisting, given: dict):
    """(the request, the record, what was said about the options given)."""
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ViwoError("invalid_request", f"not a ViWo run record: {record_path} ({exc})")
    try:
        request, said = _rebuilt(record["request"], workspace, on_existing, given)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        why = f"{type(exc).__name__}: {exc}"
        raise ViwoError(
            "invalid_request", f"run record {record_path.name} is damaged ({why})", hint=DAMAGED
        ) from exc
    return request, record, said


def _options(stored: dict, given: dict) -> tuple[dict, list[str]]:
    options = {o: dict(v) for o, v in stored.get("options", {}).items()}
    said = []
    for owner, values in given.items():
        for key, value in values.items():
            old = options.setdefault(owner, {}).get(key)
            if old not in (None, SECRET) and old != value:  # names only: a value may be a key
                said.append(f"replay: {owner}.{key} given over the record's value")
            elif old is None:
                said.append(f"replay: {owner}.{key} given; the record has none")
            options[owner][key] = value
    missing = [f"{o}.{k}" for o, vals in options.items() for k, v in vals.items() if v == SECRET]
    if missing:
        hint = f"pass --option {missing[0]}=VALUE"
        raise ViwoError("needs_key", f"secret option {missing[0]} is not stored", hint=hint)
    return options, said


def _rebuilt(stored, workspace: Path, on_existing: OnExisting, given: dict):
    if not isinstance(stored, dict):
        raise TypeError("its request is not a mapping")
    options, said = _options(stored, given)
    exts = stored.get("selected_exts")
    if exts is not None and not isinstance(exts, list):
        raise TypeError("selected_exts is not a list")
    request = ExtractionRequest(
        str(stored["game_path"]),
        str(workspace),
        frozenset(exts) if exts is not None else None,
        ExtractionMode(stored["mode"]),
        tuple(stored.get("plugins", ())),
        MixedPolicy(stored.get("mixed_policy", "selected")),
        plugin_options=options,
        on_existing=on_existing,
        carve=CarveMode(stored.get("carve", "unknown")),
    )
    return request, said


COUNTS = (("copiedFiles", "files"), ("archivesFound", "archives found"))
COUNTS += (("archivesExtracted", "archives unpacked"),)


def _names(ids: list[str]) -> str:
    return ", ".join(ids) or "none"


def differences(rt, record: dict, now: dict) -> list[str]:
    """Where the replay is not the record: its counts, its plugins, the ini values (by name)."""
    before = record.get("result") if isinstance(record.get("result"), dict) else {}
    lines = [
        f"{label}: {before.get(key)} recorded, {now.get(key)} now"
        for key, label in COUNTS
        if before.get(key) != now.get(key)
    ]
    ids = lambda r: sorted(str(p.get("id", "")) for p in r.get("plugins", []))  # noqa: E731
    if ids(before) != ids(now):
        lines.append(f"plugins: {_names(ids(before))} recorded, {_names(ids(now))} now")
    context = record.get("context")
    stored = context.get("ini_effective") if isinstance(context, dict) else None
    current = effective(rt)
    if isinstance(stored, dict):
        changed = sorted(k for k in set(stored) | set(current) if stored.get(k) != current.get(k))
        if changed:
            more = f" and {len(changed) - 8} more" if len(changed) > 8 else ""
            lines.append(f"ini values differ: {', '.join(changed[:8])}{more}")
    return [f"replay differs from the record: {line}" for line in lines]
