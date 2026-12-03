# ViWo node: letting ViWo live in several places

**Status: a design. Nothing in this file is built.** It says what exists today that the design
stands on, what a node is, how the parts would talk, how it runs in Docker and in a Docker
Swarm, in what order to build it, and which decisions are the owner's. When a part is built its
text moves into `docs/contract/` and this file keeps only what is left.

**The goal is flexibility.** The web UI on one machine, the backend on another, the target on a
third, the workspace on a fourth, tools borrowed from a fifth: any split the user wants, and
also none at all. One machine doing everything stays the default and needs no node, no
network and no configuration, exactly as today.

## 1. What already splits today

| Part | Today | Where |
|------|-------|-------|
| UI and backend | Separate programs over HTTP with a token. The server can bind one LAN address, and a browser on another machine can use it. No TLS; a `Host` header the server does not know is refused (no allowed-hosts key, so no hostname and no reverse proxy). | `viwo/api/server.py`, `listen.py`, `peers.py`; doc 4.1 |
| Workspace | A path. A network share works; the workspace lock already records its host and treats an owner on another machine by age. It is slow: an extraction does thousands of small file operations. | `core/workspace.py` |
| Target, static arm | A game folder on a share is only read, so it works. | `core/pipeline/` |
| Target, dynamic arm | Local only: dump, trace, hook, profile, attach and capture act on a process of this machine. | `core/capture/` |
| Target, isolation arm | Already remote in kind: a guest is reached over its debug stub, its monitor and its guest agent, never as a local process. | `core/isolation/` |
| Tools | Local only: every tool is a child process of the machine ViWo runs on, found by the OS layer and installed into that machine's `third_party/`. | `viwo/os/`, `core/thirdparty.py` |
| Jobs | Every job reports as a stream of events (stage, item, count, time) that the CLI prints and the UI shows. | `core/jobs.py` |

Three seams make the rest possible without rewriting plugins: the OS layer is an interface
(`contracts/os.py`: run a process, launch a child, locate a tool, file-system policy), jobs are
event streams, and plugins never touch the network or each other.

## 2. The idea: one program, several roles

A **node** is ViWo itself, started as `viwo node` on any machine. There is one program and one
version; a node is not a second product. Each node offers one or more **roles**:

| Role | What it does | Typical place |
|------|--------------|---------------|
| `ui` | Serves the web UI and the API the browser talks to. | Anywhere the user can reach with a browser. |
| `control` | Owns the jobs: plans a run, decides which node does each stage, relays every event, holds the run record. Exactly one per session. | The user's own machine, or a server. |
| `store` | Holds workspaces and patched copies and does the file work on them (collect, sort, trash, cleanup, repack). | The machine with the disk space. |
| `target` | Sits beside the thing being looked at: reads a game folder, and runs the dynamic arm on that machine's processes. | The gaming PC. |
| `tools` | Runs pinned tools for others: unpackers, decoders, decompilers. Has its own `third_party/`. | A strong machine, a container, several of them. |
| `guest-host` | Runs VirtualBox or QEMU guests for the isolation arm. | A machine with virtualisation. |

One machine with every role is today's ViWo. Two roles on one machine talk in-process, never
over a socket. The UI shows which node did what; the CLI gains `--on NODE`.

## 3. Principles

1. **Local first stays first.** No node, no network, no account, no configuration is needed for
   the one-machine case. Nothing in this design may slow it down or add a prompt to it.
2. **Flexibility over policy.** Any role on any node, any number of nodes, any transport the
   user picks. ViWo proposes a placement and the user can always override it.
3. **The philosophy holds on every node** (README "Philosophy"): no refusal because of what a
   game is, which plugin runs or what the user intends; warnings and one opt-in, shown where
   the user is (the UI or the CLI), not on a headless node's console.
4. **The game folder of a run is never written, on whichever node it lies.** A `target` node
   serves its game folder read-only; a container mounts it `:ro`, so the operating system
   holds the rule too.
