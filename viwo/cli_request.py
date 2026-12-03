"""The extraction request of `viwo extract` and the `--option` values every command shares
(doc 3.2, 12.4): what the flags name is checked here, so a mistyped or contradictory flag is
said and never dropped."""

from viwo.contracts.errors import ViwoError
from viwo.contracts.pipeline import (
    CarveMode,
    ExtractionMode,
    ExtractionRequest,
    MixedPolicy,
    OnExisting,
)


def options(items: list[str]) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for item in items:
        owner_key, given, value = item.partition("=")
        owner, _, key = owner_key.strip().partition(".")
        if not (given and owner and key):
            raise ViwoError(
                "invalid_request", f"--option takes plugin.key=value, not {item!r}",
                hint="e.g. --option doom.raw_lumps=on",
            )  # fmt: skip
        out.setdefault(owner.lower(), {})[key] = value
    return out


def _mode(args) -> tuple[ExtractionMode, tuple[str, ...]]:
    """(mode, plugins) of --plugin / --mixed; what does not fit together is said."""
    names = [p.strip().lower() for p in (args.mixed or "").split(",") if p.strip()]
    if args.plugin and args.mixed is not None:
        raise ViwoError("invalid_request", "give --plugin (one) or --mixed (several), not both")
    if args.mixed is not None and not names and args.policy in (None, "selected"):
        raise ViwoError("invalid_request", "--mixed names at least one plugin")
    if args.policy is not None and args.mixed is None:
        raise ViwoError("invalid_request", "--policy belongs to --mixed")
    if args.plugin:
        return ExtractionMode.SINGLE, (args.plugin.strip().lower(),)
    return (
        (ExtractionMode.MIXED, tuple(names))
        if args.mixed is not None
        else (ExtractionMode.AUTO, ())
    )


def request(args) -> ExtractionRequest:
    opts = options(args.option)
    mode, plugins = _mode(args)
    kept = [e.strip().lower().lstrip(".") for e in (args.exts or "").split(",")]
    exts = frozenset(f".{e}" for e in kept if e) or None  # `png` and `.png` alike
    return ExtractionRequest(
        str(args.game),
        str(args.workspace),
        exts,
        mode,
        plugins,
        MixedPolicy(args.policy or "selected"),
        plugin_options=opts,
        on_existing=OnExisting(args.on_existing),
        carve=CarveMode(args.carve),
    )
