# Notes for agents working in this repo

Hard-won things that are not obvious from the code, and that have each
cost a wrong build, a wrong answer, or a wrong claim. Written for an
agent picking this repo up cold. Add to it when something bites.

The repo's own prose is the better reference for *why* a thing is the
way it is: the Dockerfiles, `rocm-bake.hcl` and `serving/*.yml` carry
long comments that record measurements, not intentions. Read the
comment next to the line before changing the line.

## Working agreements

- **Propose fleet commands, don't run them unasked.** `make push-*`,
  `make perf-*` and `make serve-*` occupy the whole fleet for minutes
  to hours and push to the registry. Print the command and stop, unless
  the user has asked for that specific run. Read-only inspection (curl
  against Zot, `--print`, `--call=check`, reading logs) needs no
  ceremony.
- **Never commit.** Write the message to
  `/tmp/<repo>-commit-msg.txt` and show the `git commit -s -S -F …`
  command. Commits are GPG-signed; never pass `--no-gpg-sign` or
  `--no-verify`.
- **Report what happened, not what was supposed to happen.** A build
  that exits 0 having exported to the wrong daemon is a failure; say
  so.

## The fleet

| Node | GPU | Role |
| --- | --- | --- |
| `snoc-strix` | gfx1151, Radeon 8060S, unified memory | registry (Zot), sccache, builder, 122 GB RAM |
| `snoc-think` (ssh: `snoc-thinkstation`) | gfx1201, RX 9070 XT, 16 GB VRAM | builder, 122 GB RAM |
| `snoc-gaming` | gfx1201 | builder |

`manifests/snoc.yml` is the source; `make list-nodes` prints it.

**`snoc-strix` is an APU and its split is a BIOS setting, not a fixed
property of the board.** It was 96 GB carved out as VRAM with 30 GB
left to the CPU. It is now almost all given to the CPU — 122 GB of
system RAM, 512 MB of dedicated VRAM — and the GPU allocates what it
needs from there through GTT, which `/sys/class/kfd` reports as about
61 GiB available to the device. Check it rather than assume it:

```sh
free -g                               # what the CPU has
rocm-smi --showmeminfo vram           # what is dedicated (small now)
```

That change is recent, so **anything in this repo that reasons from
"snoc-strix has 30 GB" is describing a machine that no longer
exists** — including the measurements behind `MEM_RESERVE_GB` in
`Dockerfile.vllm` and the Triton note about dying at 32 jobs. Those
numbers were real when taken and are still a safe lower bound; they
are no longer a description of this node.

The old asymmetry note said the node with the big GPU had the small
RAM. That is no longer true, and nothing should be scheduled on the
assumption that it is.

**`gpu_node` is `snoc-think`, not `snoc-strix`.** `make gpu-test` and
the serving targets land there by default. `snoc-gaming` has a gfx1201
and no `gpu` capability, so it gets no GPU work.

**`link_mbps` in the manifest is MB/s — bytes, despite the name.**
3000 on the store host, 106 for `snoc-think`, 19 for `snoc-gaming`,
re-measured 2026-11-27. The older 90 and 3.7 still turn up in prose;
3.7 was five times pessimistic and is why export-heavy targets used to
avoid `snoc-gaming`.

## Builds

- **`rocm-bake.hcl` is the only source of versions.** No Dockerfile may
  default a `_REF` or `_VERSION` arg; each declares it bare and
  asserts in global scope, with `ARG X_REQUIRED="${X:?…}"`, that it
  was passed, and `check-contracts.py` fails on a default or a missing
  assert. Bake passes every one, so a literal default was never read,
  which is how they drifted. `GIT_REF` and `VCS_REF` are the two
  exceptions, optional by design. `make
  version-scrub` regenerates the tables in `README.md`,
  `docs/reference/bake-variables.md` and
  `docs/reference/build-targets.md`, and lint fails on drift.
- **`PUBLISHED_INPUTS=1` changes what a build reads.** Targets then
  take their inputs as registry refs by tag rather than as bake
  targets, so a changed Dockerfile upstream is *not* rebuilt — the tag
  is the same and the old image is pulled. `make perf-*` runs this way.
  After changing a base image, rebuild and push it explicitly
  (`make push-rocm-runtime`, `push-base`) or the measured run will
  silently use the old one.