5. **Never silent across machines.** Every event carries the node it came from. A lost node, a
   slow link, a transfer that restarts, a tool that ran elsewhere than asked: all said.
6. **Run next to the data.** Moving the work is cheaper than moving a game. Unpacking runs
   where the game is, decoding where the workspace is, unless the user says otherwise.
7. **Children do natively what they can.** Frida, x64dbg and gdb have their own remote modes;
   ViWo starts and wires them and reimplements none.
8. **Tools stay pinned per node** (version, size, sha256, HTTPS, into that node's
   `third_party/`). GPL tools stay separate processes on whichever node runs them.
9. **Secrets never travel in the open and are never stored.** A key given for a run goes to the
   node that needs it over the encrypted link and lives there for that run only.
10. **Engineering properties become options.** "The server listens on this machine only" is
    one of them today; nodes need it to be a choice (section 11, decision 1).

## 4. Naming nodes and places

- A node has a name (`desk`, `nas`, `gaming-pc`, `decode-1`) and an address. The control node
  knows them from an ini section; nothing is discovered unless the user asks for it.

  ```ini
  [nodes]
  ; name = address ; roles it offers (empty: ask the node)
  nas       = https://nas.lan:8443       ; store
  gaming-pc = https://192.168.1.20:8443  ; target
  decode-1  = https://decode-1:8443      ; tools
  ```

- A place is `node:path`. A bare path means "on the node I am talking to", so every command of
  today keeps its meaning.

  ```text
  viwo extract gaming-pc:D:\Games\Foo --workspace nas:/srv/viwo/foo
  viwo dump --pid 4242 --on gaming-pc --workspace nas:/srv/viwo/foo
  viwo analyze gaming-pc:D:\Games\Foo --workspace nas:/srv/viwo/foo --on decode-1
  ```

- Each node answers **what it is**: OS, architecture, ViWo and contract version, its roles,
  the tools it has (with versions), free space, memory, the features switched on. `viwo node
  list` and SYSTEM show that table; placement reads it.
- Paths never leave their node as strings to be reinterpreted: a Windows path is only ever
  opened on the Windows node that owns it. Run records store `node:path` in POSIX form.

## 5. How nodes talk

- **One protocol**: the HTTP API ViWo already has, extended. Node-to-node calls are the same
  envelope routes (doc 12.3b) the UI uses, so everything a node can do is scriptable with curl.
- **Events**: a long-lived stream per job (server-sent events; the UI already polls a job's
  events, the stream replaces the poll between nodes). The control node re-emits every event
  with its node name.
- **Files**: ranged, resumable transfers addressed by sha256. A file a node already has (same
  hash) is not sent again; a transfer cut by the network resumes; every received file is
  verified against its hash before it is used. Large trees go as a stream of members, not as
  one archive, so a cancel stops at the next file.
- **Encryption and identity** (decision 2 picks the default):
  - TLS on every link. A node makes its own certificate at first start and shows its
    fingerprint; the control node pins that fingerprint when the node is added (the SSH
    model: no certificate authority needed, no dialog after the first add). A user-supplied
    certificate or CA is accepted instead.
  - A token per node pair, sent in a header, compared in constant time, never in a URL and
    never logged (the rule of doc 4.1, kept).
  - Or no ViWo transport security at all, on purpose: bind to loopback and let the user's own
    tunnel carry it (SSH port forward, WireGuard, Tailscale). This must work and be documented:
    it is the zero-configuration path for people who already have one.
- **Reaching the UI**: `allowed_hosts` in `[server]` (a hostname, a reverse proxy), TLS on the
  UI port with the same certificate handling, and the token as today.
- **Version handshake**: nodes compare contract versions first. The same major works; a minor
  difference is said and the missing features are named; another major is refused with both
  versions in the message.
