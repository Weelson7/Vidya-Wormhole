"""L1: throttled progress ticker (real counts, bounded event rate)."""

from __future__ import annotations

import unittest
from unittest import mock

from viwo.core.pipeline.ticker import Ticker


class TickerTests(unittest.TestCase):
    def test_throttles_and_reports_real_counts(self) -> None:
        said: list[str] = []
        clock = iter([0.0, 0.2, 0.5, 1.1, 1.3, 2.4])
        with mock.patch("viwo.core.pipeline.ticker.time.monotonic", lambda: next(clock)):
            ticker = Ticker(said.append, "Decoded files:", total=5)
            for _ in range(5):
                ticker.tick(note="x")
        self.assertEqual(said, ["Decoded files: 3 / 5 (x)", "Decoded files: 5 / 5 (x)"])
        Ticker(None, "quiet").tick()  # no sink: nothing to call, no error

    def test_the_final_count_is_said_once_whatever_the_interval(self) -> None:
        """What reads a count from these lines (the UI's FILES SCANNED) stopped at the last
        full second: `end` says the real total, and only when it was not already said."""
        said: list[str] = []
        clock = iter([0.0, 0.1, 0.2, 1.5, 1.6])
        with mock.patch("viwo.core.pipeline.ticker.time.monotonic", lambda: next(clock)):
            ticker = Ticker(said.append, "Scanned files:", total=4)
            for _ in range(4):
                ticker.tick()
        self.assertEqual(said, ["Scanned files: 3 / 4"])
        ticker.end("2 collected")
        ticker.end("2 collected")  # already said: not twice
        self.assertEqual(said, ["Scanned files: 3 / 4", "Scanned files: 4 / 4 (2 collected)"])
        quiet: list[str] = []
        Ticker(quiet.append, "Scanned files:").end()  # nothing was done: nothing to say
        Ticker(None, "quiet").end()
        self.assertEqual(quiet, [])


if __name__ == "__main__":
    unittest.main()