- **Memory, not cores, bounds the compiles.** Each Dockerfile derives
  `MAX_JOBS` from `MemAvailable` through one script,
  `docker/max-jobs.sh <per_job_gb> [reserve_gb] [ceiling]`;
  `check-contracts.py` fails if a Dockerfile grows its own copy of the
  arithmetic. The reserve exists because about 10 GB of a HIP compile
  arrives in one burst whatever the job count, and it is capped at a
  quarter of the node so a small one is not priced out. The ceiling
  exists because the reserve is subtractive: a big enough machine still
  talks itself into an untested count. A 30 GB node has hung on this,
  and so did a 48-core 91 GB runner at 45 jobs; neither was OOM-killed,
  both thrashed until reset.
- **`pytorch` is built from `pytorch-wheel`, not beside it.** It takes
  its torch as a context from that target rather than compiling its
  own. `lmcache`, `mori` and `vllm` are still sibling pairs with their
  `-wheel` targets, two stages over one Dockerfile with the same
  inputs. Prose that calls `pytorch`/`pytorch-wheel` siblings is old.
- **The vLLM image installs the MORI client.** `vllm` and `vllm-wheel`
  take `mori-wheel` as an input and `Dockerfile.vllm` asserts the
  connector imports, so `mori-wheel` is in the `serving` group. The
  `mori` image, the pool itself, is still in no serving group and
  needs `make push-mori`.
- **`atom` is published and deliberately not installed.**
  `EXCLUDED_FROM_EXTRA` in `wheelindex.py` keeps it out of the
  `rocm-torch` pins: with the plugin armed, vLLM 0.34.0 against ATOM
  v0.1.10 dies in platform detection (measured 2026-11-27). The pin is
  now v0.1.12, which still declares VLLM_VERSION=0.31.0 and has not
  been re-measured. The wheel is in every per-card index for anyone who
  asks for it by name.
- **LMCache has one role as of v0.5.8.** `lmcache_controller` and
  `lmcache.inprocess` are gone; the image runs `lmcache server` and
  nothing else. Its request transport is gRPC only as of v0.6.0, which
  removed ZMQ (v0.5.9 had made gRPC the default). `--transport` still
  exists with `grpc` as its one choice, so the compose files' explicit
  `--transport grpc` still parses; the connector now reads `tcp://` and
  a bare `host:port` as gRPC too. `pyzmq` is still a dependency: the
  NIXL and Mooncake handshakes use it. On vLLM v0.34.0, and on the CPU
  lane at any version, a hand-written `--kv-transfer-config` still
  needs `"lmcache.mp.use_vmm_api": false` or the configuration is
  rejected at startup; see Serving for the ROCm lane.
- **Wheel images are `FROM scratch`.** They carry `/wheels` and, for
  `nixl-wheel`, `/nixl-dev`. They have no shell: inspect them by
  `COPY --from=` or by bind-mounting into another stage.
- **MORI without `BUILD_UMBP=ON` builds, imports, and is useless.**
  Upstream defaults it off, and with it off the wheel simply has no
  `mori/umbp_master` and no `mori/umbp_standalone_server` — the two
  processes the `mori` image exists to run. Nothing else notices.
  `Dockerfile.mori` unpacks the wheel and asserts both are there.
- **MORI's job count is `PYTHON_CPU_COUNT`, not `MAX_JOBS`.** Its
  `setup.py` runs `cmake --build . -j {os.cpu_count()}`, so the count
  is baked into the argument before `MAX_JOBS` or
  `CMAKE_BUILD_PARALLEL_LEVEL` could be read. Python 3.13's
  `PYTHON_CPU_COUNT` changes what `os.cpu_count()` returns and is the
  only lever that reaches it.
- **A binary that links ROCm's `rocm_sysdeps` libraries will not
  load.** `/opt/rocm/lib/rocm_sysdeps/lib` is on no loader path in our
  base — no `ld.so.conf.d` entry, not in `LD_LIBRARY_PATH`, invisible
  to `ldconfig`. ROCm's own libraries reach it through `$ORIGIN`
  RPATHs; anything built outside the ROCm tree does not. Naming
  `rocm_sysdeps` in `CMAKE_PREFIX_PATH` is what causes it, because
  `find_package` then resolves zlib and libnuma to ROCm's renamed
  copies. `Dockerfile.mori` adds the `ld.so.conf.d` entry in both its
  stages; adding the whole directory is safe because 36 of its 37
  sonames carry a `librocm_sysdeps_` prefix and the odd one,
  `libiberty.so.0`, has no system counterpart here.