- **Direct or through control**: by default data flows node to node directly (a game does not
  pass through the user's laptop to get from the gaming PC to the NAS), and only events pass
  through control. Where two nodes cannot reach each other, control relays, and says so.

## 6. Where each part of a run happens

| Stage | Default node | Why |
|-------|--------------|-----|
| Detect, survey | `target` | It reads the game; only the report travels. |
| Unpack, export | `target`, or a `tools` node when the tool is missing there | The archives are there. |
| Carve | `target` | It reads the whole file. |
| Collect | `store` | It writes the workspace. Staged files are streamed to it. |
| Decode | `store`, or `tools` nodes in parallel | The inputs are in the workspace; this is the stage that scales out. |
| Sort, trash, cleanup, search, report | `store` | They work on the workspace. |
| Repack, patch, mods | `store` builds the patched copy; it is then delivered to the `target` if asked | The copy is made from the workspace. |
| Dump, trace, hook, profile, attach, capture, record | `target` | The process is there. |
| Analysis | a `tools` node | Ghidra and the decompilers are heavy; the binary is copied to it. |
| Isolation | a `guest-host` node | The guest runs there. |

Rules: the user's `--on` (CLI) or node picker (UI) always wins; a stage whose tool no eligible
node has says which nodes were asked and what is missing; when a tool exists on several nodes
the one next to the data is taken, then the one with the most free memory. A stage moved for
want of a tool is a warn event (the "fallback" of doc 8.2, across machines).

**When a node goes away mid-job**: the stage it ran fails by name; what it had already
delivered and verified stays; the job is resumable from that stage (`viwo replay` semantics)
on the same or another node. Nothing half-written is ever taken as done: a file counts once
its hash was checked on the receiving node.

## 7. The dynamic arm on another machine

The `target` role is the piece with the most value for the least work: ViWo on the laptop,
the game on the gaming PC.

- The target node runs what today's dynamic arm runs locally (process list, dump, CPU profile,
  capture launch, runtime agents in a patched copy) and streams results to the store.
- Tools with their own remote mode are used as they are: Frida's `frida-server` and
  `-H host`, x64dbg's remote debugging, a gdb stub over TCP. ViWo starts both ends, opens
  nothing it does not close, and says the address and port it used.
- Tools that need the user's eyes (x64dbg, Cheat Engine, RenderDoc, Ghidra's GUI) open on the
  machine the user sits at when the tool supports attaching remotely, else on the target's own
  desktop; ViWo says which, and why.
- The once-per-game confirmation and every anti-cheat or online warning are shown to the user
  at the UI or CLI before anything starts on the target.
- A target node can be very small: it needs no workspace, no decoders and no UI.

## 8. Tools on another machine

- A `tools` node receives a tool run as: the tool's id, its arguments, the input files (by
  hash, fetched from the node that has them), and where the outputs go. It answers with the
  tool's lines as events and the output files.
- Behind the OS-layer interface this is one more process runner: "run on node X". Plugins and
  backends call `ctx.os.process.run` as today and do not know.
- Inputs are cached by hash on the tools node for the length of the job, so ten decoders over
  the same archive fetch it once.
- A tool that must see a whole folder (an engine exporter reading a game tree) either runs on
  the node that has the folder, or gets the folder mirrored first; the mirror is said, with
  its size, before it starts, and can be refused with `--on`.
- Windows-only tools need a Windows tools node; a Linux node says so instead of failing late.
  A tool pinned for both runs on either.
- Memory ceilings and child caps (doc 8.4) are per node and are enforced by the node that runs
  the tool.

## 9. Docker

One image, `viwo`, for every role; the role is an argument. Built from the repository's
`packaging/`, pinned base image by digest, Python 3.10, a non-root user, no build tools in the
final layer, a healthcheck on the node's status route.

```text
docker run --rm -p 8443:8443 \
  -v viwo-tools:/viwo/third_party \
  -v viwo-data:/viwo/viwo-data \
  -v /srv/games/Foo:/game:ro \
  -v /srv/viwo:/workspaces \
  viwo:1 node --roles store,tools,ui
```

