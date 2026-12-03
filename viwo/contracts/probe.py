"""The game probe a plugin detects with (doc 2.3)."""

from pathlib import Path
from typing import Protocol


class GameProbe(Protocol):
    """Bounded, cached index of the game folder, shared by all plugins."""

    @property
    def root(self) -> Path: ...

    def has_name(self, *names: str) -> bool: ...

    def find(self, pattern: str, limit: int = 100) -> list[Path]: ...

    def with_suffix(self, *suffixes: str) -> list[Path]: ...

    def head(self, path: Path, size: int = 64) -> bytes: ...

    def tail(self, path: Path, size: int = 64) -> bytes: ...