- **UMBP is one medium per node, and tiering needs RDMA we do not
  have.** It is not LMCache's L1/L2: a node serves DRAM *or* SSD, and
  setting `UMBP_SSD_ENABLED` without `UMBP_DISTRIBUTED_MEDIUM` is
  refused at startup. More than one medium means a master plus
  per-medium nodes, and that path demands `UMBP_IO_ENGINE_HOST` and
  then dies with "no active RDMA device on this host". Forcing
  `MORI_DISABLE_AUTO_XGMI=0` makes the node hang silently instead --
  running, no socket, no log. A single DRAM node is the whole of what
  this fleet supports. Do not spend an afternoon on the SSD tier.
- **Nothing is missing from the MORI wheel.** Both SSD paths are
  compiled in: node-local `SSDTier` (`UMBP_SSD_BACKEND` =
  posix|io_uring|spdk) and `PeerSsdManager`, the *distributed* SSD
  (`UMBP_DISTRIBUTED_MEDIUM=SSD`, backends file|spdk|spdk_proxy).
  Distributed SSD is a node that serves storage to the pool, not a
  local spill tier, which is why it needs mori.io and then RDMA. We
  deliberately do not build `BUILD_UMBP_SPDK` -- those backends want
  the NVMe on vfio-pci.
- **A bare `UMBPConfig()` already has the SSD tier on, and it still
  writes nothing.** `ssd.enabled=True`, backend `file`, dir
  `/tmp/umbp_ssd`. But the client comes up in
  `UMBPDeploymentMode.Distributed` whatever you set `role` or
  `force_ssd_copy_on_write` to, and DRAM evicts by dropping: 320 MiB
  through a 64 MiB tier gave 40/40 puts accepted, 0 files on disk, 0
  of the oldest 8 keys surviving -- verified by scanning the whole
  container filesystem, not just the directory, so it is dropped
  rather than written elsewhere. vLLM cannot help -- its embedded
  runtime configures only DRAM and never reads
  `UMBPConfig.from_environment`.
- **`/tmp` is tmpfs on snoc-thinkstation (64 GB).** UMBP's default
  `storage_dir` is `/tmp/umbp_ssd`, so an SSD tier left at its default
  on that node is RAM pretending to be disk. The same trap applies to
  anything else here that defaults into `/tmp`: check `mount`, not the
  path's name.
- **A KV cache backend holds the dead engine's VRAM -- both of
  them.** Killing the vLLM container does not hand its registered KV
  allocations back: 8.8-9.1 GiB of a 15.92 GiB card still held 20s
  later, measured for LMCache and MORI alike on 2026-11-26, freed
  only by restarting the cache process. A restarted engine then fails
  on "Free memory on device cuda:0 ... is less than desired GPU
  memory utilization" unless it asks for well under half the card --
  Qwen2.5-3B at 0.60 utilisation does not fit on a 16 GB card for
  this reason. Leave headroom, or restart the cache in the loop. It
  is not a reason to prefer either backend: the two measure the
  same.
- **`VLLM_DEV_MODE` is this repo's name; vLLM reads
  `VLLM_SERVER_DEV_MODE`.** The compose files map one to the other.
  Set the compose name on a container started by hand and
  `/reset_prefix_cache` is a 404, which is the likeliest explanation
  of the 404 recorded during the MORI measurements of 2026-11-26 —
  that harness did not go through compose. The endpoint does exist on
  vLLM 0.34.0: `cpu-test.sh` fails outright on a 404 and the CPU lane
  is green on it daily. The cause of that one 404 was never re-run, so
  treat this as inference. Without the reset, a "store then re-ask the
  same engine" test measures VRAM; the fallback is to restart the
  engine against a surviving pool and read the connector's
  `operation="load"` counters.
- **A `manylinux` tag does not cover those libraries.**
  `auditwheel-rocm.sh` excludes every ROCm-only soname from the policy
  calculation as well as from vendoring, so a wheel can be
  `manylinux_2_39` and still need `librocm_sysdeps_z.so.1`.
- **MORI builds on RDNA even though upstream does not claim it.**
  Measured 2026-11-26 on snoc-think: gfx950 and gfx1201 both produce a
  wheel with 13 extensions, one offload bundle for the arch asked for,
  and both UMBP binaries resolving. Only one or two of the 140 compile
  requests are HIP, so there is very little arch-specific code to go
  wrong. **This is a build result, not a runtime one.** What has run
  on a card is narrow: on gfx1201, `make mori-serve-test` and one vLLM
  round trip in which a second engine loaded back 80 blocks the first
  had stored. The kernels and the EP paths have not been executed
  anywhere here, upstream still lists only MI300-class hardware, and
  its RDMA paths want an IBGDA NIC this fleet lacks. No build gate is
  needed; do not read that as support.

