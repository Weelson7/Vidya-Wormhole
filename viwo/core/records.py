"""Run-record context (doc 12.3): the effective ini, the slot bindings and each tool's version,
so that "same record + same tools" is checkable from the record alone. Cheap: no tool is run;
versions come from the pins (third_party/) or from the cached location."""

import time
from contextlib import suppress
from importlib import metadata
from pathlib import Path

from viwo import __version__

from . import thirdparty
from .wiring.ini import looks_secret

SECRET = "<secret>"


def secret_keys(rt, owner: str, keys) -> set[str]:
    """Which of `keys` are secret (doc 2.1, 9.4): what the plugin declares `secret`, a key it
    does not declare whose name looks like one, and every key of an owner not loaded (off,
    misspelled): nothing says what it holds."""
    plugin = rt.plugins.get(owner)
    if owner == "core":  # core's options are known, none a secret: only a name that looks one
        return {k for k in keys if looks_secret(k)}
    if plugin is None:
        return set(keys)
    kinds = {o.key: o.kind for o in plugin.manifest.options}
    return {k for k in keys if (kinds[k] == "secret" if k in kinds else looks_secret(k))}


def masked_options(rt, options) -> dict[str, dict[str, str]]:
    """Plugin options as a record or a report keeps them: secret values read `<secret>`."""
    out: dict[str, dict[str, str]] = {}
    for owner, values in options.items():
        hidden = secret_keys(rt, owner, values)
        out[owner] = {k: SECRET if k in hidden else str(v) for k, v in values.items()}
    return out


def _version(item: dict, home) -> str:
    """A tool's version: its pin, what the dependency check read, a Python package's own."""
    version = thirdparty.installed_version(item["id"], home) or item.get("version", "") or ""
    if not version and item["kind"] == "python":
        with suppress(metadata.PackageNotFoundError, ValueError):
            version = metadata.version(item["id"])
    return version


def _identity(location: str) -> dict:
    """A tool whose version is not known: its size and time, so two records still tell two
    builds apart (nothing is run, nothing hashed: a record stays cheap)."""
    try:
        stat = Path(location).stat() if location else None
    except (OSError, ValueError):
        stat = None
    if stat is None:
        return {}
    return {
        "size": stat.st_size,
        "modified": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(stat.st_mtime)),
    }


def _flat(value) -> str:
    return ", ".join(map(str, value)) if isinstance(value, (tuple, list)) else str(value)


STARTUP = ("os_id", "profile", "features", "auto_install", "strict_preflight", "memory_limit")


def effective(rt) -> dict[str, str]:
    """The effective ini (doc 9.1, 12.3) as `section.key -> value`; secrets read `<secret>`."""
    c = rt.config
    flat = _flat
    out = {f"startup.{k}": flat(getattr(c, k, "")) for k in STARTUP}
    out |= {f"plugins.{k}": "on" if v else "off" for k, v in c.plugins.items()}
    out |= {f"slots.{k}": flat(v) for k, v in c.slots.items()}
    out |= {f"slot_policy.{k}": str(v) for k, v in c.policies.items()}
    out |= {f"tools.{k}": flat(v) for k, v in c.tools.items()}
    for owner, values in masked_options(rt, c.options).items():
        out |= {f"options.{owner}.{k}": v for k, v in values.items()}
    return dict(sorted(out.items()))


def record_context(rt) -> dict:
    """What a run record stores next to the request and the result."""
    home = thirdparty.home_of(rt.config)
    tools = {}
    for item in rt.dependency_report():
        if not item["available"]:
            continue
        version = _version(item, home)
        known = {"version": version, "location": item["location"], "kind": item["kind"]}
        tools[item["id"]] = known if version else {**known, **_identity(item["location"])}
    sources = getattr(rt.config, "sources", None)
    return {
        "viwo": __version__,
        "ini": str(rt.config.source),
        "ini_values": dict(sources) if isinstance(sources, dict) else {},
        "ini_effective": effective(rt),
        "bindings": {
            sid: {"main": b.main, "spare": b.spare, "promoted": b.promoted}
            for sid, b in sorted(rt.bindings.items())
        },
        "tools": tools,
    }
