# VM Runs

The published `gfx1250` wheels, installed with pip into a QEMU guest
whose GPU is an emulator, and serving a model: alone, through LMCache,
and through NIXL onto NVMe and NVMe-oF. It is the one architecture
with no card anywhere, so this is the only place its wheels run. One
run a week, on a GitHub-hosted runner, started by the weekly build
once the wheels are out.

<p id="vm-generated"></p>

!!! warning "The GPU is emulated"
    rocjitsu executes the card's instructions on the runner's CPU.
    Every time on this page is the emulator's on four shared cores. It
    measures no card, and is not comparable with the
    [fleet runs or the nightly builds](reports.md), which time builds.

    Compare a run only with another run on the same runner. A run
    lands on whichever hosted runner GitHub assigns, and the same
    wheels took 27 minutes on an EPYC and 50 on a Xeon. Each row names
    its runner, and so does each group of bars.

## Every Run

<div id="vm-table"></div>

Each stage cell is the result, the seconds until `/health` answered,
the decode rate, and for the cache stages the same prompt computed →
served from the cache. Read a column down, not across: what it shows
is a stage that stopped passing, or a time that moved between two
builds of the wheels.

A failed run is published like a passing one. A run whose guest never
wrote a summary is not; its
[workflow run](https://github.com/sbates130272/rocm-bake/actions/workflows/vm.yml)
is the record.

## Over Time

<p id="vm-charts-empty" class="bench-empty" hidden>
Fewer than two runs carry these numbers so far, so there is nothing to
chart yet. One bar is not a series.
</p>

<div class="bench-chart" markdown="0">
  <canvas id="vm-stage"></canvas>
</div>

<div class="bench-chart" markdown="0">
  <canvas id="vm-startup"></canvas>
</div>

<div class="bench-chart" markdown="0">
  <canvas id="vm-decode"></canvas>
</div>

<div class="bench-chart" markdown="0">
  <canvas id="vm-cached"></canvas>
</div>

Oldest on the left, the newest 24 runs, one group of bars per run with
its date and runner underneath. In order: how long each stage took
start to finish, how long the server took to answer `/health`, the
decode rate of vLLM serving alone, and how long a repeated prompt took
once its prefix came back from the cache.

A step between two groups is a change in the wheels or in the
emulator only if the runner under both is the same.

## One Run

<div id="vm-run-pick" class="wheel-picker" hidden></div>

<div id="vm-run"></div>

What the run installed and ran on, then every check of every stage.
The newest run unless another is chosen above or named in the URL,
`?run=<stamp>`.

## Schedule

| Started by | When | Added to this page |
| --- | --- | --- |
| the weekly build | Sunday, once every architecture's wheels are published | yes |
| a pull request that touches the lane | when it is opened or pushed to | no |
| `gh workflow run vm.yml -f publish=true` | by hand | from `main` only |

**The lane has no cron of its own.** The last job of the weekly
dispatches it, so it tests what was just put out and never the week
before's. A cron could only guess when that is.

**Sunday, and not at a fixed hour.** The weekly is due at 02:17 UTC.
GitHub starts a scheduled workflow late, six to fourteen hours on the
four Sundays to 2026-12-20, and the weekly then builds every
architecture before it publishes, about two hours when nothing
compiles from cold. The run itself is half an hour to an hour,
depending on the runner.

**A weekly that does not publish starts no run.** A failed leg, or a
weekly dispatched with push off, leaves this page where it was.
Nothing retries. By hand, from `main`:

```bash
gh workflow run vm.yml -f publish=true
```

`publish=true` is honoured on the default branch and ignored anywhere
else. Starting a run cancels one already going on the same branch.

## Where The Data Is

The run's `summary.json` is committed to `gh-pages` under
`data/vm/<stamp>/`, and `.builders/vmsite.py` rewrites
`data/vm/index.json`, which this page reads. Summaries are never
rewritten: a run published before the runner was recorded shows a
dash for it.

The same runs as plain pages, with a permalink for each, are at
[data/vm/](https://sbates130272.github.io/rocm-bake/data/vm/).
[How the lanes compare](reports.md#what-each-publishes), and
[what the workflow does](operations/index.md).
