"""DECODE (doc 8.2 rule 3): the files this run does not decode although a decoder exists for
them (its slot has no backend here, video left off), said per reason, never skipped in silence."""

from pathlib import Path

from viwo.contracts.plugin import option_bool


def unserved(run, options: dict, wanted: dict) -> dict[str, str]:
    """suffix -> why this run does not decode it although a decoder exists for it (no backend
    here, or video left off): what such files are is said, never skipped in silence."""
    out, video = {}, option_bool(options, "decode_video")
    for sid, slot in sorted(getattr(run.rt, "slots", {}).items()):
        mine = slot.owner == "core" or slot.owner in getattr(run, "chosen", ())
        if slot.family != "decode" or not mine:
            continue
        binding = run.rt.bindings.get(sid)
        if binding is None or not binding.bound:
            reason = binding.reasons[0] if binding is not None and binding.reasons else ""
            why = f"{sid} has no backend here" + (f" ({reason})" if reason else "")
        elif sid in ("decode.video", "decode.bink2") and not video:
            why = f"{sid} is off (--option core.decode_video=on decodes it)"
        else:
            continue
        out.update({s: why for s in slot.suffixes if s not in wanted and s not in out})
    return out


def said(run, collected, unserved: dict) -> None:
    by_why: dict[str, list[str]] = {}
    for entry in collected.provenance:
        why = unserved.get(Path(entry["path"]).suffix.lower())
        if why:
            by_why.setdefault(why, []).append(entry["path"])
    for why, rels in by_why.items():
        rels = list(dict.fromkeys(rels))
        text = f"{len(rels)} file(s) not decoded: {why}, e.g. {rels[0]}"
        run.log(text, "decode", "warn")
        collected.warnings.append(text)