- **Volumes**: `third_party/` (pinned tools, installed at first start as today, kept between
  runs), `viwo-data/` (logs, temp, the node's certificate and its paired tokens), the game
  read-only, the workspaces read-write. Nothing else is written; the root file system can be
  `--read-only` with a tmpfs for the temp folder.
- **Configuration**: the startup ini mounted as a file, every key also settable by
  environment (`VIWO_<SECTION>_<KEY>`), so a container needs no file at all for the common case.
- **Secrets**: the node token and a TLS key come from files (`/run/secrets/...`), never from
  the image and never from the command line. A key for a run still arrives per run.
- **Tools**: the Linux builds of the pinned set run in a Linux container. Windows-only tools
  do not; a Windows container is possible (decision 6) but heavy. An air-gapped host gets a
  **tool bundle**: `viwo tools export` on a connected machine writes the pinned downloads with
  their checksums, `viwo tools import` installs them without network.
- **What a container cannot be**: a `target` for the dynamic arm of a process on the host (a
  container sees its own processes; `--pid=host` and extra capabilities on Linux lift part of
  that and are named, never assumed), a place for GUI tools, a `guest-host` without the host's
  virtualisation devices passed in (`/dev/kvm`).
- **Compose**: a file in the repository that starts the common split on one machine (UI and
  control in one container, a store, two tools workers), so the multi-node path can be tried
  with one command and is what the tests of section 12 run.

```yaml
services:
  control:
    image: viwo:1
    command: node --roles ui,control
    ports: ["8443:8443"]
    volumes: ["data:/viwo/viwo-data"]
    secrets: [viwo_token]
  store:
    image: viwo:1
    command: node --roles store
    volumes: ["workspaces:/workspaces", "/srv/games:/games:ro", "tools:/viwo/third_party"]
    secrets: [viwo_token]
  tools:
    image: viwo:1
    command: node --roles tools
    deploy: { replicas: 2 }
    volumes: ["tools:/viwo/third_party"]
    secrets: [viwo_token]
volumes: { data: {}, workspaces: {}, tools: {} }
secrets: { viwo_token: { file: ./viwo_token } }
```

## 10. Docker Swarm

A swarm adds three things: nodes found by service name, secrets and configs handed out by the
cluster, and replicas of a role.

- **A stack file** with one service per role. `control` and `ui`: one replica, published
  through the routing mesh. `tools`: N replicas, the stage that scales (decode, unpack of many
  archives, analysis of many binaries). `store`: one replica per workspace volume. `target`:
  not a swarm service in most setups; a gaming PC joins as an ordinary ViWo node by address.
- **Service discovery**: the control node asks the swarm's DNS (`tasks.tools`) for the
  replicas of a role instead of reading `[nodes]`; each replica still answers what it is
  (section 4), so placement does not change.
- **Secrets and configs**: the pair token and the TLS material as swarm secrets, the startup
  ini as a swarm config. Rotating a secret is a rolling update of the service.
- **Placement**: constraints by label put roles where they belong
  (`node.labels.viwo.games == true` for the machine that has the library,
  `node.platform.os == windows` for Windows-only tools in a mixed swarm).
- **Work distribution**: the control node hands work items (one archive, one file to decode,
  one binary) to tools replicas and takes the results back; a replica that dies loses only
  its item, which goes to another. Items are idempotent because outputs are addressed by the
  hash of their input and the tool's pinned version.
- **Storage is the hard part.** A swarm has no shared volume of its own. Either the store is
  pinned to the node that has the disk (the simple, recommended start), or the workspace
  volume is network storage (NFS, SMB, a cluster file system) and every replica that writes
  it must go through the one `store` service that owns its lock. Tools replicas never write a
  workspace directly: they return files to the store, which collects them. That keeps the
  rule "one writer per workspace" (doc 4.3) true without a distributed lock.
- **Updates**: images are tagged by ViWo version. A rolling update finishes running items
  first (stop grace period longer than the item timeout); nodes of two minors work together
  during the roll (section 5, handshake).
- **Limits to state plainly**: no GUI tools, no dynamic arm on a machine outside the swarm
  unless it runs a node itself, no autoscaling (replicas are set by the user), overlay
  networks add latency to large transfers (publish the store in host mode when it matters).

The same images and the same role split would run under Kubernetes or Nomad; nothing above
depends on Swarm except the stack file and the DNS name used for discovery.

## 11. Decisions that are the owner's

1. **The server leaves localhost.** Today "a localhost-only server" is one of the README's
   engineering properties. Nodes need "listens where the ini says, authenticated and
   encrypted" as an option. Default stays localhost.
2. **Default trust model**: pinned self-signed certificates with a token (proposed), a
   user-supplied CA, or "bring your own tunnel" as the documented default.
3. **Does a node install tools by itself?** Today `auto_install` is on. On a headless node
   that means downloads at first start; the alternative is tool bundles only.
4. **Who may add a node?** Adding one hands it work and files. Proposed: only the control
   node's ini or an explicit `viwo node add` with the fingerprint shown once; no discovery
   unless `[nodes] discover = on`.
5. **Direct node-to-node data by default**, or always through control (simpler to reason
   about, slower)?
6. **Windows containers**: support them, or say "Windows-only tools need a Windows node
   outside Docker"?
7. **Scope of the first release**: the proposal is section 13's first three phases.

## 12. Proving it (what "done" means for each phase)

Every phase is proven the way the rest of ViWo is: property tests, the SQC checks, and each
feature shown once by the CLI and once in the UI.

- **In-process and loopback first**: two and three nodes as separate processes on one machine
  (different ports, different data folders) run the whole suite's pipeline tests through the
  node path. No container is needed for the tests; the Compose file is one more way to start
  the same thing.
- **Faults are tests**: a node killed mid-transfer, a link that drops and resumes, a wrong
  token, a changed certificate, a version mismatch, a full disk on the store, a tool missing
  on every node. Each must end in a named message and leave no half-written file.
- **The same answers**: an extraction split over three nodes gives the same workspace, byte
  for byte, and the same provenance as the one-machine run (the property the replay tests
  already check).
- **A new `sqc/23-nodes.md`** with the manual checks: add a node, see it in SYSTEM, run each
  arm across two real machines, pull the cable.
- **Speed is measured**, as the profiling rounds did: the one-machine case must not get
  slower, and each split gets its own before-and-after (LAN, Wi-Fi, a share against a store
  node).

## 13. Order of work

| Phase | What | Why this order | Size |
|-------|------|----------------|------|
| 0 | `allowed_hosts`, TLS on the UI port, tokens kept as they are | The UI is usable from anywhere; touches nothing else | small |
| 1 | `viwo node`, the status route, `[nodes]`, `viwo node list/add/check`, the version handshake, pairing; SYSTEM shows nodes | The frame everything else hangs on, with nothing running across it yet | medium |
| 2 | The `target` role for the dynamic arm (dump, profile, trace, hook, capture, attach through the tools' own remote modes) | The most wanted split: laptop here, game there | medium |
| 3 | The `tools` role: the remote process runner, file transfer by hash, the input cache | Heavy tools on another machine; the base for scaling out | medium |
| 4 | `node:path` through the pipeline, the `store` role, placement rules, resume after a lost node | The full split; the widest change | large |
| 5 | The image, the Compose file, the tool bundle | Containers are packaging once phases 1 to 4 exist | small |
| 6 | The Swarm stack: discovery by service name, replicas of `tools`, work items | Scaling out | medium |
| 7 | The isolation arm's `guest-host` role | It already speaks to guests remotely; last because it depends on nothing above being perfect | small |

Each phase ships by itself and leaves the one-machine case as it was.

## 14. What does not change

The plugin contract, the slot and backend model, the workspace layout, the run record (it
gains node names), the philosophy, the size caps, the pinned-tools rule, the "never silent"
rule, and the fact that a user who never types the word "node" never meets any of this.
