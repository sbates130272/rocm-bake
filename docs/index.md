# rocm-bake

Reproducible builds of PyTorch, torchvision, Triton, AITER, ATOM, CuPy,
NIXL, MORI, vLLM and LMCache against ROCm, and the
[public pip indexes](wheels.md) those builds are installed from.

The same build runs in two places. A three-node BuildKit fleet publishes
every artifact to a local OCI registry, and is where the measuring and
the GPU testing happen. AWS CodeBuild builds every night, and on Sunday
builds all four architectures and publishes the wheels.

The build is one `docker buildx bake` file and one Makefile. Everything
else exists to make that build fast, repeatable and measurable.

## What It Builds

PyTorch from source against ROCm, with torchvision, Triton, AITER,
ATOM, CuPy, NIXL, vLLM and LMCache on top, for `gfx950` (default),
`gfx1201`, `gfx1151`, `gfx1250` and `gfx942`. MORI builds alongside them as its
own wheel and its own UMBP service image — see
[MORI and UMBP](architecture/mori.md).

Each architecture's wheels are published as a pip index, with a
metapackage that pins the set built together.
[Install Wheels](wheels.md) has the command for your card.

And two lanes that are tied to no architecture and need no GPU. One is
a vLLM built with no device backend, which serves from a captured
latency profile rather than a card — see
[emulated serving](architecture/emulation.md). The other is vLLM and
LMCache built for CPU, which loads a small model and serves real
tokens — see [CPU serving](architecture/cpu.md). They are the only
serving lanes here that are tested end to end in CI: the first has
timing and no tokens, the second tokens and no timing. The ROCm stack
is tested end to end too, by hand, on a node with a card.

Every pinned version is on the
[bake variables](reference/bake-variables.md) page, generated from
`rocm-bake.hcl` — the single source for every value a build reads.
`make list-vars` prints what is in effect; `make version-check`
compares it against upstream and against the published wheels.

## Live Reports

Two lanes publish measurements continuously. They are **not**
comparable with each other — see [Live reports](reports.md).

<div class="grid cards" markdown>

-   __[Fleet Runs ↗](https://sbates130272.github.io/rocm-bake/data/perf/)__

    Every wheel across all three SNOC nodes at once, instrumented.
    Newest run, with a selector for every earlier one. The same chart
    serves a run still in flight — `make perf-serve`.

-   __[Nightly Builds ↗](https://sbates130272.github.io/rocm-bake/data/nightly/)__

    A warm bake on AWS CodeBuild at 02:17 UTC, published to ECR. One
    architecture Monday to Saturday; all four on Sunday, when the
    wheels are published.

</div>

## Where To Start

<div class="grid cards" markdown>

-   __Install The Wheels__

    [Install Wheels](wheels.md) picks the index for your card, ROCm
    version and installer, and says what the set contains.

-   __Build Something__

    The [quick start](quickstart.md) takes a fresh node from nothing to
    a published PyTorch image.

-   __Understand The Pipeline__

    [Architecture](architecture/index.md) covers the fleet, the build
    graph, and the four caches that make a rebuild cheap.

-   __See What It Costs__

    [Performance](performance/index.md) tracks build time under four
    cache conditions — frozen, cold, warm and hot.

-   __Look Something Up__

    [Reference](reference/make-targets.md) has the make targets, the
    bake variables and the published image tags.

</div>

## The Shape Of It

```mermaid
flowchart LR
    subgraph fleet["Build fleet (Tailscale mesh)"]
        strix["snoc-strix<br/>gfx1151"]
        think["snoc-think<br/>gfx1201"]
        gaming["snoc-gaming<br/>gfx1201"]
    end

    subgraph services["Services on snoc-strix"]
        zot["Zot registry :8080<br/>images · layer cache · pull-through"]
        webdav["nginx WebDAV :8081<br/>sccache objects"]
    end

    strix --> zot
    think --> zot
    gaming --> zot
    strix --> webdav
    think --> webdav
    gaming --> webdav
    zot -. "sync on demand" .-> hub["Docker Hub · GHCR · Quay"]
```

Both services run on `snoc-strix` as bare-metal systemd units, deployed
and owned outside this repository. The build targets inspect them and
never start, stop or configure them.

A second lane builds on AWS CodeBuild — no fleet and no instances to
own, publishing to ECR and sharing a compiler cache on S3. It is the
lane that publishes the wheels, each Sunday.
[Building on AWS](operations/aws.md) has how it is set up and what a
run costs.

## Conventions

Commands run from the repository root on `snoc-strix` unless stated
otherwise. `make help` lists every target; targets marked `*` build and
push to the registry, which needs the `ci` login.

The repository is at
[sbates130272/rocm-bake](https://github.com/sbates130272/rocm-bake) and
is MIT licensed.