## The registry (Zot, on snoc-strix)

- **Anonymous read, authenticated write.** `GET /v2/_catalog` works
  from anywhere on the tailnet; a push needs the `ci` credential.
- **That credential is in `pass`, encrypted to a GPG key whose
  passphrase is entered at a terminal.** There is no smartcard. A
  shell with no TTY — an agent's, a cron job's — gives pinentry nowhere
  to prompt, so `docker-credential-pass get` fails with "gpg: public
  key decryption failed: No such file or directory" and the push is a
  401, or dies at the cache export after the whole compile has
  succeeded (2026-12-08; buildx still recorded the build as Completed).
  See `docs/operations/troubleshooting.md`. An agent cannot push: print
  the command for the user to run in their own terminal and stop.
- **With a remote builder, the *client* supplies push credentials.**
  snoc-think can reach the registry perfectly well and still cannot
  push, because buildx forwards auth from the machine driving the
  build.
- **`make serve-load` is the way round it.** It builds `vllm` and
  `lmcache` straight into `GPU_HOST`'s docker daemon with `--load`, as
  `emu-load` and `cpu-load` already do for their lanes. Serve what it
  loads with `PULL_POLICY=never`, or compose's `pull_policy: always`
  pulls the registry's older image over the top and reports nothing.

## Public wheels (GitHub releases + gh-pages)

- **A published release asset is never replaced or deleted.** Each
  build is its own release, `wheels-<rocm>-<arch>-<YYYYMMDD>`.
  `wheelpublish.sh` uploads nothing when the wheels match the newest
  release and refuses a tag that holds different ones; do not reach
  for `--clobber` or `gh release delete-asset` to get past it. People
  install from those URLs by hash.
- **gh-pages has no history.** `docs.yml` force-pushes an orphan
  commit on every deploy, so nothing can be recovered from that
  branch, and a deploy racing a publish discards it silently. The
  releases are the record: each carries a `manifest.json`, and
  `make wheels-reindex` rebuilds every index page from them.
- **`wheels-publish`, `wheels-reindex`, `emu-publish` and
  `cpu-publish` write to the public site.** Same agreement as the
  fleet commands: propose, or run the `-dry` form.
- **The nightly is one architecture; only the weekly is all four.**
  Monday to Saturday builds `NIGHTLY_ARCHES`, a repository variable
  currently `gfx1201`, and skips when `main` has not moved. Sunday
  builds every architecture regardless and publishes. "One bake per
  architecture each night" is the description that keeps coming back
  and is wrong.
- **`data/wheels/index.json` has two readers.** `wheelsite.py` writes
  it; `wheels-probe.yml` reads `arch`, `rocm`, `path` and `alias`, and
  the install selector on the docs site (`docs/javascripts/wheels.js`)
  reads `builds`, `metapackages`, `python` and `versions` as well.
  Change the shape and check both.
- **The documented pip command fails under uv.** uv gives
  `--extra-index-url` priority and takes a name from the first index
  that has it, so it looks for `amd-aiter` on PyPI and reports the set
  unsatisfiable. `--default-index https://pypi.org/simple --index
  <ours>` resolves; a `pyproject.toml` also needs
  `tool.uv.environments` limited to Linux x86-64. Measured with uv
  0.13.10 on 2026-11-30.
- **A bare `rocm-torch` installs nothing and exits 0.** Every pin sits
  behind the `device-<arch>` extra. Omit it, or name another card's,
  and pip installs a 1.6 kB metapackage, with only a warning in the
  second case.
- **The weekly is a cron string compared in two places.**
  `nightly.yml` decides it is Sunday by matching
  `github.event.schedule` against the literal `'17 2 * * 0'`. Change
  the schedule and the comparison together, or the weekly silently
  becomes a nightly: one architecture, nothing published.

- **The VM lane has no cron; the weekly starts it.** The last job of
  `nightly.yml` dispatches `vm.yml` with `publish=true` once every
  publish leg has succeeded, and waits for nothing. A weekly that does
  not publish, because a leg failed or it was dispatched with push
  off, starts no VM run, and the lane's page and badge do not move
  that week. The badge reads `vm.yml` runs on `main` only: a
  pull-request run of the lane does not change it, and a hand dispatch
  on `main` does. `publish=true` is honoured on the default branch and
  ignored anywhere else.
