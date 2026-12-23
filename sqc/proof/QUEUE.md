# Feature proof (started at v1.46.2, state at v1.46.14 on 2026-12-03) (owner 2026-12-03: "ask subagents to prove every feature in depth,
# one by one ... certify that the software is ready as-is"). Brief: sqc/proof/BRIEF.md; GUI harness: sqc/proof/ui/. Two Opus
# agents at a time: viwo-a1 (ports 8291 / 9351), viwo-a2 (8292 / 9352). Never two dynamic-arm
# features at once (both would launch the same game). Evidence: sqc/proof/features/NN-name.md
# in the agent's worktree; collect with `git status` + copy into main.
# status: todo | running(a1|a2) | done (verdict)
01 detect-info      done (PROVEN WITH DEFECTS: 12, serve ignores global flags, probe cap 200k silent)
02 survey           done (PROVEN WITH DEFECTS: 19, cancelled deep survey stored as complete; decoders not counted)
03 extract-core     done (PROVEN WITH DEFECTS: 12, D1 severe guard bypass by path spelling)
04 engines-a        done (PROVEN WITH DEFECTS: 13, Godot non-ASCII and encrypted repack, GM QOI pages lost)
05 engines-b        done (PROVEN WITH DEFECTS: 7, D1 SEVERE hostile RPA runs code via unrpa)
06 replay-report    done (PROVEN WITH DEFECTS: 14, report counts stale after replace/cleanup, replay never says it differs)
07 unpack-carve-decode done (PROVEN WITH DEFECTS: 20, file+folder clash fails archive, 7z overwrite silent, names record plantable)
08 search-refs      done (PROVEN WITH DEFECTS: 4+9, refs entries name only the exe file name, UTF-8 redirect crash)
09 cleanup          done (PROVEN WITH DEFECTS: 11, cancel hides what it changed, held file leaves stray copy)
10 analysis         done (PROVEN WITH DEFECTS: 12, colliding target keys vanish, --slot errors hide cause, cancel shown as failure) NOT FIXED YET
11 workspace-sort-trash todo (an agent ran on v1.46.14 and was cut by a usage limit before writing any evidence: run again)
12 merger           todo
13 repack           done (PROVEN WITH DEFECTS: 14, at v1.46.2; D1 fixed in 1.46.3, D2 workspace inside copy deleted)
14 patch-sets       done (PROVEN WITH DEFECTS: 22, update of stacked sets loses a set, cancel broken)
15 mods             done (PROVEN WITH DEFECTS: 21, hashes never checked, missing member half-applies)
16 isolation        todo   (dynamic-ish: QEMU; fine beside a static one)
17 capture-agent    done (PROVEN WITH DEFECTS: 16, game writes during capture not said/restored, launcher exe leaves game running)
18 runtime          PARTIAL (21 rows at v1.46.13, agent cut by a usage limit; evidence kept, defects D1-D10 in its rows, NOT FIXED; finish it)   (dynamic)
19 attach           todo   (dynamic)
20 changes          todo
21 server-security-jobs todo
22 system-tools     todo
23 guides           todo
24 desktop-apps-android todo
25 safety           todo
26 ui-shell         todo
# pairs: (01,03) (02,13) (04,05) (06,14) (07,15) (08,17) (09,18) (10,19) (11,16) (12,20) (21,22) (23,24) (25,26)
# from feature 04 on: move the worktree to the newest tag before launching (git checkout -f --detach <tag>), name the version in the prompt; fixes so far: v1.46.3 (proofs 01, 03)
# fixed: v1.46.3 (01, 03), v1.46.4 (02), v1.46.5 (13), v1.46.6 (04), v1.46.7 (05), v1.46.8 (06), v1.46.9 (14), v1.46.10 (07), v1.46.11 (15), v1.46.12 (08), v1.46.13 (09), v1.46.14 (17). Evidence: sqc/proof/features (committed). An agent cut by a usage limit can be resumed with SendMessage in the same session only; in a new session run it again.
