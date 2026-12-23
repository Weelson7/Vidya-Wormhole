#!/bin/bash
# The ViWo suite on Linux (WSL Ubuntu-22.04, Python 3.10): a copy of the worktree's files in
# the Linux file system, a venv of its own, the whole suite. usage: linux_run.sh TAR [setup|run]
set -u
TAR="$1"; STEP="${2:-all}"
SRC=~/viwo-linux; VENV=~/viwo-linux-venv
if [ "$STEP" != "run" ]; then
  if [ -e "$SRC" ]; then
    # our own copy: nothing links out of it (checked before it is removed)
    if [ -n "$(find "$SRC" -type l -print -quit)" ]; then echo "links in $SRC: not removed"; exit 2; fi
    rm -rf "$SRC"
  fi
  mkdir "$SRC" && tar -xf "$TAR" -C "$SRC" || exit 3
  cd "$SRC" || exit 3
  [ -d "$VENV" ] || python3 -m venv "$VENV" || { echo "no venv (python3.10-venv missing?)"; exit 4; }
  "$VENV/bin/pip" install -q --upgrade pip wheel 2>&1 | tail -2
  "$VENV/bin/pip" install -q -e ".[unity,sevenzip,renpy,lz4,dev]" 2>&1 | tail -5
  "$VENV/bin/python" -c "import viwo, PIL, UnityPy; print('viwo', viwo.__version__, 'ready')"
fi
if [ "$STEP" != "setup" ]; then
  cd "$SRC" || exit 3
  "$VENV/bin/python" tools/run_tests.py > ~/viwo-linux-suite.log 2>&1
  tail -3 ~/viwo-linux-suite.log
fi
