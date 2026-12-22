# rocm-bake

[![VM lane: the gfx1250 wheels on an emulated GPU](https://github.com/sbates130272/rocm-bake/actions/workflows/vm.yml/badge.svg?branch=main)](https://github.com/sbates130272/rocm-bake/actions/workflows/vm.yml?query=branch%3Amain)

Reproducible builds of PyTorch, torchvision, Triton, AITER, ATOM, CuPy,
NIXL, MORI, vLLM and LMCache against ROCm, and the public pip indexes
those builds are installed from.

The same build runs in two places. A three-node BuildKit fleet publishes
every artifact to a local OCI registry, and is where the measuring and
the GPU testing happen. AWS CodeBuild builds every night, and on Sunday
builds all four architectures and publishes the wheels.

Plus two lanes that are not tied to ROCm at all, so the serving path
can be exercised on any machine: an arch-free vLLM that serves from a
captured latency profile instead of a GPU, and a CPU build of vLLM and
LMCache that serves real tokens from a small model.

**Full documentation: <https://sbates130272.github.io/rocm-bake/>**

## Install the wheels

Every architecture has a pip index, and a `rocm-torch` metapackage
that pins the set built together:

```bash
pip install \
  --index-url https://sbates130272.github.io/rocm-bake/data/wheels/gfx950/ \
  --extra-index-url https://pypi.org/simple \
  "rocm-torch[device-gfx950]"
```

Substitute `gfx1201`, `gfx1151`, `gfx1250` or `gfx942` for another card. It needs
the matching ROCm on the host and Python 3.14. uv wants the two index
flags the other way round; [Install Wheels][wheels] has a selector that
writes the command for your card, ROCm version and installer, and
[the index page][whl] lists every version each index holds.

[wheels]: https://sbates130272.github.io/rocm-bake/wheels/
[whl]: https://sbates130272.github.io/rocm-bake/data/wheels/

## Live Reports

Three lanes publish measurements continuously, to the `gh-pages` branch.
They are **not** comparable with each other.

| | What it measures | Published | Older runs |
| --- | --- | --- | --- |
| **[Fleet runs][perf]** | Every wheel across all three SNOC nodes at once, instrumented — CPU, compiler-cache and registry traffic sampled throughout | on demand, from a build node | interactive chart, selector over every run |
| **[Nightly builds][nightly]** | A warm bake on AWS CodeBuild, published to ECR: one architecture Monday to Saturday, all four on Sunday — phase wall clock and cache errors | 02:17 UTC, from CI | table of every run |
| **[VM runs][vm]** | The published `gfx1250` wheels, installed with pip into a QEMU guest and serving a model on an emulated GPU — which stages pass, startup, decode rate and a cached prefill, with the runner each run drew | weekly, from CI, when the wheels are published | table of every run, a chart per metric |

A fleet run is a parallel build across three nodes sharing a compiler
cache; a nightly is sequential bakes on one rented machine. Both keep
every run published, each behind a `<stamp>/` permalink — but only the
fleet page has the sampled chart, because a rented machine has nothing
to sample; the nightly page plots its wall clock per night and no more.
A VM run times an emulator on a hosted runner and measures no card: it
is there to show a stage that stopped passing or a time that moved
between two builds of the wheels.
Details: [Live reports][reports].

For fleet runs, `make perf-serve` is the same chart on `:8090` for a
run that is still going, regenerating every 30 s; `make perf-publish
PUSH=1` is what puts it on the web. It binds every interface by
default — `PERF_BIND=` narrows it, `make perf-serve-stop` ends it.

[perf]: https://sbates130272.github.io/rocm-bake/data/perf/
[nightly]: https://sbates130272.github.io/rocm-bake/data/nightly/
[vm]: https://sbates130272.github.io/rocm-bake/data/vm/
[reports]: https://sbates130272.github.io/rocm-bake/reports/

## Versions

<!-- BEGIN VERSIONS -->

| Component | Upstream | Bake variable | Pinned |
| --- | --- | --- | --- |
| PyTorch | [pytorch/pytorch](https://github.com/pytorch/pytorch) | `PYTORCH_VERSION` | `2.16.0` |
| ROCm | [rocm/dev-ubuntu-26.04](https://hub.docker.com/r/rocm/dev-ubuntu-26.04) | `ROCM_VERSION` | `10.2.0-full` |
| Python | [python.org](https://www.python.org/) | `PYTHON_VERSION` | `3.14` |
| Triton | [triton-lang/triton](https://github.com/triton-lang/triton) | `TRITON_VERSION` | `3.9.0` |
| AITER | [ROCm/aiter](https://github.com/ROCm/aiter) | `AITER_REF` | `v0.1.33` |
| torchvision | [pytorch/vision](https://github.com/pytorch/vision) | `TORCHVISION_REF` | `v0.29.2` |
| ATOM | [ROCm/ATOM](https://github.com/ROCm/ATOM) | `ATOM_REF` | `v0.1.12` |
| NIXL | [ai-dynamo/nixl](https://github.com/ai-dynamo/nixl) | `NIXL_REF` | `v1.6.0` |
| UCX | [openucx/ucx](https://github.com/openucx/ucx) | `UCX_REF` | `v1.23.0` |
| vLLM | [vllm-project/vllm](https://github.com/vllm-project/vllm) | `VLLM_REF` | `v0.35.0` |
| LLM-Emu | [AKafakA/llm-emu](https://github.com/AKafakA/llm-emu) | `LLM_EMU_REF` | `b71c6025b189784cbd4b926d15afa8257738ea39` |
| CuPy | [cupy/cupy](https://github.com/cupy/cupy) | `CUPY_REF` | `v14.3.0` |
| MORI | [ROCm/mori](https://github.com/ROCm/mori) | `MORI_REF` | `v1.2.5` |
| LMCache | [LMCache/LMCache](https://github.com/LMCache/LMCache) | `LMCACHE_REF` | `v0.5.9` |

<!-- END VERSIONS -->

That table is generated from `rocm-bake.hcl` by `make version-scrub`, and
CI fails if it drifts. Triton is pinned to a commit (`TRITON_REF`) as well
as a version; `RUST_VERSION` and `SCCACHE_VERSION` are toolchain pins and
live in [the bake variables reference][vars]. Built for `gfx950` (default),
`gfx1201`, `gfx1151`, `gfx1250` and `gfx942` — plus two arch-free lanes that need no GPU at
all, which is how the serving stack gets tested in CI: [emulated
serving][emu] for timing without tokens, and [CPU serving][cpu] for
tokens without timing.

`rocm-bake.hcl` is the single source for every value a build reads.
`make list-vars` prints what is actually in effect, and `make version-check`
compares it against what upstream has released and what we have published.
A weekly workflow runs the same comparison and opens a pull request moving
whatever is behind; once merged, Sunday's build on AWS publishes the wheels.

[vars]: https://sbates130272.github.io/rocm-bake/reference/bake-variables/
[emu]: https://sbates130272.github.io/rocm-bake/architecture/emulation/
[cpu]: https://sbates130272.github.io/rocm-bake/architecture/cpu/

## Quick start

```bash
make help                          # every target, grouped
make list-nodes                    # which fleet this is, and what it has
make zot-check                     # is the registry up?
make fleet-apply                   # bring every node to the manifest's state
make builder-setup                 # a buildx builder per node
make push-all BUILDER=snoc-pool    # build and publish everything
make build-watch                   # follow it from a second terminal
make cpu-load && make cpu-test     # no GPU: serve a small model on this CPU
```

The step-by-step version is in the
[quick start guide](https://sbates130272.github.io/rocm-bake/quickstart/).

## The fleet

| Node          | GPU       | Role                                                                 |
| ------------- | --------- | -------------------------------------------------------------------- |
| `snoc-strix`  | `gfx1151` | Default builder; hosts Zot (`:8080`) and the sccache store (`:8081`) |
| `snoc-think`  | `gfx1201` | Build capacity, joined over SSH to `snoc-thinkstation`               |
| `snoc-gaming` | `gfx1201` | Build capacity, joined over SSH                                      |

No node has a `gfx950` card, which is the default build target — the
fleet cross-compiles. `make gpu-test` therefore needs `GPU_HOST` and
`PYTORCH_ROCM_ARCH` to agree with the hardware it lands on.

`BUILDER=snoc-pool` is a sentinel, not a builder: it routes through
`.builders/balance.sh`, which schedules one bake per target across the
fleet by current load and hands results between stages through the
registry.

That table is not written down twice. It comes from
`manifests/snoc.yml`, which is the only place a node name, address,
role or link speed appears — the Makefile, the balancer, the sampler,
the report and the Ansible inventory all read it through
`.builders/fleet.py`.

```bash
make list-nodes                   # the manifest in effect
make fleet-apply                  # make every node match it (Ansible)
make fleet-check                  # ask each node whether it can do its job
```

Details, including what each capability means and why `arch` is not the
same claim as the `gpu` capability:
[The fleet](https://sbates130272.github.io/rocm-bake/architecture/fleet/).

The fleet is driven by hand and registers no CI runner. The nightly
builds on AWS CodeBuild instead, publishing to ECR and sharing a
compiler cache on S3: one architecture Monday to Saturday, and all four
on Sunday, when the wheels are published. How it is set up and what a
run costs:
[Building on AWS](https://sbates130272.github.io/rocm-bake/operations/aws/).

## Build targets

```text
rocm-runtime ─► pytorch-base ─┬─► triton-wheel ─► pytorch-wheel ─┬─► pytorch ─┬─► pytorch-run
                              │                                  │            ├─► nixl-wheel
                              │                                  │            ├─► aiter-wheel
                              │                                  │            ├─► torchvision-wheel
                              │                                  │            └─► atom-wheel
                              │                                  └─► pytorch-test
                              ├─► cupy-wheel
                              └─► mori, mori-wheel

pytorch-wheel           ◄─ pytorch-src (the checkout, as its own image)
lmcache, lmcache-wheel  ◄─ cupy-wheel, nixl-wheel, pytorch, triton-wheel
vllm,    vllm-wheel     ◄─ aiter-wheel, lmcache-wheel, mori-wheel, nixl-wheel,
                           torchvision-wheel, pytorch, triton-wheel
atom-vllm               ◄─ atom-wheel, vllm
vllm-emu-capture        ◄─ vllm

vllm-emu, vllm-emu-wheel         nothing above; no ROCm in them
lmcache-cpu, lmcache-cpu-wheel   nothing above; no ROCm in them
vllm-cpu, vllm-cpu-wheel  ◄─ lmcache-cpu-wheel
```

`rocm-runtime` is AMD's ROCm SDK cut down to the one GPU architecture
being built for and flattened into a single layer: 8.67 GB becomes
1.54 GB, and every image downstream inherits the difference. See
[Image sizes](https://sbates130272.github.io/rocm-bake/reference/image-sizes/).

Twenty-eight targets, five groups (`default`, `wheels`, `serving`,
`emu`, `cpu`). Bake
derives the DAG from each target's `contexts`, so asking for `vllm`
alone builds everything it needs.

`lmcache`/`lmcache-wheel`, `mori`/`mori-wheel` and `vllm`/`vllm-wheel`
are **siblings, not parent and child** — each pair is two stages over one
Dockerfile, with identical dependencies and neither feeding the other.
They are scheduled one at a time so the second reuses the first's builder
stage; run concurrently they compile the same objects twice. `pytorch`
used to be the fourth such pair and no longer is: it takes its torch
from `pytorch-wheel` rather than compiling its own. Full table with tags:
[Build targets](https://sbates130272.github.io/rocm-bake/reference/build-targets/).

## Four caches

| | What it holds | Where |
| --- | --- | --- |
| Content store | Blobs BuildKit has pulled or produced | Per node, 100 GB cap |
| Layer cache | Build layers as OCI artifacts, two-tier and arch-scoped | Zot `*-cache` repos |
| Compiler cache | Object files, fleet-wide | nginx WebDAV on Strix `:8081` |
| Pull-through | Upstream images | Zot mirrors Docker Hub, GHCR, Quay |

```bash
make layer-summary    # layer reuse per image
make cache-summary    # compiler-cache size and delta
make cache-check      # can every node reach the store?
```

Details: [Caching](https://sbates130272.github.io/rocm-bake/architecture/caching/).

## Build performance

Build time is tracked under four cache conditions, which nest — each is
the one below it with a further cache removed:

| Scenario | Condition |
| --- | --- |
| **frozen** | Nothing anywhere; the base image egresses from Docker Hub |
| **cold** | No layer cache, no compiler cache; base image local |
| **warm** | Caches populated, but a new commit moved `SOURCE_DATE_EPOCH` |
| **hot** | Same commit, everything cached |

```bash
make bench BENCH_SCENARIO=cold BUILDER=snoc-think
make bench-report
```

A second harness answers a different question — `make perf-cold` builds
every wheel across the whole fleet at once, with CPU, compiler-cache and
registry traffic sampled throughout, and `make perf-report` renders it
as markdown plus SVG and interactive charts. `bench.sh` gives isolated
per-target cost; `perf-cold` gives throughput under contention. Do not
quote one as if it were the other.

Measured results, why `warm` is an assertion rather than a number, and
what a fleet run found:
[Performance](https://sbates130272.github.io/rocm-bake/performance/).
The live numbers are at **[data/perf/][perf]** and
**[data/nightly/][nightly]**.

## Repository layout

| | |
| --- | --- |
| `rocm-bake.hcl` | The build graph: 28 targets, 5 groups, 68 variables |
| `manifests/` | The fleets: which machines, what each is for, how fast its uplink |
| `ansible/` | Makes a machine match the manifest; inventory is the manifest |
| `Makefile` | Wrapper; reads what is built from `rocm-bake.hcl` and where from the manifest |
| `docker/` | Nineteen Dockerfiles and the scripts they run; build context is always the repo root |
| `telemetry/build.sh` | Wraps a bake, emits Prometheus metrics |
| `serving/` | Compose files for the vLLM + LMCache pair on GPU and on CPU, and for emulator capture |
| `.builders/` | Node setup, the balancer, the benchmark harness, registry readers, the wheel index and its publisher |
| `.github/workflows/` | CI, the nightly and weekly build on AWS, the docs deploy, the weekly probe of the published indexes |
| `docs/` | This documentation, published to `gh-pages` |

## Documentation

Built with MkDocs Material and published to the `gh-pages` branch by
`.github/workflows/docs.yml` on every push to `main`.

```bash
make docs-serve    # live reload on :8000
make docs-build    # into dist/site; fails on a broken internal link
```

Benchmark results are **not** committed to this branch. They are pushed
onto `gh-pages` separately by `make bench-publish` and `make
perf-publish`, run from a build node, because that is the only place
the numbers exist; the nightly's are written there by CI. The wheel
indexes under `data/wheels/` are written there too, whenever wheels are
published. The docs workflow preserves `data/` when it deploys. See
[Live reports][reports].

## License

MIT
