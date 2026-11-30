# Build Graph

`rocm-bake.hcl` declares twenty-seven buildable targets. Bake derives the
DAG from the `contexts` each names and orders it itself, so asking for
`vllm` alone builds everything beneath it in dependency order.

```mermaid
flowchart TD
    rocm["rocm-runtime<br/><i>rocm/dev-ubuntu-26.04:10.2.0-full,<br/>pruned to one arch</i>"]
    base["pytorch-base"]
    src["pytorch-src<br/><i>source only, noarch</i>"]
    triton["triton-wheel<br/><i>noarch</i>"]
    cupy["cupy-wheel"]
    pt["pytorch"]
    ptw["pytorch-wheel"]
    run["pytorch-run"]
    test["pytorch-test"]
    aiter["aiter-wheel"]
    tv["torchvision-wheel"]
    nixl["nixl-wheel<br/><i>+ UCX from source</i>"]
    lmc["lmcache"]
    lmcw["lmcache-wheel"]
    vllm["vllm"]
    vllmw["vllm-wheel"]
    mori["mori<br/><i>UMBP runtime image</i>"]
    moriw["mori-wheel"]
    atomw["atom-wheel"]
    atomv["atom-vllm"]
    cap["vllm-emu-capture"]

    rocm --> base
    src --> ptw
    rocm --> run
    base --> triton
    base --> cupy
    base --> ptw
    triton --> ptw
    ptw --> pt
    ptw --> test
    pt --> run
    pt --> aiter
    triton --> aiter
    pt --> tv
    pt --> atomw
    pt --> nixl
    pt --> lmc
    triton --> lmc
    nixl --> lmc
    cupy --> lmc
    lmc -. "same inputs" .- lmcw
    pt --> vllm
    triton --> vllm
    aiter --> vllm
    nixl --> vllm
    lmcw --> vllm
    moriw --> vllm
    tv --> vllm
    vllm -. "same inputs" .- vllmw
    base --> mori
    mori -. "same inputs" .- moriw
    atomw --> atomv
    vllm --> atomv
    vllm --> cap

    subgraph free["No ROCm, no architecture"]
        emu["vllm-emu"]
        emuw["vllm-emu-wheel"]
        lmcc["lmcache-cpu"]
        lmccw["lmcache-cpu-wheel"]
        vcpu["vllm-cpu"]
        vcpuw["vllm-cpu-wheel"]
        emu -. "same inputs" .- emuw
        lmcc -. "same inputs" .- lmccw
        lmccw --> vcpu
        vcpu -. "same inputs" .- vcpuw
    end
```

A dotted line joins two stages of one Dockerfile: the pair take the
same inputs and neither feeds the other. `pytorch` is not such a pair
any more — it installs the torch that `pytorch-wheel` built rather
than compiling its own, so the edge is a real one.

Six edges are not obvious from the names.

**`triton-wheel` builds from the base, not from `pytorch`.** Triton
needs `cmake<4` while PyTorch pulls cmake 4.x, so they cannot share an
environment — which also lets Triton build in parallel with PyTorch. Of
the targets that build against ROCm, it and `pytorch-src` are the only
ones with no architecture in their tags.

**`cupy-wheel` hangs off the base too**, because CuPy has no torch
dependency. It is not optional: LMCache's MP server imports cupy at
module scope, no published wheel fits this stack, and without it the
server dies on the first request while vLLM waits five minutes before
reporting a generic engine failure.

**`mori` hangs off the base and nothing consumes the image.** MORI is
built with `BUILD_TORCH_SYMM=OFF`, so it needs no torch and sits beside
`cupy-wheel` rather than behind the PyTorch compile. Nothing points
*out* of the image either: UMBP runs as its own multi-process service,
so it is a leaf. Its sibling `mori-wheel` is not: `vllm` installs the
MORI client from it. See [MORI and UMBP](mori.md).

**`vllm` consumes `lmcache-wheel`.** vLLM ships the LMCache MP
connector but imports `lmcache.utils` from it, so the wheel must exist
first — and on the scheduled path, be *published* first.

**`lmcache` takes no AITER context**: its extension is cache movement,
not GEMMs.