- **A VM run's times belong to the runner it drew.** The same wheels
  took 27 minutes on a hosted EPYC 9V45 and 50 on a Xeon 8573C
  (2026-12-17). The VM Runs page names the runner in every row and
  under every bar group; read a run that doubled against that before reading
  it as a regression. Summaries published before the runner was kept
  show a dash.

- **A CodeBuild runner is requested once, by a webhook, and the
  account takes one queued build.** GitHub sends
  `workflow_job.queued` once per job; CodeBuild answers it by starting
  a build. With one build running and one queued, every further
  request is refused outright — *"Cannot have more than 1 builds in
  queue for the account"* — and never retried, so that job waits for a
  runner that is not coming until GitHub gives up, about fifteen
  hours later, holding its concurrency group.
  **`strategy.max-parallel` does not help**: it limits how many legs
  run, not how many are announced, and all four webhooks go out under
  it. Only `needs` delays the announcement. That is why the weekly's
  architectures are a chain of jobs in `nightly.yml` calling
  `nightly-build.yml`, not a matrix, and why `check-contracts.py`
  asserts the chain matches `ARCHES`. A matrix is still right for jobs
  on `instance-size:small`, whose quota is thirty.

## The docs site

- **`mkdocs build --site-dir` empties the directory first.** A local
  preview that overlays `data/` from `gh-pages` loses it on every
  rebuild; extract it again afterwards and re-run `wheelsite.py` if
  the wheel pages are under test. `docs.yml` preserves `data/` for the
  real deploy.
- **Counts in prose go stale and nothing checks them.** Targets,
  groups, variables and Dockerfiles were each written down in several
  places with different numbers. Take them from
  `docker buildx bake -f rocm-bake.hcl --print`, `grep -c` on the bake
  file and `ls docker/Dockerfile.*`, or leave the number out.
  `make version-scrub` covers the two version tables and, on
  `docs/reference/build-targets.md`, everything between a pair of
  `BUILD_*` markers: the tag table, the resolved tags, the groups
  table, the Dockerfile table and the lifecycle diagram. Everything
  else is still by hand.
- **The Image Sizes page is published by hand, one file per
  architecture.** `make image-publish PUSH=1` from a fleet node reads
  Zot for `IMAGE_ARCH` and writes `data/images/<arch>.json` plus an
  `index.json` the page's selector reads; `make arches-image-publish`
  does every architecture. It used to be a single `data/images.json`
  that each run overwrote, so publishing four in turn showed the last.
  That file is still on `gh-pages` and is read only when there is no
  index. No workflow does any of this.
- **That page can only be as current as Zot, and Zot lags the AWS
  lane.** The weekly publishes to ECR, not Zot. On 2026-11-30 Zot's
  newest gfx1250 `vllm` was v0.33.0 on ROCm 10.1, three weeks after
  the pins moved, because the fleet had not pushed that architecture
  since.
- **Push time cannot order `rocm-runtime` or `base` tags.** Both carry
  `SOURCE_DATE_EPOCH` as their timestamp, so every tag of theirs
  reports the same instant. `imagesizes.py` breaks the tie on the
  numbers in the tag; before it did, the first tag listed won and the
  page showed `rocm-runtime:10.1.0-full` beside a `pytorch` built on
  10.2. Anything else that picks "newest" by created time has the same
  trap. A repo never built for the architecture still falls back to a
  `noarch` tag, which is how `runtime:2.14.1` appears on a gfx1250
  page.
- **The VM Runs page is drawn by the site, from data a docs deploy
  does not write.** `vmsite.py` writes `data/vm/index.json` and
  `docs/javascripts/vm.js` reads it; the stage names, titles and
  colours are in both. Change one and check the other. A published VM
  run rewrites that file and a docs deploy only preserves it, so a
  change to its shape reaches the site at the next published run, not
  at the merge. Until `index.json` exists `vm.js` reads `runs.json`
  and each run's `summary.json`, with the runner's name unshortened.
- **A section title in the sidebar is a link only if its first page is
  `index.md`.** Otherwise the theme draws it as a lighter label.
  `docs/stylesheets/extra.css` evens out the colour; it does not make
  the title clickable.

## Make macros

