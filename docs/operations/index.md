# Operations

Day-to-day running of the fleet.

## Routine

```bash
make push-all BUILDER=snoc-pool    # build and publish everything, scheduled
make build-watch                   # follow it from a second terminal
make layer-summary                 # how much of each image was rebuilt
make cache-summary                 # is the compiler cache taking objects?
```

`push-all` with the pool sentinel is the usual way to build. Everything
else is diagnosis.

## Health Checks

```bash
make fleet-check      # the whole fleet, against what the manifest claims
make zot-check        # registry active and answering
make cache-check      # every node can reach the compiler cache
make builder-health   # which builders can take work
make builder-status   # all builders and their nodes
make builder-load     # CPU, cores and load per node
make version-check    # are any upstream pins behind?
```

`fleet-check` is the one to run first: it asks every node in
[the manifest](../architecture/fleet.md) whether it can reach the
registry, read *and write* the compiler cache, and export metrics. The
targets under it ask one of those questions each.

`make fleet-apply` is the other half — it makes a node match the
manifest rather than reporting that it does not. Run it when the fleet
is idle: it can restart `dockerd`, stopping every container on the node
including a builder mid-build. `builder-health` is what `builder-ensure`
gates every build target on, so a build against a dead node fails fast
rather than hanging.

## Continuous Integration

Every pull-request check runs on a GitHub-hosted runner. The GPU images
need a build fleet, so the main PR gate validates structure and
agreement rather than output. Two lanes do build and serve there,
because neither needs a card: [emulated serving](../architecture/emulation.md)
and [CPU serving](../architecture/cpu.md), the second also daily.

The exception is the nightly, which does build: a warm run on AWS
CodeBuild, published to ECR, reported as a GitHub issue and to
[data/nightly/](https://sbates130272.github.io/rocm-bake/data/nightly/).
Monday to Saturday it is one architecture; Sunday it is all four, and
the wheels are then published as GitHub releases and as the
[pip indexes](../wheels.md) on this site.
SNOC runs no CI job at all — it is driven by hand. See
[CI runners](runners.md) and [Building on AWS](aws.md).

**`CI — Dockerfile & bake validation`** runs on pull requests and pushes
to `main`, path-filtered to the build files. It enumerates the bake
targets into a matrix and checks, per target, that `bake --print`
resolves, that the Dockerfile exists, and that the cache ref and the
tags agree about the architecture. It also builds two architectures' pip
indexes and asserts each installs its own and only its own, runs
`check-defaults.py`, validates the serving compose files, HCL-lints the
bake file, renders a synthetic perf report, and runs
`check-contracts.py` over the
[producer/parser pairs](../performance/perf-runs.md#contracts).

**`Lint & spelling`** runs codespell, shellcheck, hadolint, actionlint,
yamllint and ruff, plus `make version-scrub-check`. That last gate lives
here rather than in `ci.yml` because `ci.yml` is path-filtered to the
build files — `README.md` and `docs/` are not in that list, so a pull
request that hand-edited the version table would have run no job at all.

**`Build & push — ROCm PyTorch`** is `workflow_dispatch` only.

**`Version check — upstream releases`** runs Mondays and opens or
comments on a single tracking issue when a pin is behind upstream, then
moves what it may with `versioncheck.py --bump` and opens a pull
request on `chore/version-bump` — see
[How a pin moves](aws.md#how-a-pin-moves). It
uses the same `.builders/versioncheck.py` an operator runs, with the
published-wheels column skipped: the registry is a tailnet name a GitHub
runner cannot resolve, and an empty column would read as "we have
published nothing".

**`Wheels — publish one architecture`** uploads one architecture's
wheels to a GitHub release and writes its index to `gh-pages`. The
weekly calls it once per architecture; by hand it defaults to a dry
run.

**`Wheels — probe the published indexes`** runs Mondays and resolves
every index the site lists, failing if any of our distributions comes
from PyPI or a CUDA package appears.

**`Emu — arch-free vLLM wheel & smoke test`** and **`CPU — vLLM +
LMCache wheels & inference test`** build and serve the two lanes that
need no card, on pull requests that touch them and on a schedule:
weekly for the first, daily for the second.

**`VM — gfx1250 wheels on an emulated GPU`** runs the `gfx1250` wheels
in a QEMU guest, the one architecture with no card anywhere. It has no
cron: the weekly starts it once the wheels are published, and that run
is added to [VM Runs](../vm-runs.md), which has
[its schedule](../vm-runs.md#schedule). It also runs on pull requests
that touch the lane, and those are not published.

**`Docs`** builds this site and deploys it to `gh-pages`, preserving the
`data/` directory already on that branch — that is where
[the published results](../performance/index.md#publishing) live.

## Cleaning Up

```bash
make clean         # built images, locally, for every arch in ARCHES
make clean-cache   # cache images, locally
docker system df   # what is using the disk
docker system prune -a
```

Both `clean` targets are local only. The registry has to be pruned
separately; `clean-cache` covers every repository in `CACHE_REPOS`.

!!! warning "`docker buildx prune` is fleet-shared"
    These builders are shared with another project. Pruning a node's
    BuildKit store empties its layers too. The
    [frozen benchmark scenario](../performance/index.md#frozen) does
    this deliberately, which is why it is not in the nightly rotation.

## When Something Is Wrong

[Troubleshooting](troubleshooting.md) covers the failures that have
actually happened on this fleet, with the log line that identifies each
one.
