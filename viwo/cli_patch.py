"""The patching arm's commands (doc 16.2b T1-T2): `viwo patch` and `viwo mod`."""

from pathlib import Path

from viwo.cli_lock import held
from viwo.contracts.errors import Envelope, ViwoError


def patch_command(command) -> None:
    """viwo patch (T1): byte and AOB patches into a marked patched copy."""
    pt = command("patch", "apply a patch set (*.patch.json) to a patched copy of the game (T1)")
    pt.add_argument("game", type=Path, help="the game folder (read-only)")
    pt.add_argument("patchset", type=Path, nargs="?", help="the patch set file")
    pt.add_argument(
        "--out", type=Path, help="the patched copy (an existing one is patched in place)"
    )
    pt.add_argument("--plan", action="store_true", help="only check where each patch lands")
    pt.add_argument("--status", action="store_true", help="did the game change since --out?")
    pt.add_argument(
        "--update", action="store_true", help="find the copy's patches in the updated game again"
    )


def patch(rt, args, printer) -> Envelope:
    from viwo.core import patchsets

    if not args.game.is_dir():
        raise ViwoError("not_found", f"game folder not found: {args.game}")
    if args.status or args.update:
        return Envelope.success(_after_update(rt, args, printer))
    if args.patchset is None:
        raise ViwoError("invalid_request", "give the patch set file (or --status / --update)")
    if args.plan:  # against the copy when --out is one: what APPLY would meet
        folder = patchsets.checked_on(args.game, args.out)
        return Envelope.success(patchsets.plan(folder, patchsets.load(args.patchset), rt.os))
    if args.out is None:
        raise ViwoError("invalid_request", "give --out <folder> (or --plan)")
    with held(args.out, args.game, "patched copy"):  # two runs into one copy cannot interleave
        return Envelope.success(patchsets.apply(rt, args.game, args.patchset, args.out, printer))


def _after_update(rt, args, printer) -> dict:
    """--status: whether the game changed since the copy's sets were applied; --update: each
    patch found again by its pattern (--plan: only said), the copy rebuilt and patched."""
    from viwo.core import patch_update

    if args.out is None or not args.out.is_dir():
        raise ViwoError("invalid_request", "give --out <the patched copy>")
    if args.status:
        return patch_update.status(args.game, args.out)
    if args.plan:
        return patch_update.plan_update(rt, args.game, args.out)
    with held(args.out, args.game, "patched copy"):
        return patch_update.update(rt, args.game, args.out, printer)


def mod(rt, args, printer) -> Envelope:
    from viwo.core import mods

    if not args.game.is_dir():
        raise ViwoError("not_found", f"game folder not found: {args.game}")
    if args.action == "check":
        return Envelope.success({"mods": [mods.check(args.game, m) for m in args.mod]})
    if args.copy is None:
        raise ViwoError("invalid_request", f"mod {args.action} needs --copy <patched copy>")
    if args.action == "pack":
        split = lambda text: [s.strip() for s in text.split(",") if s.strip()]  # noqa: E731
        needs = {"requires": split(args.requires), "after": split(args.after)}
        with held(args.copy, writes=False):  # packed while no other run changes the copy
            return Envelope.success(mods.pack(args.game, args.copy, args.mod[0], args.name, needs))
    with held(args.copy, args.game, "patched copy"):
        return Envelope.success(mods.apply(rt, args.game, args.mod, args.copy, printer))


def text(data: dict) -> str:
    """`viwo patch` for a person: each patch on a line (where, what, its state), then the copy's
    verdict; --status and --update say each set and each patch found again."""
    if "sets" in data and "patches" not in data:  # --status
        lines = [f"Copy    : {data['copy']}"]
        lines += [
            f"Set     : {s['set']}: {s['state']} {' '.join(s['changed'])}" for s in data["sets"]
        ]
        return "\n".join([*lines, f"Changed : {'yes' if data['changed'] else 'no'}"])
    if "patches" in data:  # --update (and its --plan)
        return "\n".join(_found_again(data) + _warned(data))
    lines = [f"Folder  : {data['game']}"]
    for r in data["results"]:
        at = f"{r['offset']:#x}" if isinstance(r.get("offset"), int) else "?"
        what = f"{r.get('old', '')} -> {r.get('new', '')}" if r.get("new") else ""
        lines.append(f"Patch   : {r['file']} {at} {r['status']} {what} {r['reason']}".rstrip())
    if "verified" in data:
        lines.append(f"Result  : {'verified' if data['verified'] else 'NOT verified'}")
    else:
        lines.append(f"Result  : {'fits' if data['ok'] else 'does NOT fit'} (nothing written)")
    return "\n".join(lines + _warned(data))


def _found_again(data: dict) -> list[str]:
    lines = [f"Copy    : {data['copy']}"]
    for row in data["patches"]:
        moved = row["state"] == "moved" and isinstance(row["was"], int)
        was = f" (was {row['was']:#x})" if moved else ""
        lines.append(f"Patch   : {row['set']} {row['file']}: {row['state']}{was} {row['why']}")
    lines += [f"Set     : {s['set']}: {s['why']}" for s in data["sets"] if s["why"]]
    found = "found again" if data["ok"] else "NOT all found"
    return [
        *(line.rstrip() for line in lines),
        f"Result  : {'verified' if data.get('verified') else found}",
    ]


def _warned(data: dict) -> list[str]:
    return [f"Warning : {w}" for w in data.get("warnings", [])]


def mod_text(data: dict) -> str:
    """`viwo mod` for a person: each mod's files and their state, the copy, what was said."""
    if "manifest" in data:  # pack
        head = [f"Packed  : {data['files']} file(s) -> {data['mod']}"]
        return "\n".join(head + _warned(data))
    lines = [f"Copy    : {data['copy']}"] if "copy" in data else []
    for one in data["mods"]:
        verdict = "fits" if one["fits"] else "does NOT fit"
        lines.append(f"Mod     : {one['name'] or one.get('mod', '')}: {verdict}")
        lines += [f"          {row['state']:<9} {row['path']}" for row in one["files"]]
    if "applied" in data:
        lines.append(f"Result  : {data['applied']} file(s) applied, in the order {data['order']}")
    return "\n".join(lines + _warned(data))