- **The `bake` macro's recipe starts with `@echo … ; \`.** A shell
  variable written *before* `$(call bake,…)` therefore attaches to that
  first command and never reaches `docker buildx bake`. This produced a
  `--load` that exported to the local daemon while claiming to target a
  remote host, and exited 0. Pass environment through the macro's
  fourth argument instead:

      $(call bake,vllm lmcache,--load,,DOCKER_HOST=ssh://$(GPU_HOST))

- **`make -n` runs any recipe line that mentions `$(MAKE)`.** That is
  GNU make's rule, and the `*-publish` recipes are one logical line
  each with a `$(MAKE)` in the middle, so `make -n image-publish` is
  not a dry run: it ran `ghpages.sh`, wrote into `dist/gh-pages` and
  committed there (2026-11-30; nothing was pushed, because `PUSH` was
  unset). Read the recipe instead, or use the target's own `-dry` form
  where it has one.
- **Recipes that end in `rm -rf` hide the exit status of what came
  before.** `wheel-index-check` cannot fail for this reason, which is
  how a wheel index that could not be installed shipped unnoticed.
  Check such a target by hand before trusting a green run.

## Serving

- **Two containers, three shared namespaces: IPC, network and PID.**
  `lmcache` owns them; `vllm` joins each with `service:lmcache`, which
  is why port 8000 is published from the `lmcache` service. The IPC
  namespace is for `/dev/shm`. The network and PID namespaces are what
  dma-buf HIP IPC (`HSA_IPC_LEGACY=0`) needs; the default, legacy IPC,
  needs neither, and they are shared so that 0 can be selected. A
  consequence: `lmcache`'s server is PID 1 for both, so when it exits
  the kernel kills vLLM as well.
- **`HSA_ENABLE_IPC_MODE_LEGACY=1` is the default because dma-buf IPC
  fails under concurrency, not because the fleet cannot run it.** Two
  findings from 2026-12-03, and the first alone is misleading. First:
  with 0 the exporter serves each buffer's fd over an abstract AF_UNIX
  socket named `hsa<pid>`, an abstract socket is scoped to the network
  namespace, and an importer in another one gets "invalid device
  pointer". Legacy mode uses a KFD handle and no socket, so it works in
  any arrangement — which made it look like a hardware requirement,
  because every earlier test varied the IPC and PID namespaces and
  never the network. With the network namespace shared, 0 passes every
  serial test on gfx1201 and gfx1151. Second: asked for six cached
  prefixes at once, 0 returned HTTP 500 for 17 of 60 requests and 1 for
  none of 60, with `USE_VMM_API` either way. Each failure is LMCache's
  `Retrieve` in `Event.from_ipc_handle`, `hipErrorInvalidValue`. The
  cause is a ROCR bug: with dma-buf IPC a process can attach a given
  HIP event only once. vLLM batches two requests into one step, they
  share an event, LMCache imports it twice, and the second import's GPU
  VA map of the same buffer object is refused
  (`DRM_AMDGPU_GEM_VA MAP failed: -22`). It reproduces with two
  containers and `torch.cuda.Event.from_ipc_handle` called twice, no
  LMCache or vLLM involved. The socket layer is not at fault — do not
  spend time there; a bpftrace of both sides shows it succeeding.
  `USE_VMM_API` defaults to true and is unaffected. The tables are at
  `x-hip-ipc` in `serving/docker-compose.yml`. Do not flip the default
  on a green serial run: `make serve-test` now fires concurrent
  requests for exactly this reason.
- **The PID namespace is shared because that socket is named by PID
  alone.** In one network namespace, two exporters from separate PID
  namespaces can ask for the same `hsa<pid>` and the second fails to
  bind. Only matters with `HSA_IPC_LEGACY=0`.
- **Review the compose IPC settings when a ROCm release carries two
  upstream fixes.** Both were open pull requests on
  `ROCm/rocm-systems` on 2026-12-03, and each one retires a workaround
  in `serving/docker-compose.yml`:
  - **#15843** "reuse repeated IPC signal attachments", fixing issue
    #15818. This is the concurrency bug above. With it,
    `HSA_IPC_LEGACY` can default to `0`. Check by starting the stack
    with `HSA_IPC_LEGACY=0 VLLM_DEV_MODE=1` and running
    `make serve-test` several times: the "6 concurrent cached
    requests" line is the one that failed 4 runs in 4 without the fix.
  - **#16885** "fix IPC socket name collision across pid namespaces".
    With it the socket is no longer named by PID, so
    `pid: service:lmcache` on the `vllm` service can go, and with it
    the side effect that `lmcache` exiting kills vLLM.

  Neither removes the need for the shared network namespace:
  dma-buf IPC still hands fds over an abstract socket. A merged pull
  request is not a shipped one — on a ROCm bump, check that the
  release actually contains each (the bump's `libhsa-runtime64`
  against the merge commit), then re-measure before changing a
  default. #17336 (authenticate socket peers by uid) is worth reading
  at the same time: it could refuse the import if the two containers
  ever run as different users.
- **Splitting the network namespace under `HSA_IPC_LEGACY=0` fails
  quietly with VMM on.** With
  `USE_VMM_API=false` the LMCache server dies in `register_kv_caches`
  and vLLM times out after 300 s, which at least stops. With `true`
  the KV cache registers, because it travels by fd over `/dev/shm`,
  and then every store fails in `Event.from_ipc_handle` with
  `hipErrorInvalidValue`: `/health` is green and nothing is cached. VMM
  moves the memory off HIP IPC; `lmcache_driven`'s events still use it.
- **"invalid device context" is a PID collision, not a namespace
  fault.** HIP refuses a memory handle whose owner PID equals the
  caller's. Two containers with separate PID namespaces can both be
  PID 1, and a hand-made two-container test that `exec`s python in each
  hits it every time. "invalid device pointer" is the namespace one.
  The stack is clear because the two share a PID namespace; before
  they did, it was clear only because vLLM's EngineCore happened not
  to be PID 1.
- **VMM needs `rocm-bindings-hip` in both images and vLLM #67577.**
  The LMCache image has the package from `requirements/rocm_core.txt`;
  the vLLM image installs LMCache `--no-deps`, so `Dockerfile.vllm`
  names it. vLLM v0.34.0 refuses the fd-exporting connector on ROCm at
  startup; v0.34.1rc0 was the first tag that did not, and v0.35.0 is
  the first stable release with the fix, which is where `VLLM_REF`
  sits.
- **`/reset_prefix_cache` answers 200 when it has refused.** vLLM will
  not reset while any KV block is in use and says so only in its log
  ("Failed to reset prefix cache because some blocks (N) are not freed
  yet"). `serve-test.sh` waits for `vllm:kv_cache_usage_perc` to reach
  0 before resetting; before it did, a first run after startup on
  snoc-strix could read "stored blocks but served none back" while the
  stack was fine.
- **snoc-strix is a noisy place to time a prefill.** It is also the
  registry, the sccache store and a host for other people's
  containers. On 2026-12-03 about one `serve-test` run in twelve missed
  the 15% threshold there with a warm prefill of 0.2-0.6 s against the
  usual 0.08 s, in bursts, and identically with the old IPC paths and
  the new — so it is the host, not the configuration. snoc-think gave
  ten of ten at 0.060-0.071 s. Re-run before reading a single failure
  on snoc-strix as a regression.
- **`make serve-test` is the check that the cache is live**, not
  `/health`. LMCache can serve every request correctly and cache
  nothing, with no error anywhere. The test reads LMCache's own store
  and retrieve counts.
- **`VLLM_DEV_MODE=1` is required for an honest cache test.** Without
  it `/reset_prefix_cache` is absent, vLLM answers the second request
  from VRAM, and LMCache is never asked — which reads as "stored but
  served none".
- **The "missing 4 GB" was RCCL, and a 16 GB card now fits the
  defaults.** vLLM creates seven RCCL communicators even on one GPU,
  and RCCL 2.32.3 gives each a 512 MiB point-to-point proxy buffer at
  init: 3.66 GiB gone before vLLM measures free memory. The compose
  file sets `NCCL_MAX_P2P_NCHANNELS=1`, which takes free memory at
  startup on snoc-think from 11.91 to 15.36 GiB and the KV cache from
  1.69 to 5.13 GiB (measured 2026-12-30, vLLM v0.36.0). Run vLLM
  outside compose and you lose it. Raise it for pipeline parallelism.
  The old advice, `GPU_UTIL=0.70 VLLM_EXTRA_ARGS=--enforce-eager`, now
  costs a third of the KV cache: with the extensible (VMM) KV cache,
  vLLM sizes KV from what is free after warmup less a fixed 2 GiB ROCm
  margin, so 0.90, 0.95 and 1.0 give the same cache and only a cap
  below that point binds. Graph capture shows ~4 GiB to HIP, of which
  3.6 GiB is HIP counting each small allocation as at least 2 MiB;
  vLLM adds it back from sysfs `mem_info_vram_used`. snoc-strix is
  unified memory and still wants an explicit cap.
- **`KV_TIER` selects the L2 adapter**: `cpu` (L1 only), `file`
  (LMCache's own filesystem adapter), and `nixl-native`,
  `nixl-dynamic`, `nixl-store` (NIXL's POSIX plugin through each of
  LMCache's three NIXL adapters). `nixl_store` is a fixed pool whose
  `file_size` defaults to one L1 page: sized wrong it fails every store
  with "Insufficient NIXL storage capacity" while L1 keeps working, so
  the stack looks healthy.
- **`nixl-store` does not survive a restart; the other three L2
  adapters do.** Measured 2026-12-03 on snoc-think with six
  5,500-token prompts: after both containers were restarted on the
  same store, `nixl-native`, `nixl-dynamic` and `file` served all 126
  chunks from L2, and `nixl-store` served none and recomputed
  everything, its 256 pool files still on disk. Its pool is scratch
  space, not a persistent tier.
- **L2 is fed through L1, so a small L1 loses blocks whatever the L2
  adapter is.** A store lands in L1 first and eviction to L2 is
  asynchronous. With `L1_SIZE_GB=1` and 14 prompts (2.6 GB of KV) only
  197 of 294 chunks reached disk and 3 to 5 prompts were served from
  cache on re-read, identically for all four adapters; at 2 GB every
  chunk reached disk and 10 of 14 were served; at 4 GB all 14. The
  only sign is "Failed to batched allocate N memory blocks" at WARNING
  in the LMCache log — answers stay correct and nothing errors. Size L1
  for the KV in flight, not for what L2 can hold.
- **An answer that differs from the cold run is not evidence of a bad
  cache read.** About one short answer in six changes when the prefix
  comes from any cache, and it changes identically when vLLM's own
  prefix cache serves it with LMCache untouched. It is the numerics of
  computing only the suffix. Compare a cached read with another cached
  read, not with cold.

## Things that look like bugs and are not

- **A green CPU lane with a "serving test skipped" warning did not
  serve anything.** `cpu.yml` runs the serving step only on a hosted
  runner with AVX-512, because without it the stack cannot start
  inside the job's hour. The sampler's kernels are JIT-compiled by
  triton-cpu during warmup, their IR is written in 1024-element
  vectors, and LLVM's code generation for one of them took 0.1 s with
  AVX-512 in the target and 444.6 s with it masked — same machine, same
  IR, measured 2026-12-03. A compile taking four thousand times longer
  on a slower instruction set is not what anyone expects, which is why
  it is written down. Runners are a mix, so the same commit passes in
  139 s or times out at 40 minutes depending on the draw. Re-run the
  job to get another runner; do not raise the timeout. The numbers and
  the stack are on the serving step in the workflow.
- **`import_utils.py:417` tracebacks in the vLLM log.** vLLM probes for
  `nixl_ep` (a CUDA module), fails, warns and continues.
- **Images dated "3 years ago".** `SOURCE_DATE_EPOCH` pins the created
  timestamp for reproducibility.
- **`make version-check` saying a pin is *ahead* of upstream.** It
  compares against the newest tag that passes the strict semver
  filter, and that filter drops release candidates on purpose
  (LMCache and aiter flag theirs as full releases). So a pin
  deliberately on an rc outranks the newest release and reads as
  "ahead". Known limitation, written up at the end of `status_of()`
  in `versioncheck.py`; `--bump` does not move an "ahead" row.
- **`base-cache:latest-<arch>-ref: not found`.** The frozen cache tier
  does not exist for that arch yet; the build carries on.
- **`no lookup ipc key` in the LMCache log.** Normal for the first
  lookup of a session. It is only the LMCache#4419 signature when it is
  *all* you ever see, with no stores.

## ROCm 10.2 specifics

- **LLVM's `libgomp.so` alias is on clang's search path.** 10.2 moved
  the runtime libraries into `llvm/lib/x86_64-unknown-linux-gnu`, which
  clang searches implicitly, and that directory has a `libgomp.so` that
  is really `libomp`. A GCC link that includes HIP objects picks it up,
  and the result needs `libomp.so` at run time. `rocm-prune.sh` removes
  the alias; the toolchain check in `Dockerfile.rocm-runtime` fails the
  build if it returns.
- **Package names carry the version**: `amdrocm-core-sdk10.2-gfx1201`.
  `rocm-prune.sh` matches on the `-gfxNNNN` suffix, so it is
  version-agnostic — but check that a new ROCm still ships packages for
  an architecture before assuming it builds.