**`vllm` consumes `torchvision-wheel`**, which looks like an optional
extra and is not. vLLM's build requirements pull `timm`, `timm`
requires torchvision, and `transformers`' `image_utils` imports
`torchvision.io` at module scope. PyPI publishes only CUDA builds of
it, so without this edge the serving image carries a torchvision that
cannot load on ROCm. It hangs off `pytorch` because its `setup.py`
imports torch to decide it is building for ROCm at all — which is also
why it cannot be installed into `pytorch` itself.

## Groups

| Group | Members |
| --- | --- |
| `default` | `rocm-runtime`, `pytorch-src`, `pytorch-base`, `pytorch`, `pytorch-wheel`, `triton-wheel`, `aiter-wheel`, `torchvision-wheel`, `atom-wheel`, `cupy-wheel`, `nixl-wheel`, `vllm`, `vllm-wheel`, `lmcache`, `lmcache-wheel`, `mori`, `mori-wheel` |
| `wheels` | `pytorch-wheel`, `triton-wheel`, `aiter-wheel`, `nixl-wheel`, `torchvision-wheel`, `atom-wheel`, `cupy-wheel`, `vllm-wheel`, `lmcache-wheel`, `mori-wheel` |
| `serving` | `torchvision-wheel`, `cupy-wheel`, `nixl-wheel`, `vllm`, `vllm-wheel`, `lmcache`, `lmcache-wheel`, `mori-wheel` |
| `emu` | `vllm-emu`, `vllm-emu-wheel` |
| `cpu` | `lmcache-cpu`, `lmcache-cpu-wheel`, `vllm-cpu`, `vllm-cpu-wheel` |

There is no `all` group. `emu` and `cpu` share no member with the other
three on purpose: those are driven once per architecture, and these
produce one artifact for every architecture at once. See
[emulated serving](emulation.md) and [CPU serving](cpu.md).

Four more targets are in no group at all:

- **`pytorch-test`** cannot run inside the build graph: its stage exits
  1 when `torch.cuda.is_available()` is false, and a BuildKit `RUN` step
  has no `/dev/kfd`. Use `make test` on a GPU node.
- **`pytorch-run`** was left out when no node had a usable GPU to
  exercise it on, and has not been moved back now that two do.
  `make push-runtime` still builds it.
- **`atom-vllm`** is ATOM installed over the vLLM image — see
  [ATOM and vLLM skew](atom-vllm-skew.md).
- **`vllm-emu-capture`** is the vLLM image with step tracing, built
  only to record a latency profile for the emulator.

## How Inputs Are Wired

Targets take their inputs from siblings through `target:` named
contexts — bake's dependency mechanism, and the only one it has.

```hcl
contexts = USE_PUB ? {} : {
  triton-wheels = "target:triton-wheel"
  base-img      = "target:pytorch-base"
  pytorch-src   = "target:pytorch-src"
}
args = {
  TRITON_WHEEL_IMAGE = USE_PUB ? PUB_TRITON : "triton-wheels"
  BASE_IMAGE         = USE_PUB ? PUB_BASE   : "base-img"
  PYTORCH_SRC_IMAGE  = USE_PUB ? PUB_SRC    : "pytorch-src"
}
```

A target with no context on its inputs is, as far as bake is concerned,
independent — and may run concurrently with the thing it needs.

### `PUBLISHED_INPUTS`

Set `PUBLISHED_INPUTS=1` and every one of those contexts collapses to a
registry reference; the `PUB_*` locals hold them and must track the
`tags` of the target they mirror.

This is what makes cross-node scheduling possible: a `target:` context
only works within one bake invocation, so one-bake-per-node would
rebuild the whole chain rather than pulling what the previous stage
pushed. `pytorch-run` is the exception — its context must resolve in
both modes, so it uses `docker-image://`.

!!! note
    `PUBLISHED_INPUTS` is read by bake from the environment, so it needs
    `PUBLISHED_INPUTS=1 make …`, not `make … PUBLISHED_INPUTS=1`. Same
    for `SCCACHE_LOG`, `RUN_ID`, `CACHE_TAG_SUFFIX` and the `SDE_*`
    overrides.

## The Balancer

buildx's multi-node builder does not balance: selection is by platform
match, so when every node advertises `linux/amd64` the choice ignores
capacity — all five targets once landed on `snoc-gaming` (16 cores,
15 GB) while `snoc-think` (32 cores, 122 GB) sat idle. There is no hook
to change it, so scheduling happens in `.builders/balance.sh` instead,
one bake invocation per target pinned to a builder it picks.

