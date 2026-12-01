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
  default `ROCM_VERSION`; each asserts it was passed. `make
  version-scrub` regenerates the tables in `README.md` and
  `docs/reference/bake-variables.md`, and lint fails on drift.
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
  now v0.1.11, which still declares VLLM_VERSION=0.31.0 and has not
  been re-measured. The wheel is in every per-card index for anyone who
  asks for it by name.
- **LMCache has one role as of v0.5.8.** `lmcache_controller` and
  `lmcache.inprocess` are gone; the image runs `lmcache server` and
  nothing else. vLLM v0.34.0 also needs
  `"lmcache.mp.use_vmm_api": false` in any hand-written
  `--kv-transfer-config`, or it rejects the configuration at startup.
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
- **That credential is in `pass`, encrypted to a smartcard GPG key.**
  When the card is absent, `docker-credential-pass get` fails and every
  push is a 401 — see `docs/operations/troubleshooting.md`. Nothing an
  agent can fix; say so and stop.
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
  `make version-scrub` covers only the two version tables.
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

- **Two containers, one IPC namespace.** `lmcache` owns it, `vllm`
  joins with `ipc: service:lmcache`. `HSA_ENABLE_IPC_MODE_LEGACY=1` is
  what makes cross-container KV transfer work on this fleet; the
  compose file records what each value breaks.
- **`make serve-test` is the check that the cache is live**, not
  `/health`. LMCache can serve every request correctly and cache
  nothing, with no error anywhere. The test reads LMCache's own store
  and retrieve counts.
- **`VLLM_DEV_MODE=1` is required for an honest cache test.** Without
  it `/reset_prefix_cache` is absent, vLLM answers the second request
  from VRAM, and LMCache is never asked — which reads as "stored but
  served none".
- **A 16 GB card cannot fit the defaults.** vLLM's 0.90 utilisation
  plus 4 GB of graph capture leaves nothing for the KV cache with
  Qwen2.5-3B. Use `GPU_UTIL=0.70 VLLM_EXTRA_ARGS=--enforce-eager`.
  About 4 GB is also missing from vLLM's view of free memory at startup
  on both ROCm 10.1 and 10.2 — unexplained, and not from the LMCache
  container, the runtime, imports or the IPC setting.
- **`KV_TIER` selects the L2 adapter**: `cpu` (L1 only), `file`
  (LMCache's own filesystem adapter), and `nixl-native`,
  `nixl-dynamic`, `nixl-store` (NIXL's POSIX plugin through each of
  LMCache's three NIXL adapters). `nixl_store` is a fixed pool whose
  `file_size` defaults to one L1 page: sized wrong it fails every store
  with "Insufficient NIXL storage capacity" while L1 keeps working, so
  the stack looks healthy.

## Things that look like bugs and are not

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
