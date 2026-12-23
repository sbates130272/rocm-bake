# Live Reports

Three lanes publish measurements continuously, to the `gh-pages`
branch. None of it is committed to `main` — the data only exists where
it was produced. Two of the three are pages of their own under
`data/`; the VM lane's is a page of this site.

<div class="grid cards" markdown>

-   __[Fleet Runs — data/perf/](https://sbates130272.github.io/rocm-bake/data/perf/)__

    Every wheel built across all three SNOC nodes at once, with CPU,
    memory, compiler-cache and registry traffic sampled throughout.
    Opens on the newest run, with a selector for every earlier one.

    Driven by hand with `make perf-cold` or `make perf-warm`, published
    with `make perf-publish PUSH=1` from a build node.
    [How it works](performance/perf-runs.md).

-   __[Nightly Builds — data/nightly/](https://sbates130272.github.io/rocm-bake/data/nightly/)__

    A warm bake on a rented AWS CodeBuild machine, 02:17 UTC,
    published to ECR: one architecture Monday to Saturday, all four on
    Sunday, when the wheels are published. Phase wall clock and
    cache-error counts, every run kept. A table, not a sampled chart —
    see below.

    Fully automated, and it files a comment on one `nightly`-labelled
    issue as well. [How it works](operations/runners.md#the-nightly),
    [what it costs](operations/aws.md).

-   __[VM Runs](vm-runs.md)__

    The published `gfx1250` wheels, installed with pip into a QEMU
    guest whose GPU is an emulator, and serving a model: alone, through
    LMCache, and through NIXL onto NVMe and NVMe-oF. Which stages pass,
    time to `/health`, decode rate and a prefill served from the cache,
    every run kept, with the runner each one drew.

    Started by the weekly once the wheels are published, on a
    GitHub-hosted runner. By hand:
    `gh workflow run vm.yml -f publish=true`.

</div>

!!! danger "The two are not comparable"
    A fleet run is a parallel build across three nodes sharing a
    compiler cache. A nightly is sequential bakes on one rented
    machine, and its phase wall clock is the whole bake rather than a
    per-target cost. Quoting one as the other is the mistake both pages
    open by warning about.

    A third set of numbers — isolated per-target costs under four cache
    conditions — lives on [Performance](performance/index.md), and is
    not comparable with either.

    The VM page does not time builds at all. Its numbers are an
    emulator's on four shared cores and measure no card, and they move
    by a factor of two with the runner GitHub assigns: the same wheels
    took 27 minutes on an EPYC and 50 on a Xeon. Compare a VM run only
    with another VM run on the same runner.

## Browsing Older Runs

Both pages keep everything ever published, and both open on the newest
run — but they are not the same page, and only one of them charts.

**`data/perf/` is the interactive chart.** `perfsite.py` writes a
`runs.json` and a `runs/<stamp>.json` beside it, which the page fetches
relative to its own URL to populate a selector; every run also keeps a
`data/perf/<stamp>/` permalink. Pick any past run from the dropdown and
you get its full chart — overlaid CPU and memory, a legend that filters
by builder and target, per-band hover.

**`data/nightly/` is a table, plus one bar chart.** `nightlysite.py`
writes a row per run and architecture — cold, warm, cost, sccache hit
rate, layer-cache hits — with a `data/nightly/<stamp>/` permalink and
its own `runs.json`. Above the table, `build-time.svg` plots warm wall
clock per night, one bar group per architecture. No legend filtering,
no per-target spans, no sampled series.

The chart appears only once there are **two** runs to compare: one bar
is not a series, and drawing it would imply a trend that cannot exist.

**[VM Runs](vm-runs.md) is a table, a bar chart per metric, and one
run in full.** A row per run — the build it installed, the runner it
drew, and each of the five stages. Under the table: stage wall clock,
time to `/health`, decode rate and the cached prefill, one bar group
per run with the runner named under it, the newest 24 runs. Then every
check of whichever run is chosen. A failed run is published like a
passing one; a run whose guest never wrote a summary is not, and its
workflow run is the record.

It is the one report drawn by this site and not beside it:
`vmsite.py` writes `data/vm/index.json` and the page fetches it, as
[Image Sizes](reference/image-sizes.md) does with its own data. The
plain pages `vmsite.py` also writes are still at
[data/vm/](https://sbates130272.github.io/rocm-bake/data/vm/), with a
`data/vm/<stamp>/` permalink per run.

!!! note "The *sampled* chart does not cover the AWS runs, and cannot"
    Not an oversight, and the distinction is narrower than "no chart".
    A rented CodeBuild machine has none of what the fleet chart is drawn
    from: there is no node_exporter on three nodes to sample into
    `samples.jsonl`, no per-target `trace-<target>.json`, and no Zot or
    nginx log to slice. None of that becomes available by wanting it.

    What a nightly *can* see is its own wall clock, the instance it was
    billed on, and what its phase logs already printed — which is what
    `build-time.svg` and the cost and cache columns are drawn from, and
    nothing more. A nightly times bake invocations and claims nothing it
    cannot see.

    `nightlysite.py` is deliberately a separate index for the same
    reason the admonition above gives. Merging the two selectors would
    put a parallel three-node run and a sequential one-machine run in
    the same dropdown, which is the not-comparable mistake made
    structural.

## Watching A Run Live

For fleet runs, the published page is not a different tool from the
local one — `perf-publish` puts the chart `perf-serve` renders onto
`gh-pages` and adds the cross-run selector. So the same interface works
on a run that is still going:

```bash
make perf-serve             # newest run, http://<host>:8090
make perf-serve-status      # whether one is up, and where
make perf-serve-stop        # stop it, free PERF_PORT
```

It regenerates every 30 s and re-resolves which run is newest each
cycle, so it picks up a run that starts after the server did. The page
polls `data.json` rather than reloading, because the legend *is* the
filter — a reload would discard whichever builders and targets you had
narrowed to. A published run is frozen and stops polling.

!!! warning "`perf-serve` binds every interface"
    `0.0.0.0` by default, because the usual viewer is a laptop on the
    LAN rather than on the tailnet. What that exposes is build
    telemetry — hostnames, CPU and memory figures, build step names —
    with no credentials and no registry access. Narrow it with
    `PERF_BIND=<ip>`, and `make perf-serve-stop` when you are done.

## What Each Publishes

| | Fleet runs | Nightly | VM runs |
| --- | --- | --- | --- |
| Where | `data/perf/<stamp>/` | `data/nightly/<stamp>/<arch>/` | `data/vm/<stamp>/` |
| Who runs it | an operator, on demand | `schedule:`, nightly; Sunday's is the weekly | the weekly, after its publish |
| Machines | three, in parallel | one per architecture, one after another | one hosted runner, a QEMU guest |
| Caches | both live (warm) or neither (cold) | registry + sccache on S3 | none — it installs the published wheels |
| Reports | per-target spans, CPU/cache/registry traffic | phase wall clock, cache errors | stages passed, startup, decode rate, cached prefill |
| Harness | `.builders/perfrun.sh` | `.builders/nightly.sh` | `.builders/vm-test.sh` |
| Index | `perfsite.py` — selector over every run | `nightlysite.py` — one table of every run | `vmsite.py` — drawn on [VM Runs](vm-runs.md) |
| Older runs | dropdown, plus `<stamp>/` permalinks | table rows, plus `<stamp>/` permalinks | table rows, a selector, `<stamp>/` permalinks |
| Charted | yes — CPU, memory, per-target spans | warm wall clock per night, nothing sampled | a bar per stage per run, nothing sampled |
| Live view | `make perf-serve` | — | — |

Monday to Saturday the nightly skips itself when `main` has not moved
since the last successful scheduled run, so a gap in the table is
usually a quiet week rather than a failure. Sunday's run does not
skip: it builds every architecture whether or not `main` moved, and
publishes the [wheels](wheels.md) when all of them build. The VM
lane [follows that publish](vm-runs.md#schedule) and has no schedule
of its own, so a Sunday with no publish is a Sunday with no VM run.