```bash
make push-all BUILDER=snoc-pool       # the usual way to build everything
make push-wheels BUILDER=snoc-pool    # just the wheel artifacts
.builders/balance.sh --dry-run        # what it would schedule, and where
.builders/balance.sh --best           # the strongest node right now
```

Nodes are scored by free GB of RAM plus idle cores, weighted equally on
purpose: a cold PyTorch runs one `cc1plus` per core at 1–2 GB each, so
RAM is what bounds a big node.

Work is scheduled from the dependency graph, not a list kept beside it.
`.builders/depgraph.py` asks bake for each target's `contexts`, and
`balance.sh` starts a target once every dependency *inside the run* has
finished and been pushed, so what to build is a set
(`TARGETS="pytorch-wheel triton-wheel" .builders/balance.sh`).

This replaced a hand-written `STAGE_1`..`STAGE_5` — a second copy of
what `rocm-bake.hcl` already stated, which drifted: a `gfx1250` run
scheduled `vllm-wheel` when no `gfx1250` pytorch image existed, and died
resolving it 0 s in, taking the rest of its node's queue with it.

### Preflight

Before any build starts, every image the run resolves from the registry
— minus the ones it publishes itself — is checked against Zot, so a
missing input is named up front with the make target that creates it,
rather than killing a target at step 1 after work is committed.

```
depgraph: these images are needed but not published, and nothing in
this run builds them:
  …/rocm-pytorch/pytorch:2.15.0-10.2.0-full-gfx1250
      needed by: aiter-wheel, lmcache-wheel, nixl-wheel,
                 torchvision-wheel, vllm-wheel
   build it with: make push-pytorch
```

Only a 404 counts as absent: the corporate proxy answers 403 for the
tailnet unless `no_proxy` covers it.

### Packing

Among the targets eligible at any moment, the longest goes to the node
that would finish it soonest, one build per node — several concurrent
builds on one box each derive `MAX_JOBS` from `MemAvailable` as though
alone, and oversubscribe it. The cost model is `target-costs` plus each
node's `link_mbps` from the [fleet manifest](fleet.md), ranked on
finishing soonest rather than least loaded because this fleet's upload
speeds differ by more than a hundredfold: 3000 MB/s on the store host,
106 and 19 on the two remote nodes.

### Why `build-all` Refuses The Pool

`make build-all BUILDER=snoc-pool` errors rather than scheduling: every
target would be its own bake invocation, so stage 2 would silently build
against whatever is in the registry rather than what stage 1 produced.
On a single builder the contexts resolve in-process and it is fine.

```bash
make push-all  BUILDER=snoc-pool    # scheduled, publishes
make build-all BUILDER=snoc-think   # single builder, no push
```

## `MAX_JOBS`

Left empty, each build derives its job count from `MemAvailable`,
sampled when the *compile* step starts — by which point its own earlier
steps have taken memory. One script, `docker/max-jobs.sh`, does the
arithmetic for every Dockerfile that compiles: what is available, less
a reserve, divided by what one job costs, then held to the core count
and to a ceiling.

Each Dockerfile passes its own three numbers, because the compiles
differ. PyTorch prices a job at 2 GB, holds back 12 GB and stops at 32
jobs; vLLM prices a job at 1 GB and stops at 8, as Triton does. The
reserve is there because a per-job figure prices one compiler process
and not the build — linking, the largest translation units and a burst
of about 10 GB in HIP builds arrive whatever the count — and it is
never more than a quarter of the node, so a small node is not priced
out altogether. The ceiling is the bound that does not grow with the
machine.

The count depends on what was free at that moment, so the same node
can give a cold run and a hot run different answers, which is why
[the benchmark harness](../performance/methodology.md) keys its
results by job count.

## Telling Builds Apart

Every target stamps `rocm-pytorch-build/<target>/<arch>/<RUN_ID>` into
its BuildKit history record. `RUN_ID` is `dev` for a bare
`docker buildx bake`; `make` sets it to a UTC stamp and the commit, and
the balancer sets its own.

The prefix is this repository's former name. It is there because a
sibling project builds on the same nodes with the same convention and
the same image names, and a shared prefix made its builds
indistinguishable from these in `make build-watch`.
